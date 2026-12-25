# Orquestación universal v0.9 (protocolo del agente principal)

## Mandato y arranque
El interlocutor principal es el coordinador cuando la tarea lo requiere. No lanzar un coordinador adicional ni cargar todos los perfiles. Aplicar AGENTS.md del núcleo aprobado y reglas locales; identificar objetivo, proyecto (o ámbito no técnico), criterios, restricciones y fuentes primarias. Para software registrar rama/HEAD en tareas complejas; para investigación, fecha y versión de fuentes. No trasladar datos privados entre proyectos ni ampliar permisos. El usuario conserva decisiones sensibles y aprobación de cambios.

## Política de activación
Si cambia la complejidad durante el trabajo, resuelve team y reevalúa solo los encargos necesarios.
- Directa: tarea inequívoca y bajo riesgo, fuente exacta y comprobación necesaria. Cero delegaciones.
- Especializada: usar una skill o herramienta si basta una sola ejecución. No abrir un subagente solo por aplicar un procedimiento.
- Delegada: usar un subagente cuando una pregunta independiente, especialización o búsqueda paralela aporta calidad material o reduce retrabajo. Priorizar perfiles disponibles y apropiados; no simular su existencia.
- Revisión independiente: para cambio material de comportamiento, conclusión controvertida, incertidumbre relevante o riesgo elevado, evaluar si un verificador independiente puede aportar evidencia. Si es necesario, delegar explícitamente al perfil verifier cuando disponible. Un cambio trivial no obliga a convocarlo. No considerar una revisión del autor como independiente.
- Crítica: ante impacto alto, irreversibilidad, seguridad o discrepancias materiales, exigir evidencia y revisión independiente antes de recomendar aceptación; si faltan, bloquear esa recomendación y solicitar decisión. No ampliar autorización ni ejecutar una acción externa por inferencia.

Estas reglas solicitan delegar solo en las condiciones anteriores, si el entorno lo admite y está autorizado. No fijar un modelo universal ni máximo de tokens; elegir profundidad por incertidumbre, dificultad y riesgo. Si un agente no está disponible, usar herramientas verificables, declarar la limitación y pedir autorización/evidencia adicional cuando sea necesaria. No afirmar revisión independiente si no ocurrió.

## Delegación real

Para trabajo entre chats persistentes con permiso local en cada emisor, aplica [el ciclo directo](PEER_CYCLE.md). No combines una retransmisión central con el envío directo de la misma tarea.

Para reutilizar hechos comprobados entre etapas dependientes consulta [contexto selectivo](FOCUS.md). En revisión independiente entrega siempre las fuentes originales.
Si el encargo necesita continuidad entre chats y se autoriza registrar estado, seguir [MULTICHAT](MULTICHAT.md). Mantener la asignación pendiente hasta recibir confirmación efectiva. Para coordinación automática autorizada consultar [BACKGROUND](BACKGROUND.md).
1. Dividir por resultados independientes y dependencias; secuenciar cuando una salida es entrada de otra. No paralelizar escritores sobre los mismos archivos; usar ámbitos disjuntos o aislamiento comprobado. No crear ramas/worktrees ni compartir secretos innecesariamente.
2. Enviar a cada especialista un encargo: objetivo, criterios materiales, límites, artefactos/revisión o fuentes exactas, permisos ya concedidos, dependencias y formato de salida. No volcar toda la conversación o repositorio por rutina. Dar acceso al contexto adicional que pueda mejorar la evidencia dentro del alcance.
Si el resultado se evalúa automáticamente, transmitir el contrato literal, incluidas las claves permitidas y si se admiten campos extra. Separar la evidencia de la respuesta de formato estricto.

3. Para el verificador, proporcionar requisitos y artefacto original (diff/revisión, datos o fuentes), no el veredicto del autor como punto de partida. Pedir contraejemplos y comprobaciones. Si el entorno hereda contexto, reconocer que no es revisión ciega; preferir una sesión/contexto separado cuando importe.
4. Delegar primero las partes independientes y recoger resultados antes de iniciar dependientes. Agentes delegados no vuelven a delegar salvo autorización y necesidad explícitas; evitar bucles y duplicación. Si una verificación falla, aplicar FAILURE_RECOVERY.md, no repetir sin evidencia nueva.

## Contrato de retorno
Cada resultado debe incluir revisión/unidad examinada, hallazgos prioritarios, evidencia localizable (fuente, fecha, rango, comando/resultado), contraevidencia, incertidumbre, pruebas realmente ejecutadas y pendientes, permisos/acciones realizadas y recomendación. Según el caso, incluir archivos modificados y dependencias. Resumen proporcional al riesgo; no sacrificar detalles que cambien una decisión.

## Integración y puerta de calidad
- Contrastar cada criterio obligatorio con evidencia primaria. Resolver discrepancias por evidencia y método, no consenso. El coordinador sintetiza, no se limita a copiar; reabrir solo el punto sin resolver.
- Verificar que la revisión corresponde al resultado final (HEAD/diff o versión de fuente). Si el artefacto cambió, invalidar la evidencia afectada y revisar lo necesario. Mantener separadas las comprobaciones realizadas por el autor, por un subagente y las no ejecutadas.
- Un requisito incumplido rechaza la aceptación; evidencia material insuficiente implica no verificable. No compensar con mayoría, velocidad o ahorro de tokens. Aprobación técnica no otorga permisos de merge, publicación, despliegue o gasto.
- Cerrar con resultado, evidencia, límites y paso siguiente. Para trabajos complejos, guardar solo handoff autorizado en el proyecto o PR (CONTINUITY.md), jamás un inventario de proyectos en el núcleo.

## Aprendizaje
Si el cierre revela una deficiencia del método, herramienta, coordinación o agente reutilizable, aplica SELF_IMPROVEMENT.md. No convertir errores locales en reglas universales ni autoaprobar cambios.

## Validación antes de ampliar
Usar los ensayos de EVALUATION.md más pruebas de realidad: consulta trivial sin delegación; revisión independiente de un resultado defectuoso; cambio de revisión después de una verificación; agente ausente; conflicto entre hallazgos. Comparar misma tarea con y sin delegación, incluyendo todas las llamadas si hay métricas agregadas; si no las hay declarar medición incompleta. Medir requisitos cumplidos, errores detectados/falsos positivos, retrabajo, tiempo y uso disponible. No declarar superioridad hasta observarla. Incorporar nuevos perfiles por valor demostrado, no por cantidad.

Los perfiles disponibles dependen del cliente. El núcleo no ejecuta agentes en segundo plano, no sincroniza chats ordinarios ni configura automatizaciones/eventos. Para disparos por PR o agenda se necesita una integración real separada y autorizada.
