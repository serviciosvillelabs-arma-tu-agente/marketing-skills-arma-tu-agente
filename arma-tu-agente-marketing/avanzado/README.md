# Avanzado (opcional): reportes con tus propios datos

> **Si no usas terminal, no necesitas esta carpeta.** El plan de 14 días funciona completo en Claude o ChatGPT con [Empezar](../EMPEZAR.md). Esto es para quien ya tiene sus datos en una planilla o sistema, sabe correr Python y quiere un reporte diario y semanal en su propio computador.

**Qué hace:** dos scripts de Python (sin instalar librerías, sin internet) que convierten un CSV con tus números diarios en un reporte, y ordenan avisos de cosas que fallaron (un formulario que no guardó, un tope de gasto alcanzado). Todo queda en archivos locales: no publica, no envía mensajes, no toca tus campañas y no se conecta a ninguna cuenta.

**Qué no hace:** no saca los datos por ti. Alguien (tú, tu planilla o un sistema que ya tengas) tiene que dejar el CSV listo. Tampoco reemplaza un reporte que ya te funcione.

El resto de esta página es técnico.

## Operar sin dejar que el agente actúe a ciegas

## Tres ritmos (ajustar en onboarding)
| Ritmo | Insumos y trabajo | Salida |
|---|---|---|
| Diario, ejemplo 09:05 local | Día completo anterior: salud del sitio/form/checkout/ingestión, gasto contra tope aprobado, lead sin dueño/SLA, propuestas sin próximo paso, ventas y devoluciones. Revisa errores o ausencia de fuente antes de interpretar | Reporte local, máximo tres excepciones y tareas con responsable; sin tocar campañas |
| Semanal, ejemplo lunes 10:10 local | Semana lun–dom anterior vs. previa, mismas zonas, denominadores y atraso. Revisa calidad por etapa, costo por lead calificado, oportunidades, cobros y pérdidas. Lunes decide; mitad de semana QA de experimentos si hay datos; viernes reprioriza solo ante señal nueva | Una decisión, hasta tres experimentos, límites, dueños, evidencias y fechas. Actualiza estado y backlog |
| Eventos, a demanda o cada 15 minutos | Conectores aprobados normalizan eventos hacia inbox local; valida señales clave y agrupa incidentes. Ausencia de eventos no demuestra que todo funcione: comprobar heartbeat en cada fuente | Outbox local consultable. Cualquier Slack/email externo es integración separada y requiere permiso |

Cada rutina necesita dueño, fuente y frescura, condición para actuar, permisos, horario/zona IANA, prueba segura, salida/escalamiento, costo, fecha de revisión y stop. Si una fuente falla no interpretes como cero. Usa reintentos acotados, pausa luego de fallas repetidas, y registra cuándo quedó verificada la recuperación. Los reportes locales no se borran solos: acuerda ventana de retención y responsables.

## Eventos y decisión humana
- P1: fallo confirmado de formulario/checkout/tracking/conector o tope de gasto alcanzado. Verificar en fuente de verdad y escalar al dueño antes de proponer pausa/rollback.
- P2: anuncio rechazado, lead sin atención dentro del SLA, propuesta vencida o reembolso registrado. Agrupar; preparar borrador/tarea interna, sin escribirle al cliente.
- INFO: pago recibido, guardado sin generar alerta. Conciliar con sistema de pagos; onboarding solo bajo sus permisos.
- El runner no calcula el SLA ni el tope a partir de APIs: el adaptador autorizado detecta y emite la señal con evidencia bajo control del negocio. Los resultados del outbox se validan antes de notificar. No leas el cron como garantía de ejecución: verifica última corrida, zona y cadencia.

## Contrato local
Copia el ejemplo de config y cambia el proyecto, moneda, zona, cooldown y lista de fuentes permitidas. Una base por negocio. Usa una carpeta privada con permisos del usuario; guarda config, snapshots, inbox y base fuera del repo o exclúyelos del versionado. Nunca metas PII ni secretos.

**Snapshots**: array JSON, una fila agregada por día local completo y moneda. Los montos son unidades menores de la moneda (por ejemplo, centavos para monedas con dos decimales); define estos campos en el diccionario de medición. Omite o usa null para datos faltantes, nunca cero fingido. En modo weekly cada agregado es nulo si falta una medición de alguno de sus días. No sumes recurrentes ni métricas de alcance único entre días; el contrato solo admite conteos aditivos. Puedes agregar `by_channel` con métricas del mismo día, usando un canal autorizado del contrato. Los totales por canal se reportan aparte; no duplican ni sustituyen el total general. Sin fila explícita, ese canal queda sin dato; si mediste cero, escribe 0. Los canales representan atribuciones exclusivas por métrica; no metas el mismo conteo en dos canales. Ejemplos: `paid_search`, `paid_social`, `organic_search`, `organic_social`, `partners`, `tenders`, `unknown`.

