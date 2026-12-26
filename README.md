# AI Workspace Core — v0.27.0

[Coste de activación, lotes y cálculo local](docs/ACTIVATION.md).

[Comparación de cuatro escenarios frente a la directa](docs/TEAM_TRIAL.md).

[Composición de equipos por tarea](docs/TEAM.md).

[Inicialización desde GitHub](docs/BOOTSTRAP.md) y referencias al contrato en [coordinación](docs/PEER_CYCLE.md).

[Índice y carga selectiva](docs/POINTERS.md). Consulta [manifest.json](manifest.json) solo para resolución manual.

[Reposo por eventos y medición por participante](docs/EVENTS.md).

[Coordinación directa entre chats](docs/PEER_CYCLE.md). Entrega, devolución, corrección y dictamen con autorización local y trazabilidad nativa.

[Activación adaptativa](docs/ADAPTIVE.md). Vía directa por defecto y evaluación de proyectos completos frente a la misma entrega sin módulos adicionales.

[Calidad y autonomía en varias sesiones](docs/AUTONOMY.md). Continuidad opcional, comprobación de regresiones y consumo por entrega frente a ejecución directa.

[Comparación con ejecución directa](docs/DIRECT.md). Series por proyecto con control de agrupación, calidad, reintentos, tiempo y consumo.

[Contexto selectivo y medición por tarea](docs/FOCUS.md). Extractos con revisión y reutilización de evidencia verificada.

[Salida estructurada](docs/OUTPUT.md). Reconstrucción local opcional de claves repetidas en registros de esquema fijo.

[Consultas compatibles de solo lectura](docs/UNCACHED.md). Agrupación opcional con validación de fuentes y medición de entrada sin caché.

[Uso eficiente de fuentes y traspasos](docs/EFFICIENCY.md). Preparación opcional de archivos pequeños de solo lectura y comparación de consumo condicionada a la calidad.

[Coordinación automática acotada y seguimiento local](docs/BACKGROUND.md). Requiere autorización explícita por tarea y destinos. Desactivada por defecto.

La [coordinación entre chats](docs/MULTICHAT.md) registra delegación, traspasos y seguimiento por proyecto. Uso opcional y local.

[Especialistas, CLI independiente y medición por árbol](docs/RELEASE_011.md).

Reglas comunes para todos los proyectos, con carga bajo demanda. Sin inventario, estado de aplicaciones ni código de otros proyectos.

**Principio rector: primero mejorar la calidad del resultado; después optimizar recursos. Una optimización que reduce tokens pero empeora los resultados no es una optimización.** El contexto que evita errores, mejora evidencia o aporta precisión es inversión útil. El presupuesto de tamaño no es un límite al razonamiento ni a la investigación necesarios.

## Cómo funciona

- [AGENTS.md](AGENTS.md): reglas breves y selección por tipo de tarea; se leen siempre.
- [playbooks/](playbooks/): cambio de código, revisión, investigación. Leer solo el aplicable (o combinar si el riesgo lo justifica).
- [docs/ENGINEERING.md](docs/ENGINEERING.md) y [docs/CONTINUITY.md](docs/CONTINUITY.md): referencia transversal y traspaso.
- [templates/](templates/): contienen únicamente la estructura para reglas y estado locales.

No incrementar las reglas siempre cargadas cuando una regla sea específica de una tarea. No duplicar reglas comunes en nuevos proyectos; las locales existentes deben revisarse antes de migrar o eliminar nada. El núcleo no sustituye contratos, decisiones o protocolos de dominio.

## Codex en ordenador (una vez)

Clonar el núcleo privado y revisar el commit aprobado, desde una ubicación estable:

```powershell
git clone https://github.com/Shxnxbx/ai-workspace-core.git
cd ai-workspace-core
python scripts/install_global.py --apply
python scripts/install_global.py --check
```

El instalador escribe la guía corta en CODEX_HOME/AGENTS.md (por defecto ~/.codex/AGENTS.md) e incluye la ruta absoluta del clon para módulos bajo demanda. No clona, ejecuta Codex, cambia permisos, instala dependencias ni modifica proyectos. Rechaza una guía global ajena/editada y avisa si existe un override activo; integrar esas reglas manualmente antes de volver a ejecutar. No copia los playbooks al prompt.

Abrir una sesión nueva de Codex en cualquier proyecto y pedir: "Enumera las reglas globales y locales activas y qué módulo cargarías para corregir un bug; no edites nada". Comprobar la ruta del núcleo. La instalación no está demostrada hasta realizar esta prueba en el equipo.

Al actualizar: revisar la versión, git pull --ff-only en el clon y repetir --apply y --check; iniciar otra sesión. No actualizar automáticamente por tarea. Si se mueve el clon, repetir la instalación. No publicar la ubicación privada en repos públicos.

## ChatGPT móvil o entornos sin el instalador

> Consulta Shxnxbx/ai-workspace-core en main (o versión aprobada) y lee solo AGENTS.md. Aplica la ruta pertinente según mi tarea y las reglas locales del proyecto. Si falta acceso, dilo.

