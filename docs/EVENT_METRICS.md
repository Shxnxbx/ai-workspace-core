# Medición

scripts/event_cycle.mjs exporta eventReport(route, steps, usage). Usa la ruta y los pasos estructurados de auditNative ya completos. usage es una lista opcional de contadores nativos por turno con threadId, turnId, input_tokens, cached_input_tokens y output_tokens. Solo deltas exclusivos de ese turno, sin acumulados de sesión. Cuenta una vez cada turno del recorrido incluido el cierre. La caché ya está incluida en la entrada. Si falta algún contador omite esa fila. El total incompleto es null. No incluye preparación previa, ramas fuera del recorrido ni tareas ajenas. Si existen, no declares consumo global de la operación sin conciliarlas.

Compara tareas equivalentes con igual calidad, retornos, modelo y contexto. Separa cuota, tokens, lecturas y tiempo. centralGapSeconds mide la separación entre turnos en segundos, no prueba inactividad de otros procesos. Revisa las llamadas originales si hay sospecha de sondeo indirecto.

activeAfterSend señala turnos con llamadas de herramientas reconocidas después del envío. Inspecciona los eventos originales si el cliente usa otros formatos. Un intervalo central negativo invalida la evidencia de reposo.

## Fuentes periódicas

Un único observador determinista por fuente puede clasificar cambios sin invocar modelos. signalGate(topic, owner) crea un filtro local en memoria. Recibe topic, sequence consecutivo, state y fresh validados por el adaptador de confianza. Incluye en state toda transición relevante. Solo propone evaluar el primer estado y cambios para el responsable asignado. Un duplicado idéntico o estado estable devuelve null. Ante hueco, retroceso, conflicto o dato caducado emite block una vez y queda detenido. Reconcilia con la fuente antes de reiniciar. El adaptador debe detectar desconexiones y caducidad incluso sin datos. El filtro no detecta silencio, no persiste, no programa lecturas y no envía mensajes. Cualquier integración requiere alcance y autorización propios.
