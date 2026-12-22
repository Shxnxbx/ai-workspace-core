# AI Workspace Core — v0.1.1

Núcleo privado de reglas, métodos, estándares y skills reutilizables para TODOS los proyectos actuales y futuros. Independiente de cualquier aplicación, dominio o tecnología.

## Separación de responsabilidades

- **Núcleo:** reglas universales, estándares de ingeniería, protocolos y plantillas.
- **Cada proyecto:** requisitos, arquitectura, código, dependencias, decisiones, estado y backlog propios.
- **Sesión:** objetivo y alcance concretos, evidencia y handoff.

El núcleo no administra repositorios, no contiene un inventario de proyectos, ni almacena el estado, datos o código de proyectos individuales. Incorporar un proyecto nuevo no requiere cambiar este núcleo.

## Arranque desde cualquier dispositivo

> Consulta Shxnxbx/ai-workspace-core, main (o la versión aprobada) y lee AGENTS.md. Aplica sus reglas al repositorio de esta tarea; identifica el repositorio y la rama a partir de mi solicitud o del entorno, lee sus instrucciones locales y estado si existe, y verifica HEAD. Si no puedes acceder al núcleo o identificar el proyecto, indícalo. No cargues otros proyectos ni supongas información del historial.

- Leer [AGENTS.md](AGENTS.md) como punto de entrada y cargar únicamente los documentos relevantes.
- Aplicar [docs/ENGINEERING.md](docs/ENGINEERING.md) y [docs/CONTINUITY.md](docs/CONTINUITY.md) según corresponda.
- Para un proyecto nuevo, adaptar las [plantillas](templates/) dentro de su propio repositorio; no copiar datos ni referencias privadas a repos públicos.
- [PROJECT_STATE.md](PROJECT_STATE.md) describe únicamente la evolución de este núcleo.

El acceso al núcleo tiene que estar autorizado y disponible en cada entorno. No sincroniza chats ni instala skills automáticamente.

## Validación

`python scripts/validate.py` (Python 3, sin dependencias externas).

No almacenar claves, secretos, datos personales ni conversaciones completas. Las herramientas externas son opcionales, sujetas a disponibilidad, permisos, coste y necesidad.
