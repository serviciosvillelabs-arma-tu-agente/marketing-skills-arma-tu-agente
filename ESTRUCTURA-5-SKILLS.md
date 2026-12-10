# Propuesta · Estructura común para los 5 skills de Arma tu Agente

Borrador para que Álvaro decida. El skill de Marketing (v2.0) ya sigue esta forma y sirve de molde para los otros cuatro.

## La idea de fondo

Arma tu Agente es **un agente con 5 áreas**, no 5 agentes. Los 5 skills tienen que sentirse como capítulos de lo mismo: la misma forma de entrar, el mismo primer encargo, la misma forma de entregar y la misma ficha del negocio de base. Si alguien aprendió a usar uno, ya sabe usar los otros cuatro.

## Nombres

- **Áreas, tal como se dicen en público:** Tecnología, Marketing, Ventas, Operaciones y Finanzas.
- **Carpeta del skill y `name`:** `arma-tu-agente-<area>`, en minúsculas y sin tildes:
  - `arma-tu-agente-tecnologia` (el Paso 0)
  - `arma-tu-agente-marketing` (este)
  - `arma-tu-agente-ventas`
  - `arma-tu-agente-operaciones`
  - `arma-tu-agente-finanzas`

  El prefijo común hace que en `.claude/skills/` queden juntos y que se entienda que son parte de lo mismo.
- **Título visible:** «<Área> · Arma tu Agente» (por ejemplo, «Ventas · Arma tu Agente»).
- **Archivos compartidos:** `mi-negocio.md` (la ficha del negocio) y `estado-<area>.md` (lo que recuerda cada área).
- Pendiente de Álvaro: si la marca se escribe «Arma tu Agente» o «Arma tu agente». La ontología usa la segunda y este repositorio usa la primera; conviene fijar una.

## Forma de cada carpeta

```
arma-tu-agente-<area>/
├── README.md        qué hace, empezar sin instalar, instalar en Claude Code o Codex
├── EMPEZAR.md       el encargo para copiar y pegar en Claude o ChatGPT (5 minutos)
├── SKILL.md         las instrucciones del agente (menos de 150 líneas)
├── assets/
│   ├── mi-negocio.md        ficha común, idéntica en los 5
│   ├── plan-14-dias.md      plantilla de la entrega de esa área
│   └── estado-<area>.md     memoria del área, para quien trabaja con archivos
├── references/      3 a 5 guías cortas, en español, que se leen solo si hacen falta
│   └── ejemplo-plan.md      un caso ficticio completo con Rodrigo o Maca
└── avanzado/        opcional: scripts y pruebas, solo si el área lo necesita
```

## SKILL.md: las mismas secciones en los 5

1. **Frontmatter.** `name: arma-tu-agente-<area>` y una `description` que parta con «<Área> · Arma tu Agente», diga qué entrega, liste las frases con que la gente pide ayuda en esa área (aunque no nombre el área) y diga qué le toca a otra área.
2. **El método en dos líneas.** Un agente, 5 áreas, y qué cubre esta. Dónde empieza y dónde termina, y a qué área le pasa la posta.
3. **Cómo hablar.** Tuteo chileno, sin jerga, «sin costo», nunca prometer resultados.
4. **Paso 1 · Mira lo que ya existe.** `mi-negocio.md`, `estado-<area>.md`, el resultado del diagnóstico y lo público.
5. **Paso 2 · Pregunta solo lo que falta.** Máximo 4 preguntas, en un solo mensaje.
6. **Paso 3 · Encuentra el atasco.** Un camino de 3 tramos propio del área y un solo atasco.
7. **Paso 4 · Entrega el plan de 14 días.** Con la misma forma en todas las áreas (ver abajo).
8. **Cuándo leer más.** Una línea por archivo de `references/`.
9. **Lo que el agente nunca hace solo.** El mismo bloque en los 5.
10. **Autor y comunidad.**

### Un camino de 3 tramos por área (borrador)

- **Tecnología:** Sabe (la ficha del negocio) → Ordena (la carpeta y las reglas) → Avisa (qué revisas tú y cuándo).
- **Marketing:** Te ven → Te entienden → Te escriben.
- **Ventas:** Contactas → Cotizas → Cierras (con seguimiento).
- **Operaciones:** Partes (implementación) → Entregas → Atiendes (soporte y reclamos).
- **Finanzas:** Facturas → Cobras → Proyectas la caja.

## El primer encargo: la misma frase en los 5

