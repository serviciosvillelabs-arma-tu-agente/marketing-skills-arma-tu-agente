#!/usr/bin/env python3
"""Local-only marketing telemetry intake and reports. No network or subprocesses."""
import argparse
from contextlib import closing
from datetime import date, datetime, timedelta, timezone
import json
import os
from pathlib import Path
import re
import sqlite3
import sys
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

METRICS = ("visits", "leads_saved", "qualified", "meetings_booked", "meetings_held", "proposals",
           "won", "lost", "signups", "first_activations", "first_returns", "purchases", "revenue_minor", "refund_minor", "spend_minor")
CHANNELS = {"paid_search", "paid_social", "organic_search", "organic_social",
            "paid_other", "organic_other", "direct", "email", "referral",
            "partners", "outbound", "tenders", "other", "unknown"}
RULES = {
    "meeting_booked": ("INFO", "Registrar reserva sin volver a contar una reprogramación."),
    "tracking_failed": ("P1", "Verificar evento, ingestión y persistencia antes de usar datos."),
    "form_save_failed": ("P1", "Confirmar alcance del fallo, revisar cola y escalar."),
    "checkout_failed": ("P1", "Comprobar checkout y pagos; escalar a la persona responsable."),
    "spend_cap_reached": ("P1", "Verificar cuenta, moneda y corte; solicitar decisión sobre gasto."),
    "integration_failed": ("P1", "Revisar estado del conector y frescura de datos."),
    "ad_rejected": ("P2", "Revisar motivo oficial y preparar corrección para aprobación."),
    "lead_sla_breached": ("P2", "Asignar revisión humana del lead según el SLA."),
    "proposal_overdue": ("P2", "Revisar último contacto y preparar el siguiente paso."),
    "payment_received": ("INFO", "Conciliar con pagos y revisar acceso u onboarding."),
    "refund_received": ("P2", "Conciliar devolución con pagos y servicio al cliente."),
}
METADATA = {"event_id", "kind", "entity", "occurred_at", "source"}


def token(value):
    if not isinstance(value, str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,64}", value):
        raise ValueError("Identificador inválido: usa tokens opacos, sin nombres ni PII.")
    return value


def timestamp(value):
    if not isinstance(value, str):
        raise ValueError("La fecha de evento debe ser ISO 8601.")
    dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if dt.utcoffset() is None:
        raise ValueError("La fecha de evento debe incluir zona horaria.")
    return dt.astimezone(timezone.utc)


def read_json(path):
    with Path(path).open(encoding="utf-8") as stream:
        return json.load(stream)


def get_config(path):
    c = read_json(path)
    if not isinstance(c, dict) or set(c) != {"project", "timezone", "currency", "event_cooldown_minutes", "allowed_event_sources"}:
        raise ValueError("La configuración no coincide con el contrato.")
    token(c["project"])
    if not isinstance(c["currency"], str) or not re.fullmatch(r"[A-Z]{3}", c["currency"]):
        raise ValueError("Moneda inválida.")
    if type(c["event_cooldown_minutes"]) is not int or not 0 <= c["event_cooldown_minutes"] <= 10080:
        raise ValueError("Cooldown inválido.")
    if not isinstance(c["allowed_event_sources"], list) or not c["allowed_event_sources"]:
        raise ValueError("Configura las fuentes autorizadas.")
    for source in c["allowed_event_sources"]:
        token(source)
    return c, ZoneInfo(c["timezone"])


def database(path, config):
    path = Path(path)
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    db = sqlite3.connect(path, timeout=15, isolation_level=None)
    try:
        db.executescript("""
          CREATE TABLE IF NOT EXISTS identity(project TEXT PRIMARY KEY, currency TEXT, zone TEXT);
          CREATE TABLE IF NOT EXISTS event(id TEXT PRIMARY KEY, kind TEXT, entity TEXT, source TEXT,
              occurred TEXT, received TEXT, disposition TEXT, priority TEXT, action TEXT);
          CREATE INDEX IF NOT EXISTS event_lookup ON event(kind, entity, source, received);
        """)
        db.execute("BEGIN IMMEDIATE")
        signature = (config["project"], config["currency"], config["timezone"])
        row = db.execute("SELECT project,currency,zone FROM identity").fetchone()
        if row is None:
            db.execute("INSERT INTO identity VALUES (?,?,?)", signature)
        elif row != signature:
            raise ValueError("La base pertenece a otro proyecto, moneda o zona.")
        db.commit()
        return db
    except Exception:
        db.close()
        raise