## Vía directa para tareas sencillas

Si la consulta es inequívoca, de solo lectura y bajo riesgo (por ejemplo verificar una versión desde un campo concreto), evita módulos, planes y búsquedas amplias. Lee la fuente exacta y verifica lo imprescindible. Si hay modificación, riesgo, ambigüedad o necesidad de evidencia adicional, escala a la ruta pertinente. No omitas instrucciones locales aplicables ni controles de seguridad. Codex carga la guía global al iniciar; no volver a pedirla por rutina durante esa sesión. En chat sin carga automática, una tarea trivial no exige recuperar todo el núcleo si no se ha pedido expresamente consultarlo y ya se conocen las reglas mínimas aplicables.

## Tokens medidos por Codex

Para comparar dos ejecuciones en sesiones nuevas, con modelo, esfuerzo, revisión, permisos y criterio de aceptación equivalentes, desde el directorio de cada escenario:

```powershell
codex exec --json --ephemeral --sandbox read-only "Verifica la versión del proyecto. Responde exactamente con el valor version. No modifiques nada." > before.jsonl
# Repetir en el escenario optimizado, guardando after.jsonl.
python scripts/token_usage.py --before before.jsonl --after after.jsonl --expect 0.6.0+6
```

El ejemplo es una tarea de lectura. Ejecutar solo pruebas autorizadas; no usar credenciales de API o generar gasto adicional sin consentimiento. En Windows PowerShell, redireccionar en UTF-8 (PowerShell 7 recomendado; el analizador también admite UTF-16 con BOM). Adaptar rutas al directorio del núcleo. Los archivos JSONL pueden contener texto de trabajo privado; conservarlos localmente, no publicarlos. El comparador acepta exactamente un turno completado por archivo, detecta errores y comprueba la respuesta esperada si se indica. No confunde tokens de caché con tokens nuevos, ni suma caché al total.

## Migrar reglas existentes y medir

Antes de retirar una regla local, sigue [docs/MIGRATION.md](docs/MIGRATION.md). El comparador `scripts/context_budget.py` cuantifica exclusivamente bytes de archivos que se le indican; no estima tokens ni inspecciona el proyecto automáticamente.

## Selección de herramientas

La guía [TOOL_SELECTION](docs/TOOL_SELECTION.md) define la selección por fuente de verdad, disponibilidad, permisos, coste y verificación. `scripts/select_tools.py` es un planificador determinista opcional: recibe una intención y un inventario explícito, devuelve la ruta recomendada y alternativas; no descubre ni llama servicios. No cargarlo para una tarea evidente.

## Recuperación de fallos y arquitectura de agentes

[FAILURE_RECOVERY](docs/FAILURE_RECOVERY.md) define cómo evitar bucles, duplicación de escrituras y falsos éxitos. `scripts/failure_recovery.py` recomienda un siguiente paso a partir de evidencia explícita; no ejecuta acciones. [AGENTS_ARCHITECTURE](docs/AGENTS_ARCHITECTURE.md) describe perfiles reutilizables y contratos de colaboración, sin activar agentes ni delegar automáticamente.

## Verificador reutilizable

El [perfil Codex](agents/verifier.toml) y la [skill](skills/verifier/SKILL.md) comparten exactamente las instrucciones de revisión. Cargar solo cuando la revisión independiente aporte valor. [Configuración y uso](docs/VERIFIER.md).

## Orquestación y primera puesta en marcha

[ORCHESTRATION](docs/ORCHESTRATION.md) define cuándo el agente principal pasa a coordinar, cómo delegar y cómo cerrar sin falsos éxitos. No instala un segundo coordinador ni requiere especialistas en consultas triviales. [DESKTOP_SETUP](docs/DESKTOP_SETUP.md) permite retomar la configuración desde cualquier dispositivo, sin depender de un chat previo.

## Mejora continua

[SELF_IMPROVEMENT](docs/SELF_IMPROVEMENT.md) convierte fallos y oportunidades comprobables en propuestas, pruebas y revisión sin autoaprobar cambios. `scripts/review_improvement.py` verifica la consistencia de un expediente, no la autenticidad de sus evidencias ni la autorización.

## Evaluaciones de calidad

La [batería de evaluación](docs/EVALUATION.md) es opcional, fuera del contexto normal. Cinco casos sintéticos con criterios verificables, comparación de resultados y puerta de calidad antes de comparar recursos. No demuestra calidad real hasta ejecutar ensayos controlados con agentes.

## Validación del núcleo

`python scripts/validate.py`
`python -m unittest discover -s tests -v`

La guía global tiene un límite de tamaño estructural de 2 KiB antes de añadir la ruta local. Es un presupuesto de bytes, no una medición de tokens ni una garantía de consumo. Comparar tareas equivalentes por contexto cargado, coste/uso disponible, iteraciones y calidad antes de afirmar ahorro real.
