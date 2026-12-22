# AI Workspace Core — v0.3.0

Reglas comunes para todos los proyectos, con carga bajo demanda. Sin inventario, estado de aplicaciones ni código de otros proyectos.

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

## Migrar reglas existentes y medir

Antes de retirar una regla local, sigue [docs/MIGRATION.md](docs/MIGRATION.md). El comparador `scripts/context_budget.py` cuantifica exclusivamente bytes de archivos que se le indican; no estima tokens ni inspecciona el proyecto automáticamente.

## Validación del núcleo

`python scripts/validate.py`
`python -m unittest discover -s tests -v`

La guía global tiene un límite de tamaño estructural de 2 KiB antes de añadir la ruta local. Es un presupuesto de bytes, no una medición de tokens ni una garantía de consumo. Comparar tareas equivalentes por contexto cargado, coste/uso disponible, iteraciones y calidad antes de afirmar ahorro real.