def ingest(db, config, event, now):
    if not isinstance(event, dict) or set(event) != METADATA:
        raise ValueError("Evento no cumple el contrato: no se permite texto libre.")
    eid, kind, entity, source = (token(event[k]) for k in ("event_id", "kind", "entity", "source"))
    occurred = timestamp(event["occurred_at"])
    if kind not in RULES or source not in config["allowed_event_sources"]:
        raise ValueError("Tipo de evento o fuente no autorizados.")
    if occurred > now + timedelta(minutes=5):
        raise ValueError("Fecha futura fuera de tolerancia.")
    values = (kind, entity, source, occurred.isoformat())
    priority, action = RULES[kind]
    db.execute("BEGIN IMMEDIATE")
    try:
        existing = db.execute("SELECT kind,entity,source,occurred FROM event WHERE id=?", (eid,)).fetchone()
        if existing:
            if existing != values:
                raise ValueError("El ID ya existe con otro contenido.")
            db.commit()
            return {"status": "duplicate", "event_id": eid}
        threshold = (now - timedelta(minutes=config["event_cooldown_minutes"])).isoformat()
        recent = db.execute(
            "SELECT 1 FROM event WHERE kind=? AND entity=? AND source=? AND disposition='alert' "
            "AND received>? LIMIT 1", (kind, entity, source, threshold)).fetchone()
        disposition = "logged" if priority == "INFO" else "cooled_down" if recent else "alert"
        db.execute("INSERT INTO event VALUES (?,?,?,?,?,?,?,?,?)",
                   (eid, *values, now.isoformat(), disposition, priority, action))
        db.commit()
    except Exception:
        db.rollback()
        raise
    return {"status": disposition, "event_id": eid, "priority": priority, "action": action}


def scan(db, config, inbox, now):
    """Process a bounded batch of locally queued events; move invalid payloads to review."""
    if not inbox.is_dir() or inbox.is_symlink():
        raise ValueError("Inbox local inexistente o inválido.")
    processed, rejected = inbox / "processed", inbox / "rejected"
    for folder in (processed, rejected):
        if folder.is_symlink():
            raise ValueError("Directorio de archivo inválido.")
        folder.mkdir(mode=0o700, exist_ok=True)
    stats = {"scanned": 0, "invalid": 0, "alert": 0, "duplicate": 0,
             "cooled_down": 0, "logged": 0}
    for path in sorted(inbox.glob("*.json"))[:500]:
        if path.is_symlink() or not path.is_file():
            continue
        stats["scanned"] += 1
        try:
            if path.stat().st_size > 8192:
                raise ValueError("Archivo fuera de tamaño.")
            status = ingest(db, config, read_json(path), now)["status"]
            target = processed
        except (ValueError, TypeError, KeyError):
            status, target = "invalid", rejected
        except FileNotFoundError:
            # Another scan consumed it between directory listing and read.
            stats["scanned"] -= 1
            continue
        stats[status] += 1
        try:
            from uuid import uuid4
            path.rename(target / (uuid4().hex + ".json"))
        except FileNotFoundError:
            pass
    return stats


def validate_metric_fields(row, extra=()):
    if not isinstance(row, dict) or set(row) - {*METRICS, *extra}:
        raise ValueError("El snapshot contiene campos no admitidos.")
    for key in METRICS:
        value = row.get(key)
        if value is not None and (type(value) is not int or value < 0):
            raise ValueError("Métricas: enteros no negativos o null.")


def validate_snapshots(rows, currency):
    result = {}
    if not isinstance(rows, list):
        raise ValueError("Snapshots debe ser una lista.")
    for row in rows:
        validate_metric_fields(row, ("day", "currency", "by_channel"))
        day = date.fromisoformat(row["day"])
        if day in result or row.get("currency") != currency:
            raise ValueError("Fecha duplicada o moneda de snapshot distinta.")
        breakdown = row.get("by_channel", {})
        if not isinstance(breakdown, dict) or set(breakdown) - CHANNELS:
            raise ValueError("Desglose de canal inválido.")
        for channel_row in breakdown.values():
            validate_metric_fields(channel_row)
        for key in METRICS:
            values = [c.get(key) for c in breakdown.values()]
            if row.get(key) is not None and sum(v for v in values if v is not None) > row[key]:
                raise ValueError("Los canales superan el total.")
        result[day] = row
    return result


def snapshots(path, currency):
    return {} if path is None else validate_snapshots(read_json(path), currency)