Para servicios, `meetings_booked` cuenta la primera confirmación, `meetings_held` lo que efectivamente ocurrió. El evento informativo `meeting_booked` no alimenta automáticamente el snapshot: el productor agregado sigue siendo la fuente de esa métrica.

Para apps, `signups`, `first_activations` y `first_returns` cuentan hitos únicos por persona **en el día en que ocurren**, no porcentajes. No dividas los regresos de hoy por los registros de hoy. Evalúa tasas con el export por cohorte del sistema de analítica y la [guía de tipos de negocio](../references/tipos-de-negocio.md).

**Eventos**: objeto JSON con event_id estable global por proyecto, kind, entity (ID opaco), occurred_at (ISO con zona) y source permitido. Para idempotencia usa el mismo event_id al reintentar. Al crear un archivo en inbox, escribe primero un temporal y renómbralo a .json de forma atómica. El runner consulta hasta 500 archivos por pasada, registra duplicados sin repetir alertas, agrupa por tipo/entidad/fuente/ventana y archiva válidos e inválidos en processed/rejected. No crea alertas externas. Por exposición de datos, no inyectes al runner archivos originales de leads o payloads completos.

Ejemplo seguro:
```json
{"event_id":"web_test_001","kind":"form_save_failed","entity":"landing_demo","occurred_at":"2026-12-08T21:00:00Z","source":"web"}
```

## Puesta en marcha y stop
1. Ejecutar manualmente con fixture; verificar idempotencia, nulidad de métricas que faltan y alertas. Definir fuente de datos y permisos de cada conexión y validar disponibilidad real.
2. Ejecutar en paralelo con reportes humanos por una semana; comparar con CRM/pagos y verificar si el horario cae bien en la zona real del equipo. En Mac si el equipo duerme o está apagado, cron no es un SLA; usar un host siempre encendido o mecanismo nativo apropiado.
3. Con aprobación, activar solo el calendario de lectura/reporte acordado. Si se quiere un análisis por IA, pasar el reporte local agregado y el estado de proyecto a Claude/Codex en un job separado de solo lectura; el paquete no ejecuta agentes en segundo plano ni conecta servicios por su cuenta.
4. Stop: deshabilitar entradas del scheduler y pausar productores; conservar registros según política. No reactivar automáticamente. Para errores repetidos, falla de acceso, cambio de moneda/zona o ruido alto, congelar recomendaciones y pedir revisión humana. En reactivación, validar un caso de prueba y verificar la siguiente corrida.


## De dónde salen los datos

1. **Ya hay un reporte:** registra quién lo genera, de qué fuentes y con qué permisos. Si entrega lo necesario, usa ese reporte; no reemplaces ni dupliques el proceso.
2. **Hay un export agregado CSV:** usa el conversor local. Las columnas obligatorias son `day,currency,channel`; las demás son métricas admitidas. Deja el canal vacío para el total diario, y deja una cifra vacía si no está disponible. No incluyas nombres, identificadores de clientes ni texto libre.
3. **No hay export:** entrega al dueño un contrato de entrada y una prueba con datos ficticios. El skill no crea acceso por su cuenta. No actives calendario ni notificaciones hasta verificar una corrida real autorizada.

Prueba local desde `avanzado/` (Python 3.10+). El ejemplo contiene datos ficticios de una fecha fija, en pesos chilenos (CLP no tiene decimales, así que las «unidades menores» son pesos) y con la zona `America/Santiago`.

```bash
python3 -m unittest discover -s tests -v
RUN_DIR="$(mktemp -d)"
python3 scripts/prepare_snapshot.py --config ops-config.example.json export.example.csv > "$RUN_DIR/snapshots.json"
python3 scripts/marketing_ops.py --config ops-config.example.json --db "$RUN_DIR/demo.db" daily --snapshot "$RUN_DIR/snapshots.json"
```

Para producción, genera el snapshot en un temporal privado, reemplázalo atómicamente solo si el conversor termina bien y verifica frescura antes de usarlo. Si falla el export, no leas un archivo antiguo como si fuera de hoy. Los productores de eventos son las fuentes autorizadas existentes: emiten solo el contrato local y entregan a la carpeta del runner. La plantilla de cron está inactiva. Antes de activarla, registra productor, dueño, fuente, última corrida exitosa y stop.
