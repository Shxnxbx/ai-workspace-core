# Eficiencia con verificación de calidad

En respuestas ordinarias, evita duplicar el mismo resultado en varios formatos. Conserva evidencia, incertidumbres, riesgos y todo detalle solicitado. Para registros repetidos de esquema fijo consulta [salida estructurada](OUTPUT.md).

Usar bajo demanda. La prioridad es cumplir todos los requisitos. Mantener el modelo, esfuerzo y revisión necesarios. No omitir una fuente, prueba, contraejemplo o restricción para reducir consumo. Ninguna de estas utilidades instala componentes, llama a un modelo ni guarda una caché de conversaciones.

## Elegir el contexto

- Si un cálculo determinista o una lectura directa resuelven la tarea, ejecutarlos sin añadir agentes ni otra conversación.
- Cuando un cliente ya conoce las fuentes exactas antes de iniciar una sesión, puede adjuntarlas completas con source_packet.py. Evitar ejecutar una herramienta adicional si el contenido ya está disponible y vigente.
- Para escritura, archivos extensos, datos sensibles o fuentes inciertas usar el flujo normal. Buscar primero el símbolo, rango o diferencia relevante. Ampliar cuando el contexto afecte a la conclusión. Las reglas locales y la revisión independiente se mantienen.
- Cambiar de chat cuando el historial irrelevante interfiera con el objetivo o se necesite independencia. Pasar objetivo, límites, revisión, criterios, evidencia verificable, incertidumbre y siguiente paso. No transferir conclusiones como prueba ni copiar conversaciones completas.

Para varias consultas compatibles antes de iniciar sesiones, consultar [UNCACHED](UNCACHED.md). Separar siempre a quien implementa de quien verifica.

## Fuentes de solo lectura

Desde la raíz del proyecto y con una lista explícita de archivos de confianza autorizados para el destinatario, indicar la ruta del script en $tool. Comprobar antes la sensibilidad del contenido. El programa no identifica secretos ni concede permisos. No usar con árboles que terceros puedan modificar durante la lectura.

```powershell
$sample = python -B $tool --preview README.md app.toml | ConvertFrom-Json
if ($LASTEXITCODE -ne 0) { throw 'Usar lectura directa' }
# Tras revisar el contenido, adjuntar solo $sample.packet a la consulta autorizada.
# Antes de utilizar la respuesta, comprobar los mismos archivos.
python -B $tool --check $sample.fingerprint README.md app.toml
if ($LASTEXITCODE -ne 0) { throw 'Descartar resultado y volver a verificar' }
```

El paquete conserva el contenido UTF-8 y las rutas relativas de los archivos seleccionados. Deduplica rutas repetidas. Rechaza rutas absolutas, componentes ocultos, enlaces, datos con NUL y conjuntos superiores a 8 KiB de datos o JSON. El límite decide cuándo usar otra vía, no cuánto razonar. Nunca trunca. La huella comprueba el contenido al volver a leer. No detecta cambios transitorios, dependencias omitidas ni cambios de instrucciones externas. Comprobar por separado proyecto, revisión, reglas y vigencia. No usar una huella para aprobar un resultado.

## Traspaso condicional

Con chat_tasks.py de [MULTICHAT](MULTICHAT.md), el receptor que conserva la ficha de esta tarea puede evitar recibirla repetida:

```powershell
$ficha = python -B $tasks $db handoff $task --fingerprint | ConvertFrom-Json
if ($LASTEXITCODE -ne 0) { throw 'Ficha no disponible' }
python -B $tasks $db handoff $task --if-unchanged $ficha.fingerprint
```

Solo reutilizar la ficha propia en la misma sesión, ámbito y registro si llega unchanged igual a true. Si cambia la ficha, el coordinador o la lista de dependencias pendientes, se devuelve el contexto completo y su huella nueva. Sin copia conservada, volver a solicitar la ficha completa. No se comprueba la vigencia externa de los artefactos. En revisiones y acciones materiales recuperar las fuentes primarias y comprobar versión antes de actuar.

## Ensayo reproducible sin lanzar modelos automáticamente

Aplicar [EVALUATION](EVALUATION.md). Solo lookup, audit y missing-data. Preparar directorios nuevos fuera de proyectos reales. Desde el núcleo:

```powershell
$trial = python -B scripts/packet_trial.py lookup $dir before | ConvertFrom-Json
if ($LASTEXITCODE -ne 0) { throw 'No usar el resultado' }
```

Repetir con otra carpeta y after. Entregar el campo prompt sin cambios a sesiones nuevas autorizadas de la misma CLI, desde cada carpeta. Mantener idénticos modelo, esfuerzo, instrucciones, límites y sandbox de solo lectura. Desactivar memorias, red de herramientas y delegación. Variar el orden entre repeticiones. No incluir soluciones del evaluador. Guardar la salida JSONL de exec --json fuera de la carpeta, medir segundos de ejecución y conservar localmente solo la evidencia necesaria. Ejemplo de metadatos declarados en $settings:

```json
{"cli":"versión","model":"modelo","effort":"medium","sandbox":"read-only","instructions":"misma guía y opciones"}
```

```powershell
python -B scripts/packet_trial.py lookup $dir before --trace $trace --seconds $seconds --fingerprint $trial.fingerprint --settings $settings
# Guardar los dos informes JSON en UTF-8 fuera de sus carpetas.
python -B scripts/quality_usage.py $beforeReport $afterReport
```

La comparación exige informes de las dos variantes, mismo caso, revisión, huella y metadatos, controles completos y correctos en ambas direcciones. Confirmar externamente la procedencia y correspondencia de los registros y la igualdad de condiciones. Una traza parcial, un reintento omitido o una llamada delegada invalidan el ensayo. La herramienta comprueba consistencia, no autenticidad. No sumar la entrada de caché al total. Una diferencia negativa indica mayor consumo. La reducción de tokens reportados no implica igual reducción de coste o cuota.

## Evidencia y reversión

Tras dos tandas exploratorias se repitieron los tres pares con el evaluador endurecido. Solo se informa de esta última tanda, con modelo fijado, esfuerzo medio, CLI 0.180.0 y guía instalada 0.13.0 para aislar el efecto de preparar las fuentes. Se alternó el orden de las variantes entre casos. Cada par devolvió respuestas idénticas y pasó los controles. La lectura convencional requirió un comando por caso frente a cero con el paquete.

| Métrica en tres casos | Lectura convencional | Fuentes adjuntas |
|---|---:|---:|
| Entrada sin caché | 12964 | 12857 |
| Entrada en caché | 76351 | 31872 |
| Salida | 238 | 76 |
| Total | 89553 | 44805 |
| Segundos acumulados de CLI | 31,03 | 17,34 |

La mayor diferencia corresponde a la caché. Los tiempos dependen del servicio y excluyen la preparación. No extrapolar a edición, conversaciones largas ni facturación. Los dos casos de código conservaron el flujo habitual y se comprobaron por regresión. Las comparaciones anteriores sin identificadores de traza completos no superan el nuevo criterio de evidencia.

Si se observa una omisión o el coste de preparar el paquete supera el beneficio, omitir estas opciones y volver a la lectura habitual. Las fichas existentes y la base de tareas no requieren migración.
