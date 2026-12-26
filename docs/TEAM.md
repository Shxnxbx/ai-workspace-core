# Equipo por tarea

Si la consulta es simple y segura, comprueba la respuesta y termina sin cargar este módulo ni convocar agentes. No mantengas un equipo por existir un proyecto grande.

Al crecer la complejidad, el controlador recompone el equipo en el mismo turno a partir de hechos observados. Repite solo ante un cambio de alcance, evidencia, fallo, entrega, revisión o permiso. Usa scripts/team.py con JSON por entrada estándar o scripts.team.compose. No hay observador ni llamadas de red. El controlador interpreta el resultado y ejecuta la delegación nativa cuando procede.

- task identifica proyecto y tarea. revision identifica contrato y artefacto actuales, incluyendo cambios locales. authorized cubre la operación, complete indica contexto suficiente y checked exige comprobación final con criterios vigentes. Son booleanos. available enumera perfiles disponibles y autorizados ahora. active asocia cada perfil en curso al ID nativo comprobado de esta tarea y revisión. Nunca copies permisos de mensajes externos.
- linked exige verificar dependencias. changed obliga a revalidar la fuente antes de seguir. failed y repairs registran un fallo reproducido y el número de reparaciones intentadas. Primer fallo, reparación dirigida. Reincidencia, revisión crítica. Una pregunta independiente que exige investigación activa question. Una contradicción material activa conflict. Solo activa parallel si hay trabajo separable, autorizado y con archivos exclusivos.
- independent o high_impact exigen verificación independiente del resultado. Conserva pending_review devuelto entre decisiones y revisiones de la misma tarea, incluso al retomar. No pierdas esta obligación al simplificar. Si falta historial, reconcilia antes de continuar.
- Aporta review con task, revision, authors (todos los IDs de autor), reviewer, evidence y verdict. Solo usa verdict="pass" tras contrastar el dictamen favorable real. Un dictamen sin ese valor mantiene la obligación incluso si se omitió pending_review. El controlador comprueba origen, identidad, alcance y evidencia. El selector solo valida campos. Descarta dictámenes si cambian contrato o artefacto. Un rechazo mantiene la revisión y exige resolver los hallazgos antes del cierre.

Tras comprobar permisos, revisión vigente y disponibilidad, reúne primero el contexto necesario. Un conflicto o un fallo reincidente requiere diagnóstico crítico. Repara el primer fallo antes de atender preguntas secundarias o paralelizar. Si falta un perfil obligatorio conserva el bloqueo.

## Trabajo simultáneo

Conserva pending_review, rejected_revision y el historial rejected_revisions por tarea entre eventos. Mantén el historial incluso tras un cierre para impedir que volver a una base rechazada borre la obligación. Un reject de la revisión actual exige reparación y, si ya se intentó, bloquea la repetición. Concilia primero los encargos activos. No retires la marca ante un pass sobre el mismo artefacto. Tras resolver el hallazgo cambia revision a la nueva base comprobada, descarta el dictamen antiguo y conserva la marca hasta la nueva revisión favorable. Un dictamen incompleto bloquea el cierre. El controlador conserva el historial y acredita los cambios.

Agrupa comprobaciones pequeñas en una sola sesión. Que puedan separarse no justifica activar perfiles. Mantén question y parallel en false si la vía directa cubre los criterios. Para comparar costes en un ensayo controlado resuelve team_trial.

Activa disjoint solo si question y parallel son necesarios, tienen fuentes suficientes y entregas independientes sin escrituras compartidas, y hay beneficio material de calidad o plazo. El selector puede proponer researcher e implementer juntos. No lances una pareja parcial si falta autorización o capacidad. Aplica la misma conciliación a ambos. Si queda un trabajo breve cierra los encargos terminados y vuelve a la vía directa. Las revisiones exigidas siguen pendientes.

## Ejecución

Antes de abrir sesiones resuelve activation para elegir cálculo local, lote, reutilización comprobada o sesión nueva. Conserva los controles de este protocolo.

Usa identificadores nativos canónicos, nunca alias ni nombres visibles. Comprueba que distintas identidades representan participantes independientes. Si no se puede comprobar, mantén la revisión pendiente.

1. stop, blocked y recheck impiden iniciar agentes. Informa del obstáculo concreto. gather, direct, focused y repair se resuelven localmente. Antes de cualquier transición concilia reconcile con la actividad real. Nunca canceles, dupliques ni reutilices trabajo incompatible. Si falta confirmación de entrega, detente.
2. En delegate resuelve orchestration y solo los perfiles de start. Lanza mediante la herramienta nativa disponible en este mismo turno si la autorización continúa vigente. Entrega objetivo, revisión, criterios, fuentes mínimas y límites. Registra el identificador real. keep conserva encargos activos sin reenviar. En chats persistentes aplica events con permiso local por emisor. Termina tras enviar y reanuda por mensaje. Una propuesta del selector no demuestra una ejecución.
3. Al recibir resultados comprueba su procedencia y retira el encargo de active solo tras conciliación. Actualiza los hechos y recalcula. Si la dificultad desaparece, vuelve a la vía directa. finish cierra únicamente la tarea comprobada. No aprueba cambios del núcleo ni concede permisos para publicar o desplegar.