def window(rows, days):
    result = {
        "from": str(days[0]), "through": str(days[-1]),
        "missing_days": [str(d) for d in days if d not in rows],
        "totals": {k: sum(rows[d][k] for d in days)
                   if all(d in rows and rows[d].get(k) is not None for d in days) else None
                   for k in METRICS}
    }

    labels = {label for d in days for label in rows.get(d, {}).get("by_channel", {})}
    if labels:
        result["by_channel"] = {}
        for label in sorted(labels):
            parts = [rows.get(d, {}).get("by_channel", {}).get(label) for d in days]
            result["by_channel"][label] = {
                "missing_days": [str(d) for d, part in zip(days, parts) if part is None],
                "totals": {k: sum(part[k] for part in parts)
                           if all(part is not None and part.get(k) is not None for part in parts)
                           else None for k in METRICS}
            }
    return result


def report(db, config, zone, mode, now, rows):
    local_date = now.astimezone(zone).date()
    if mode == "daily":
        first = local_date - timedelta(days=1)
        days = [first]
    else:
        this_monday = local_date - timedelta(days=local_date.weekday())
        first = this_monday - timedelta(days=7)
        days = [first + timedelta(days=i) for i in range(7)]
    facts = window(rows, days)
    # Pistas registradas durante el período. Resumir solo el outbox de alertas.
    lower = datetime.combine(days[0], datetime.min.time(), zone).astimezone(timezone.utc)
    upper = datetime.combine(days[-1] + timedelta(days=1), datetime.min.time(), zone).astimezone(timezone.utc)
    counts = dict(db.execute("SELECT kind,COUNT(*) FROM event WHERE disposition='alert' "
                             "AND received>=? AND received<? GROUP BY kind",
                             (lower.isoformat(), upper.isoformat())))
    out = {"project": config["project"], "timezone": config["timezone"], "currency": config["currency"],
           "mode": mode, "generated_at": now.isoformat(), "complete_period": facts, "alerts_recorded": counts,
           "external_actions": False}
    if mode == "weekly":
        out["previous_period"] = window(rows, [d - timedelta(days=7) for d in days])
    return out


def cli():
    os.umask(0o077)
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--config", type=Path, required=True)
    p.add_argument("--db", type=Path, required=True)
    sub = p.add_subparsers(dest="mode", required=True)
    ev = sub.add_parser("event")
    ev.add_argument("input", help="Ruta JSON o '-' para stdin.")
    scanner = sub.add_parser("scan", help="Procesar un lote local sin enviar alertas.")
    scanner.add_argument("inbox", type=Path)
    queued = sub.add_parser("alerts", help="Leer salida local; nunca envía notificaciones.")
    queued.add_argument("--since", required=True, help="ISO 8601 con zona.")
    for m in ("daily", "weekly"):
        s = sub.add_parser(m)
        s.add_argument("--snapshot", type=Path)
        s.add_argument("--out", type=Path, help="Ruta de reporte local; crea una nueva versión por reemplazo atómico.")
    args = p.parse_args()
    try:
        config, zone = get_config(args.config)
        now = datetime.now(timezone.utc)
        with closing(database(args.db, config)) as db:
            if args.mode == "event":
                raw = json.load(sys.stdin) if args.input == "-" else read_json(args.input)
                result = ingest(db, config, raw, now)
            elif args.mode == "scan":
                result = scan(db, config, args.inbox, now)
            elif args.mode == "alerts":
                result = [dict(zip(("event_id", "kind", "entity", "source", "received", "priority", "action"), row))
                          for row in db.execute(
                              "SELECT id,kind,entity,source,received,priority,action FROM event "
                              "WHERE disposition='alert' AND received>=? ORDER BY received,id",
                              (timestamp(args.since).isoformat(),))]
            else:
                result = report(db, config, zone, args.mode, now, snapshots(args.snapshot, config["currency"]))
        output = json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False) + "\n"
        if getattr(args, "out", None):
            import tempfile
            args.out.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
            with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=args.out.parent,
                                             delete=False) as f:
                f.write(output)
                name = Path(f.name)
            try:
                name.replace(args.out)
            finally:
                name.unlink(missing_ok=True)
        else:
            sys.stdout.write(output)
        return 0
    except (OSError, sqlite3.Error, KeyError, TypeError, ValueError, ZoneInfoNotFoundError):
        # No imprime payloads ni datos no confiables en cron o logs.
        print("Error de configuración, archivo o contrato de datos; revisa inputs locales.", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(cli())
