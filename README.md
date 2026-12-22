# AI Workspace Core — v0.1.0

Núcleo privado de continuidad y trabajo asistido por IA. No es Atlas ni Product Intelligence: establece la infraestructura común, sin copiar su lógica.

## Inicio rápido

1. Lee [AGENTS.md](AGENTS.md) y [PROJECT_STATE.md](PROJECT_STATE.md).
2. Identifica el proyecto en [projects.json](projects.json). No leas repositorios ajenos a la tarea.
3. Sigue el [protocolo de continuidad](docs/CONTINUITY.md) y las reglas de [eficiencia y calidad](docs/ENGINEERING.md).
4. Si el proyecto aún no está integrado, propón una PR con los archivos de [templates](templates/) antes de modificar su código.
5. Actualiza el estado del proyecto y las referencias de evidencia al cerrar tareas.

**Prompt de arranque desde cualquier dispositivo:**

> Lee Shxnxbx/ai-workspace-core, rama main: AGENTS.md y projects.json. Localiza el repositorio de mi tarea, verifica su rama y estado real, lee sus instrucciones y archivos relevantes. Si no puedes acceder a alguno, indícalo. Continúa sin asumir información del historial ni hacer cambios fuera del alcance.

La conexión a GitHub y el acceso al núcleo deben estar disponibles en cada entorno. No existe sincronización automática de chats ni instalación automática de skills por alojarlas aquí. Antes de usar el prompt en main, la PR inicial tiene que integrarse.

## Validación

`python scripts/validate.py` (Python 3, sin dependencias externas).

## Límites
- El repositorio de cada proyecto es autoridad sobre su implementación; este núcleo es autoridad sobre convenciones comunes aprobadas.
- Nunca subir API keys, tokens, contraseñas, datos personales ni conversaciones completas.
- Los complementos Context7, Firecrawl y FMP son herramientas opcionales cuando estén accesibles; no sustituir evidencia faltante por suposiciones.
