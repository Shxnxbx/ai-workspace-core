# Continuidad: iniciar, trabajar, cerrar

Si una entrega atraviesa varias sesiones, puedes comprobar la revisión y el artefacto con [continuidad verificada](AUTONOMY.md). Evita traspasos innecesarios.

## Inicio
1. Identificar el proyecto objetivo por solicitud del usuario o entorno de trabajo. Si hay ambigüedad, confirmar antes de trabajar; no depender de inventarios centrales.
2. Obtener rama objetivo y HEAD mediante Git/GitHub. Consultar AGENTS.md local (incluidos los que apliquen a subdirectorios), PROJECT_STATE.md si existe y archivos afectados.
3. Comparar el estado escrito con el código y CI. Si discrepan, la revisión verificable manda. Identificar decisiones pendientes antes de escribir.
4. Si se usa un núcleo central, registrar su versión/commit consultado. El núcleo privado no se debe copiar íntegramente a repos públicos.

## Cierre
Dejar un handoff pequeño en PROJECT_STATE.md o como comentario de PR respetando permisos:
- Fecha, alcance, rama y referencia de commit/PR.
- Hecho y no hecho.
- Pruebas ejecutadas, resultado y evidencia; sin testear se indica expresamente.
- Riesgos, bloqueos y decisiones pendientes.
- Un siguiente paso accionable.

El estado pertenece al repositorio del proyecto, nunca al núcleo compartido. El estado describe la última revisión, no garantiza el estado de HEAD futuro. En caso de trabajo concurrente, leer antes de escribir y no sobrescribir cambios ajenos. El commit que contiene un estado puede no ser el commit de código que describe; distinguir ambos.

## Traspaso entre dispositivos
Abrir el mismo repositorio y rama o indicar la PR exacta. Leer el núcleo explícitamente si el entorno tiene permiso. Evitar depender de memoria, historial o una conversación concreta.
