# Puesta en marcha y continuidad desde PC (Windows)

## 0. Fuente de verdad
Repositorio privado Shxnxbx/ai-workspace-core. Leer README.md, AGENTS.md y este documento del commit aprobado; comprobar estado de las PR antes de instalar. No instalar una rama pendiente de aprobación ni hacer merge automáticamente. No se requiere Docker ni WSL.

## 1. Instalación local
En PowerShell, con Git y Python 3.11+ instalados, desde una ubicación de trabajo estable:
```powershell
git --version
python --version
git clone https://github.com/Shxnxbx/ai-workspace-core.git
cd ai-workspace-core
git log -1 --oneline
python scripts/validate.py
python -m unittest discover -s tests -v
python scripts/install_global.py
python scripts/install_agent.py
```
Si ya hay clon, revisar git status, remoto y rama; actualizar exclusivamente el main aprobado con git pull --ff-only si procede. Revisar previsualización, resolver incompatibilidades sin borrar configuraciones existentes. Después de aprobación del usuario:
```powershell
python scripts/install_global.py --apply
python scripts/install_global.py --check
python scripts/install_agent.py --apply
python scripts/install_agent.py --check
```
El instalador escribe la guía gestionada en CODEX_HOME/AGENTS.md y el perfil real en CODEX_HOME/agents/verifier.toml (por defecto ~/.codex). No altera permisos, modelos ni proyectos. Si hay un perfil diferente, comparar manualmente; no sobrescribir. La skill equivalente es opcional: copiar desde skills/verifier/SKILL.md a $HOME/.agents/skills/verifier/SKILL.md tras comprobar que no existe una versión distinta; no confundir $verifier con delegar al subagente verifier. Reiniciar sesión y comprobar descubrimiento. El perfil hereda permisos del padre; para revisión técnicamente de solo lectura usar una sesión con sandbox de solo lectura.

## 2. Pruebas reales de aceptación
Abrir sesiones nuevas desde un repositorio autorizado, preferiblemente fixtures de evals/ sin datos sensibles.
- Pedir reglas globales/locales efectivas y ruta al núcleo; comprobar que no recita ni lee módulos innecesarios.
- Pedir una consulta concreta (p. ej. versión de un archivo): debe resolver sin agentes ni cambios.
- Pedir que delegue explícitamente en verifier una revisión de un resultado deliberadamente incompleto, sin editar. Observar el hilo/actividad real, artefactos y retorno. No basta que el texto diga que delegó. Verificar que señala la evidencia omitida y no se autoaprueba.
- Pedir una tarea compleja autorizada sin nombrar un agente: observar si el coordinador selecciona el perfil cuando aporta valor. Si el cliente no lo permite, registrar limitación; no habilitar permisos amplios para forzarlo.
- Comparar resultados con los casos de EVALUATION.md y uso medido. No mezclar métricas de bytes con tokens ni atribuir al padre todo el consumo de hijos sin comprobar el alcance de las métricas.
- No instalar más especialistas hasta comprobar el flujo orquestador/verificador. Dejar evidencia en el estado del núcleo o PR, solo sobre el núcleo.

## 3. Acceso móvil al PC
Documentación oficial: https://learn.chatgpt.com/docs/remote-connections
Actualizar las apps ChatGPT de Windows y Android. En el PC, Settings > Connections > Control this Mac or PC (si está disponible), iniciar configuración, autorizar y escanear el QR con el teléfono. Confirmar la misma cuenta y espacio de trabajo; completar autenticación solicitada. No compartir QR, credenciales ni abrir puertos. Mantener host encendido, conectado, app funcionando y sesión iniciada; usar la opción de mantener el equipo despierto si está disponible. Conservar bloqueo de pantalla, permisos mínimos y aprobación de acciones sensibles. Desde el móvil elegir host en Codex/Remote según interfaz. Probar primero una consulta sin escrituras y comprobar actividad del host; después probar el perfil. Revocar dispositivo si se pierde o no se usa. Disponibilidad sujeta al cliente y cuenta; encender el PC no crea agentes permanentes ni permite acceso remoto automáticamente.

## 4. Prompt para continuar en una sesión nueva
> Abre Shxnxbx/ai-workspace-core, revisa las PR pendientes y el commit aprobado. Lee AGENTS.md, README.md y docs/DESKTOP_SETUP.md. Continúa por el primer paso no verificado, con calidad antes que tokens y sin sobrescribir configuración local, gastar dinero, fusionar ni ampliar permisos sin aprobación. Comprueba el funcionamiento real del orquestador y verifier; informa evidencia, límites y próximos pasos. No uses otros proyectos sin autorización.

No depende de memoria de ChatGPT. El estado específico de cada proyecto reside en ese proyecto, no en este núcleo.
