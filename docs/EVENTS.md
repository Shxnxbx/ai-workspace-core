# Reposo por eventos

Aplica a todos los emisores del [ciclo directo](PEER_CYCLE.md), incluso durante correcciones. No inicia servicios ni cambia permisos.

1. Acuerda una ruta por tarea y un único responsable por paso. Conserva localmente la identidad comprobada, el contrato mínimo y las parejas de mensajes ya conciliadas. No repitas list_threads por rutina. Invalida al cambiar proyecto, fuente, identidad o autorización.
2. Al recibir un mensaje nativo comprueba tarea, remitente, destino, revisión y enlace con la entrega anterior. Reutiliza evidencia inmutable del mismo ciclo. Lee solo extremos nuevos o ausentes. Agrupa por chat y reutiliza una misma vista reciente para varias comprobaciones del turno. Para prepareNative conserva las vistas completas exigidas del emisor y destino y comprueba siempre vigencia y revocaciones. Si falta contexto amplía la lectura antes de decidir.
3. Envía una vez el contrato compacto literal y el artefacto exigido, defecto concreto o dictamen. Omite conversaciones, razonamiento interno e informes de progreso. Conserva la fuente necesaria para la revisión independiente. El central solo recibe verify o block.
4. Registra el acuse disponible y termina inmediatamente el turno tras enviar. No uses wait_threads, consultas de estado, temporizadores, recordatorios ni mensajes de cortesía. Si falta acuse detente sin reenvío. El silencio deja la tarea pendiente. Solo el cliente puede activar un turno al recibir un mensaje. Si no lo soporta, declara el límite. Un retorno en el mismo turno no demuestra reactivación.
5. Al cierre comprueba ambos extremos de cada salto con la evidencia disponible. Si se autorizó auditoría adicional, agrupa las lecturas pendientes por chat. Distingue entrega, corrección y aceptación. Si el turno final sigue abierto, la medición completa queda pendiente hasta una observación posterior autorizada, sin sondeo.

## Medición

scripts/event_cycle.mjs exporta eventReport(route, steps, usage). Usa la ruta y los pasos estructurados de auditNative ya completos. usage es una lista opcional de contadores nativos por turno con threadId, turnId, input_tokens, cached_input_tokens y output_tokens. Solo deltas exclusivos de ese turno, sin acumulados de sesión. Cuenta una vez cada turno del recorrido incluido el cierre. La caché ya está incluida en la entrada. Si falta algún contador omite esa fila. El total incompleto es null. No incluye preparación previa, ramas fuera del recorrido ni tareas ajenas. Si existen, no declares consumo global de la operación sin conciliarlas.

Compara tareas equivalentes con igual calidad, retornos, modelo y contexto. Separa cuota, tokens, lecturas y tiempo. centralGapSeconds mide la separación entre turnos en segundos, no prueba inactividad de otros procesos. Revisa las llamadas originales si hay sospecha de sondeo indirecto.

activeAfterSend señala turnos con llamadas de herramientas reconocidas después del envío. Inspecciona los eventos originales si el cliente usa otros formatos. Un intervalo central negativo invalida la evidencia de reposo.

## Fuentes periódicas

Un único observador determinista por fuente puede clasificar cambios sin invocar modelos. signalGate(topic, owner) crea un filtro local en memoria. Recibe topic, sequence consecutivo, state y fresh validados por el adaptador de confianza. Incluye en state toda transición relevante. Solo propone evaluar el primer estado y cambios para el responsable asignado. Un duplicado idéntico o estado estable devuelve null. Ante hueco, retroceso, conflicto o dato caducado emite block una vez y queda detenido. Reconcilia con la fuente antes de reiniciar. El adaptador debe detectar desconexiones y caducidad incluso sin datos. El filtro no detecta silencio, no persiste, no programa lecturas y no envía mensajes. Cualquier integración requiere alcance y autorización propios.
