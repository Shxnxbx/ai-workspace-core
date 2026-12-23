# Consultas compatibles de solo lectura

Objetivo: evitar pagar repetidamente en contexto de entrada por abrir varias sesiones para preguntas que el mismo destinatario puede ver juntas. La utilidad prepara una consulta y comprueba su integridad. No envía mensajes, no modifica permisos y no instala servicios.

## Cuándo agrupar

Si un dato se obtiene directamente, resolverlo sin modelo. Si ya hay una sesión con información vigente, mantenerla cuando sea adecuado. Considerar un lote antes de iniciar sesiones nuevas solo para dos a cinco consultas autónomas, con el mismo proyecto, destinatario, permisos, sensibilidad, modelo y nivel de esfuerzo. Es imprescindible que todas las fuentes puedan compartirse con el mismo destinatario en una sola conversación. El operador debe comprobarlo. Una marca en JSON no concede permisos.

Mantener fuera del lote escrituras, conversaciones de distintos proyectos, fuentes sensibles o no confiables, verificaciones independientes, decisiones críticas, trabajos dependientes entre sí y tareas que necesiten herramientas. El aislamiento entre preguntas es una instrucción al modelo, no una barrera técnica. Si una sola consulta exige más contexto o independencia, separarla. No recortar instrucciones, criterios ni evidencia para hacerla caber.

## Uso manual opcional

Desde la raíz de un proyecto autorizado, crear fuera del núcleo un manifiesto UTF-8 de confianza. Cada pregunta debe definir su respuesta como un objeto JSON. Ejemplo sintético:

```json
{
  "mode": "shared-read-only",
  "jobs": [
    {"id":"version","question":"Devuelve el campo version en un objeto JSON.","files":["app.toml"],"shareable":true},
    {"id":"build","question":"Devuelve el campo build en un objeto JSON.","files":["app.toml"],"shareable":true}
  ]
}
```

Definir $script, $manifest y $response como rutas absolutas locales al programa scripts/read_batch.py, al manifiesto y a la respuesta original. En PowerShell 7:

```powershell
$packet = python -X utf8 -B $script $manifest | ConvertFrom-Json
if ($LASTEXITCODE -ne 0) { throw 'Usar consultas separadas' }
# Revisar y entregar únicamente $packet.prompt al destinatario autorizado.
Get-Content -Raw -Encoding utf8 -LiteralPath $response | python -X utf8 -B $script $manifest --check $packet.fingerprint
if ($LASTEXITCODE -ne 0) { throw 'Descartar resultado y verificar fuentes' }
```

Se incluyen las fuentes completas una sola vez por ruta canónica, conservando la correspondencia con cada pregunta. Rigen las restricciones de [source_packet](EFFICIENCY.md). El límite de 8 KiB para la consulta completa solo selecciona la vía. La comprobación reconstruye la consulta con los archivos actuales y rechaza cambios, claves repetidas, respuestas ausentes, adicionales o que no sean objetos. La huella no autentica el origen, no detecta cambios transitorios y no cubre reglas o datos externos. Comprobarlos aparte.

El control estructural no certifica el contenido de cada respuesta. Verificar los criterios originales y la procedencia de los datos por separado. Descartar respuestas inválidas o contaminadas y volver a procesar lo necesario con el flujo habitual. Incluir todos los intentos en el balance de recursos. Si no se puede aislar el impacto, descartar el lote completo.

## Comparación reproducible

Desde el núcleo, con $dir nuevo y privado fuera del repositorio:

```powershell
$prompts = python -X utf8 -B scripts/batch_trial.py prepare $dir | ConvertFrom-Json
if ($LASTEXITCODE -ne 0) { throw 'Preparación fallida' }
```

La utilidad solo prepara y evalúa. Con autorización, ejecutar cuatro sesiones nuevas, una por clave del resultado, desde la subcarpeta homónima. Enviar el texto correspondiente sin alterar. Las tres consultas de referencia usan los paquetes de la 0.14.0. La cuarta recibe el lote sintético. Las carpetas solo contienen datos ficticios. El ejercicio de auditoría no verifica una modificación de otro participante del mismo lote.

Usar la misma CLI, modelo, esfuerzo y reglas. Aislar memorias y subagentes, sin red de herramientas y con sandbox de solo lectura. Guardar la salida JSONL completa de cada exec --json en la raíz privada del ensayo como lookup.jsonl, audit.jsonl, missing-data.jsonl y batch.jsonl. Guardar settings.json en esa raíz con cuatro claves homónimas sin extensión, cada una con los campos de configuración descritos en [EFFICIENCY](EFFICIENCY.md). No publicar trazas. Repetir en orden inverso en otra carpeta.

```powershell
python -B scripts/batch_trial.py compare $dir
```

El comparador exige cuatro sesiones distintas, trazas de un turno sin herramientas, archivos del caso intactos, igualdad de ajustes declarados y respuestas correctas frente a todos los contratos. El operador contrasta además identidad, entradas, advertencias, reintentos y cobertura. Los informes locales no son una certificación de autenticidad. La entrada sin caché es la entrada total menos la entrada en caché. Los valores negativos de ahorro indican regresión. Una base sin entrada nueva carece de porcentaje comparable.

## Evidencia sintética

Dos rondas de la CLI 0.180.0 con esfuerzo medio, mismo modelo y guía activa 0.14.0. Se comparó el mismo trabajo en tres sesiones independientes y en una sesión agrupada. Las seis respuestas agrupadas coincidieron con sus referencias individuales como objetos JSON. No se usaron herramientas en los turnos medidos.

| Ronda | Entrada sin caché separada | Agrupada | Reducción |
|---|---:|---:|---:|
| Primero separadas | 12 863 | 4 546 | 64,66 % |
| Primero agrupada | 16 447 | 4 546 | 72,36 % |
| Total | 29 310 | 9 092 | 68,98 % |

La salida subió de 152 a 207 tokens. Entrada más salida bajó de 89 622 a 30 547. El beneficio observado depende de evitar inicios de sesión redundantes y de la caché disponible. No se infiere ahorro en cuota, tareas aisladas, edición o revisiones independientes. Ante una regresión, dejar de usar esta vía opcional. No requiere migraciones.