> Mi negocio es [qué vendes y a quién]. Mi [web, Instagram o planilla] es [link o «te la pego»]. En [Área] me gustaría [lo que quieres lograr en 14 días]. Dame el plan de 14 días. No publiques, no envíes ni gastes nada.

En `EMPEZAR.md` va el bloque largo, con las reglas, para que funcione aunque el skill no esté instalado. Los pasos son siempre los mismos: abre un chat, copia, cambia tres datos, envía.

## La entrega: la misma forma en los 5

1. Tu foto de <Área> hoy (lo vi, me contaste, supongo).
2. El atasco, uno solo, con su porqué.
3. Semana 1 y semana 2, por bloques de días: **qué haces tú** (con minutos) y **qué te deja listo tu agente** (un resultado para tu visto, nunca una función).
4. Una sola cifra para mirar.
5. El día 14: seguir, ajustar o parar.
6. La tarea fija semanal del área. Coincide con la «primera skill» que muestra el diagnóstico:
   - Marketing: tu contenido de la semana.
   - Ventas: tus cotizaciones y seguimientos.
   - Operaciones: tus respuestas y minutas.
   - Finanzas: tu lista de cobranza (cada lunes, quién te debe y los recordatorios en borrador).
   - Tecnología: tu ficha del negocio al día (el diagnóstico todavía no le pone nombre; propuesta).
7. Lo que viene: qué otra área conviene mirar.

## La ficha común `mi-negocio.md`

La crea el Paso 0 (Tecnología) y la leen las otras cuatro áreas. Es el hilo que hace que sean **un** agente: el dueño cuenta su negocio una vez y cada área lo aprovecha. Hoy vive dentro de la carpeta de Marketing (`assets/mi-negocio.md`) para que el skill funcione solo. Cuando existan los 5, se mueve a una carpeta `compartido/` y cada skill la referencia.

## Material que ya existe para los otros skills

La versión 1.1 de este repositorio traía guías que no son de Marketing y que se sacaron en la v2.0. Siguen en el historial de git (commit `52fa8a7`, carpeta `ultimate-marketing-generic/references/`):

- `sales.md`: nurturing, CRM, propuesta, negociación y cierre. Es la base para **Ventas**, y su parte de postventa sirve para **Operaciones**.
- `pricing.md`: precio, ingreso neto y cuánto gastar por cliente. Es la base para **Finanzas**.
- `onboarding.md`: la entrevista y la auditoría. Sirve para **Tecnología** (la ficha del negocio).

## ¿5 repositorios o uno solo?

**Recomendación: un solo repositorio con las 5 carpetas.**

Por qué:

- **Es lo que dice el método.** Un agente con 5 áreas se entiende mejor como un solo lugar con 5 capítulos que como 5 productos sueltos.
- **Para el público no técnico es un solo link.** Una sola página para compartir en el taller, en los correos y en Instagram, y un solo «Download ZIP» que trae todo.
- **La ficha común y las plantillas no se desordenan.** Si cada skill vive en su repositorio, `mi-negocio.md` y el bloque de reglas terminan con 5 versiones distintas.
- **Un solo lugar para comentarios (Issues)** y menos trabajo de mantención para el equipo.
- Quien usa Claude Code o Codex igual copia solo la carpeta que quiere.

Cómo hacerlo sin perder lo que ya está:

- Renombrar este repositorio a algo como `arma-tu-agente-skills`. GitHub redirige solo los links viejos de `marketing-skills-arma-tu-agente`, así que no se rompe nada de lo que ya se compartió.
- Para Claude en el navegador, que pide un .zip por skill, adjuntar un .zip de cada carpeta en cada versión publicada (Releases de GitHub).
- Cuando cada sprint lance su área, se comparte el link directo a la carpeta de esa área (por ejemplo, `.../tree/main/arma-tu-agente-ventas`). Así cada lanzamiento sigue teniendo su propio link.

Cuándo convendrían 5 repositorios: si cada área se fuera a vender por separado, con dueños o licencias distintas, o si se quisiera medir estrellas y visitas por área de forma independiente. Hoy no aplica ninguna de las tres.

## Antes de publicar cualquiera de los 5

- [ ] `EMPEZAR.md` probado en Claude y en ChatGPT, desde el celular.
- [ ] El ejemplo de plan usa a Rodrigo o a Maca y está marcado como ficticio.
- [ ] Ninguna promesa de resultados ni cifras sin fuente.
- [ ] Las pruebas pasan (`python3 -m unittest discover -s avanzado/tests` dentro de la carpeta), incluida la revisión de links e idioma.
- [x] El repositorio tiene licencia MIT (decidido por Álvaro el 10-dic-2026).
