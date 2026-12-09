# Ultimate Marketing Skill · Edición genérica v1.0

Un paquete de un solo skill con referencias por etapa y un runner opcional de operaciones. El ZIP no instala herramientas, no pide credenciales y no arranca servicios. Es una implementación independiente, no un paquete oficial de los autores que se revisaron.

## Instalación por proyecto
1. Descomprime el ZIP.
2. Desde el proyecto de tu negocio, copia la carpeta completa ultimate-marketing-generic a .claude/skills/ para Claude Code, o a .agents/skills/ para Codex. Si ya existe una versión, revísala antes de reemplazar.
3. En Claude Code invoca /ultimate-marketing-generic; en Codex invoca $ultimate-marketing-generic. Mantén contextos y datos separados por negocio.

Primer encargo (reemplaza los valores entre corchetes):
> Usa ultimate-marketing-generic en modo onboard. Mi web es [URL] y quiero conseguir [objetivo medible] en [plazo]. Revisa primero lo público; si falta algo, pregúntame en bloques cortos. No asumas qué vendo, quién compra, mercado, moneda, canales activos ni presupuesto. Prioriza el principal cuello de botella y dame las primeras acciones de 14 días, qué canal conviene probar o diferir y cómo medirlo. No publiques, no envíes mensajes y no gastes.

## Prueba local sin cuentas
Desde esta carpeta, con Python 3.10+ en macOS/Linux:
```bash
python3 -m unittest discover -s tests -v
RUN_DIR="$(mktemp -d)"
python3 scripts/marketing_ops.py --config assets/ops-config.example.json --db "$RUN_DIR/demo.db" daily
python3 scripts/marketing_ops.py --config assets/ops-config.example.json --db "$RUN_DIR/demo.db" weekly --snapshot assets/snapshots.example.json
mkdir "$RUN_DIR/inbox"
printf '%s\n' '{"event_id":"test_1","kind":"form_save_failed","entity":"landing_demo","occurred_at":"2026-12-08T21:00:00Z","source":"web"}' > "$RUN_DIR/inbox/demo.json"
python3 scripts/marketing_ops.py --config assets/ops-config.example.json --db "$RUN_DIR/demo.db" scan "$RUN_DIR/inbox"
python3 scripts/marketing_ops.py --config assets/ops-config.example.json --db "$RUN_DIR/demo.db" alerts --since 2026-12-08T00:00:00Z
```

El reporte muestra null si faltan datos para el período ejecutado. Las fechas del export de ejemplo son fijas. Antes de programar algo, revisa references/operations.md y assets/crontab.example. Todos los datos incluidos son ficticios. Antes de operar, configura la moneda y zona del negocio. Los scripts no descargan datos por su cuenta: consumen archivos preparados por un exportador o conector autorizado.

Referencias de instalación: [Claude Code](https://code.claude.com/docs/en/skills) · [Codex](https://developers.openai.com/codex/skills/) · [Agent Skills](https://agentskills.io/specification).
