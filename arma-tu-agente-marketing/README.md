# Marketing · Arma tu Agente · v2.0

**¿Qué arreglo primero para que me escriban más clientes?** Tu agente revisa tu marketing, elige un solo atasco y te deja un plan de 14 días con lo que haces tú y lo que te prepara él.

Es el área de Marketing del método Arma tu Agente: **un agente, 5 áreas** (Tecnología, Marketing, Ventas, Operaciones y Finanzas).

## Sin instalar nada (5 minutos)

Abre [Empezar](EMPEZAR.md), copia el bloque en Claude o en ChatGPT y cambia tres datos. Sirve desde el celular.

## Instalar en Claude Code o Codex

1. Descarga el repositorio (**Code → Download ZIP** en GitHub) o clónalo.
2. Copia la carpeta completa `arma-tu-agente-marketing`:
   - en Claude Code, a `.claude/skills/` de tu proyecto, o a `~/.claude/skills/` para tenerla en todos tus proyectos;
   - en Codex, a `.agents/skills/`.
   Si ya tienes una versión anterior, compárala antes de reemplazarla.
3. Dale el primer encargo, con `/arma-tu-agente-marketing` en Claude Code o `$arma-tu-agente-marketing` en Codex:

> Mi negocio es [qué vendes y a quién]. Mi web o Instagram es [link]. En Marketing me gustaría [lo que quieres lograr en 14 días]. Dame el plan de 14 días. No publiques, no envíes ni gastes nada.

Si en la carpeta de tu agente tienes `mi-negocio.md` (la ficha del Paso 0), el skill la lee y te pregunta menos. Si no existe, te ofrece crearla con [esta plantilla](assets/mi-negocio.md).

## Qué hay en esta carpeta

- `SKILL.md`: las instrucciones del agente.
- `EMPEZAR.md`: el encargo para copiar y pegar, sin instalar nada.
- `assets/`: la ficha del negocio, la plantilla del plan y el estado de Marketing.
- `references/`: guías cortas que el agente lee solo cuando hacen falta (canales, contenido, medir, tipos de negocio y un ejemplo de plan).
- `avanzado/`: **opcional**, para quien usa terminal y quiere reportes diarios con sus propios datos. No hace falta para el plan.
