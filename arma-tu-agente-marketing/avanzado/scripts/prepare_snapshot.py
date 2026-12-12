#!/usr/bin/env python3
"""Convert an authorized, aggregate local CSV to runner JSON. No network."""
import argparse
import csv
import json
import re
import sys
from pathlib import Path
from marketing_ops import METRICS, validate_snapshots, get_config


def convert(path, currency):
    rows, seen = {}, set()
    with Path(path).open(encoding="utf-8-sig", newline="") as source:
        reader = csv.DictReader(source)
        fields = reader.fieldnames or []
        required = {"day", "currency", "channel"}
        if not required.issubset(fields) or len(set(fields)) != len(fields):
            raise ValueError("Encabezado inválido.")
        if set(fields) - required - set(METRICS) or not set(fields).intersection(METRICS):
            raise ValueError("Incluye solo métricas admitidas.")
        for line in reader:
            if None in line or any(value is None for value in line.values()):
                raise ValueError("Fila incompleta.")
            day, code, channel = (line[key].strip() for key in ("day", "currency", "channel"))
            if not re.fullmatch(r"\d{4}-\d\d-\d\d", day) or code != currency:
                raise ValueError("Fecha o moneda inválida.")
            key = (day, channel)
            if key in seen:
                raise ValueError("Día y canal repetidos.")
            seen.add(key)
            out = rows.setdefault(day, {"day": day, "currency": code})
            values = {}
            for k in set(fields).intersection(METRICS):
                value = line[k].strip()
                if value and not re.fullmatch(r"[0-9]+", value):
                    raise ValueError("Las métricas deben ser conteos o unidades menores.")
                values[k] = int(value) if value else None
            if channel:
                out.setdefault("by_channel", {})[channel] = values
            else:
                out.update(values)
    data = [rows[day] for day in sorted(rows)]
    validate_snapshots(data, currency)
    return data


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--config", required=True)
    p.add_argument("csv")
    args = p.parse_args()
    try:
        config, _ = get_config(args.config)
        print(json.dumps(convert(args.csv, config["currency"]), indent=2, sort_keys=True))
    except (OSError, ValueError, TypeError, KeyError, csv.Error):
        print("No se pudo preparar el snapshot: revisa el contrato CSV.", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
