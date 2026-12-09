# Operar sin dejar que el agente actúe a ciegas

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

**Snapshots**: array JSON, una fila agregada por día local completo y moneda. Los montos son unidades menores de la moneda (por ejemplo, centavos para monedas con dos decimales); define estos campos en el diccionario de medición. Omite o usa null para datos faltantes, nunca cero fingido. En modo weekly cada agregado es nulo si falta una medición de alguno de sus días. No sumes recurrentes ni métricas de alcance único entre días; el contrato solo admite conteos aditivos. Los reportes agregan todos los canales; para separar canales produce análisis adicional a partir de un export autorizado.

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
