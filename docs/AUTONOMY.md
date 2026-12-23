# Calidad y autonomía en varias sesiones

La referencia es resolver directamente el mismo encargo. No abras sesiones adicionales por rutina. Para comparar, fija por adelantado la fuente, objetivos, entorno, presupuesto de intentos, preguntas, criterios, roles y cambios controlados. Reserva las pruebas de aceptación. Mantén fuera del núcleo código ajeno, trazas, estado de proyectos y datos privados.

## Continuidad opcional

1. Crea una vez scripts.continuation.Baseline(scope, revision, source, contract, settings) con textos de confianza. Incluye versión de las pruebas, modelo, esfuerzo, CLI, permisos y límites en el contrato o ajustes. Captura el contenido original antes de editar. Usa baseline.verify(texto_actual) antes de cada variante para detener la ejecución si cambia la fuente. Verifica HEAD y reglas locales por separado.
2. En la primera etapa usa resume(scope, contract, artifact, 0, None). Al cerrar una etapa i crea checkpoint(scope, contract, artifact, i, note) con el resultado completo y una nota que distinga evidencia, límites y trabajo pendiente. En la siguiente llama a resume con el mismo artefacto, índice i+1 y ese comprobante. Ante discrepancias recupera la fuente correcta. Conserva el original y registra cualquier cambio de integración autorizado antes de crear otro comprobante.
3. Adjunta siempre la tarea, restricciones y código necesarios al texto devuelto. Para auditoría usa independent=True, sesión limpia y evidencia original sin notas del autor. No compartas permisos ni datos entre ámbitos. El comprobante se mantiene en memoria, detecta cambios y no autentica al remitente. Si se autoriza persistencia aplica el protocolo local de continuidad.
4. Si el diagnóstico incluye una reproducción concreta, comprueba los valores observados antes de darlos por ciertos. Ejecuta las pruebas fuera del modelo en un entorno autorizado tras revisar el código. No ejecutes respuestas arbitrarias.

## Medición

El protocolo controlado usa cinco etapas consecutivas con sesiones de solo lectura sin herramientas. Diagnóstico de un síntoma sin revelar la causa, corrección, funcionalidad, auditoría independiente del artefacto integrado y entrega corregida. Los dos brazos reciben el mismo contrato, código inicial, acceso a las mismas pruebas y esquema de traspaso. La modalidad directa lleva código y nota sin instrucciones adicionales. La guiada añade comprobación de etapa y contexto de aceptación. Para medir solo una técnica conserva las demás constantes.

Usa scripts.autonomy.score(stages, baseline=base, interventions=n, rework=extras, seen=ids). stages es una lista en orden STAGES. Cada elemento contiene name, trace (bytes JSONL), seconds (duración positiva del proceso), checks (mapa de criterio a booleano). En diagnóstico añade artifact con source_packet.fingerprint del texto de partida. Calcula las comprobaciones fuera del modelo y contrasta cada ejecución con su prompt y artefacto. Los identificadores de pruebas de reparación deben conservarse al añadir pruebas de funcionalidad y entrega. lost registra regresiones entre etapas. Comparte el conjunto ids entre todas las sesiones del ensayo.

Cuenta como intervención cada decisión, pista o cambio manual necesario para desbloquear la implementación. Registra por separado configuración inicial, supervisión y reparación del banco de pruebas. Cada turno adicional para rehacer trabajo se incluye en extras con trace y seconds. No cuentes la integración prevista como intento adicional. Si una ejecución carece de medición fiable, informa el fallo y no la trates como gratuita. El evaluador requiere trazas completas. No verifica por sí solo la procedencia de metadatos ni el trabajo omitido.

autonomous exige entrega correcta sin intervención humana en la tarea. first_pass exige además todos los controles intermedios correctos y cero turnos adicionales. compare(direct, guided) verifica identidades, independencia de sesiones y claves de evaluación. Solo informa ahorro si todos los controles pasan en ambas variantes.

Para sumar trazas autorizadas usa `python -B scripts/token_usage.py --series a.jsonl b.jsonl`. Evita repetir una sesión incluso si se copió con otro nombre. El comando detecta rutas resueltas repetidas. Solo el evaluador contrasta identificadores. Si falta caché en una traza conserva los dos agregados de caché como desconocidos. UTF-8 y UTF-16 con BOM admiten LF y CRLF sin partir texto en separadores Unicode internos.

## Validación sobre dos componentes reales

Una cadena por componente y modalidad, cinco sesiones por cadena, CLI 0.180.0, gpt-6.3-astra medio y guía común 0.18.0. Las sesiones proponen módulos completos y un ejecutor local encadena resultados. La evaluación cubre funciones y su integración en copias aisladas, sin despliegue. Los síntomas provienen de fallos reales. La auditoría recibe además una regresión deliberada por componente.

| Indicador | Directa | Guiada |
|---|---:|---:|
| Diagnóstico, causa y ejemplo exacto | 4/4 | 3/4 |
| Pruebas tras reparación | 20/20 | 20/20 |
| Pruebas tras funcionalidad | 30/30 | 30/30 |
| Regresiones detectadas | 2/2 | 2/2 |
| Pruebas finales | 36/36 | 36/36 |
| Entregas sin intervención en la tarea | 2/2 | 2/2 |
| Cadenas con todos los controles al primer intento | 2/2 | 1/2 |
| Turnos de retrabajo adicionales en cadenas válidas | 0 | 0 |
| Tokens totales | 160660 | 163184 |
| Segundos acumulados de CLI | 162,59 | 189,50 |

Una descripción guiada omitió una comilla de una clave en la salida defectuosa prevista. La corrección sí pasó. Los controles de cada etapa se solapan y no se suman como casos únicos. No se demostró mejora de autonomía o calidad. Mantener el flujo directo como referencia y reservar la comprobación de continuidad para traspasos necesarios.

Una lectura de la copia en edición cambió el punto de partida de una cadena guiada. Se invalidaron y repitieron sus cinco sesiones con la fuente original verificada. Coste adicional de 78494 tokens y 72,76 segundos, fuera de la tabla. Este incidente motivó la comprobación Baseline. Los tiempos suman procesos, no tiempo de pared ni supervisión. No son pruebas de autonomía sin controlador, proyectos enteros ni sesiones de varias horas. Para revertir el procedimiento omite el adaptador y usa traspaso directo.
