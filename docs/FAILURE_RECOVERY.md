# Recuperar errores sin bucles

Cargar si existe un error persistente, una acción cuyo resultado no está confirmado o un bloqueo que requiere decisión. No cargar ante una tarea trivial sin fallos.

## Diagnosticar y elegir
1. Registrar acción, alcance, evidencia (código de salida, mensaje no sensible, referencia de objeto), fase y resultado conocido/desconocido. No guardar secretos ni logs completos; no confundir un intento con éxito.
2. Clasificar: transitorio, límite, cuota, permisos/seguridad, autenticación, entrada inválida, resultado ausente, contradicción o desconocido. Una clasificación requiere evidencia; si es incierta, inspección de estado mínima.
3. En escritura con resultado ambiguo, verificar el estado real mediante lectura antes de repetir. No repetir creación, pago, publicación, despliegue o migración por intuición. No ampliar permisos ni sustituir proveedor para evadir una restricción.
4. Si lectura transitoria, un reintento acotado puede ser útil. Ante entrada inválida, cambiar una causa específica comprobada, no repetir la misma petición. Si servidor pide espera, respetar el plazo y el presupuesto; jamás saltar límites.
5. Alternativa solo si es autorizada, equivalente al objetivo y no elude un bloqueo. Si cambia el alcance, coste, destinatario, identidad o fuente de verdad, consultar al usuario. Si no queda vía segura, informar el bloqueo y qué se pudo verificar.
6. Si un fallo se repite, capturar aprendizaje general reproducible en un test/procedimiento mediante revisión, sin copiar datos de proyecto al núcleo. Evitar cambiar reglas por un único caso no reproducible.

## Planificador
`python scripts/failure_recovery.py event.json`

Ejemplo:
```json
{"operation":"read","failure":"transient","attempts":1,"same_strategy_attempts":1,"remaining_attempts":2,"verification_available":false,"alternative_available":true,"alternative_authorized":true,"alternative_equivalent":true}
```

Por defecto el planificador deja de proponer reintentos de lectura tras tres intentos totales o dos de una estrategia, o cuando se agota el presupuesto declarado. Ante una escritura incierta, solo propone verificar el estado si aún hay presupuesto y acceso autorizado. Son topes, no obligación de reintentar. No es un motor de ejecución, no autoriza acciones ni garantiza que una alternativa sea equivalente; el agente debe verificar cada dato. Límites y restricciones del entorno prevalecen.
