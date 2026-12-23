# Salida estructurada opcional

Usa filas internas solo si se repiten claves largas, se conocen todos los identificadores y existe un consumidor local que reconstruya y verifique el resultado. Conserva la salida habitual para texto libre, registros heterogéneos, respuestas breves, datos ambiguos o cuando se pida el formato bruto del modelo. No limites razonamiento, evidencia ni verificaciones. Para revertir, omite el adaptador y solicita objetos completos.

## Procedimiento

Desde la raíz de fuentes autorizadas, prepara un manifiesto de confianza como este.

```json
{"task":"Obtén el saldo por id. Usa null si falta.","files":["saldo.csv"],"ids":["A","B"],"columns":[["saldo","integer?"]]}
```

1. Ejecuta `python ruta/scripts/row_output.py manifest.json`. Revisa el prompt y guarda su huella. Solo incluye archivos completos de lectura autorizada que se puedan compartir juntos. Rigen los límites de source_packet y 8192 bytes para el prompt completo.
2. Envía únicamente el prompt revisado a una sesión de solo lectura sin herramientas. Las columnas siguen al id textual. Admite text, integer y boolean con sufijo ? para permitir null. Ejemplo de respuesta interna `[["A",0],["B",null]]`.
3. Pasa el JSON UTF-8 por entrada estándar a `python ruta/scripts/row_output.py manifest.json --check HUELLA`. Obtendrás `[{"id":"A","saldo":0},{"id":"B","saldo":null}]` como objetos equivalentes. Entrega los objetos reconstruidos sin volver a generarlos con el modelo.
4. Si cambia el prompt, falla la validación o falta evidencia, descarta el resultado y revisa la fuente. La huella comprueba el prompt reconstruido, no autentica la sesión. La estructura no detecta saldos erróneos ni valores intercambiados del mismo tipo. Contrasta los datos con una referencia independiente antes de aceptar. Cuenta cualquier reintento al evaluar el coste.

## Ensayo sintético

Dos rondas de inventario y consulta puntual, invirtiendo el orden de modalidades en la segunda. CLI 0.180.0, gpt-6.3-astra, esfuerzo medio, sesiones efímeras de solo lectura sin memorias, herramientas ejecutadas ni delegación. Las tres modalidades conservaron la guía global 0.15.0. El método directo adjunta el CSV sin auxiliares en el prompt. El paquete reproduce source_packet de 0.14.0 sin cambios desde 55cfcff. Filas usa el paquete normal para la consulta puntual. Se comparan procedimientos, sin aislar el efecto de instalar cada versión o retirar la guía global.

| Procedimiento | Exactas | Salida inventario | Salida control | Entrada | Entrada sin caché | Total |
|---|---:|---:|---:|---:|---:|---:|
| Directo | 4/4 | 476 | 20 | 59476 | 13652 | 59972 |
| Paquete | 4/4 | 476 | 20 | 59632 | 22384 | 60128 |
| Filas | 4/4 | 182 | 20 | 59808 | 27936 | 60010 |

Filas ahorró 61,8 % de salida en inventario y 59,3 % en la mezcla. El esquema costó 176 tokens de entrada adicionales frente al paquete. El total bajó 118 frente al paquete y subió 38 frente al directo. La caché varió incluso hasta cero en una sesión. No se demuestra ahorro sin caché ni mejora general. Sin contexto global, el tamaño aislado de los prompts de inventario es 455, 629 y 909 bytes respectivamente. El JSON compacto esperado en UTF-8 ocupa 785 bytes en objetos y 225 en filas antes de reconstruir. Los bytes no miden tokens.

Para reproducir, importa scripts.output_trial. Dentro de una carpeta privada crea un directorio vacío por combinación `{n}-{case}-{mode}` con n en 1 y 2, CASES y MODES del módulo. Escribe DATA en stock.csv como bytes UTF-8 sin conversión de saltos. Genera prompt(root, case, mode) y guarda source_packet.fingerprint del texto en el archivo hermano del directorio con extensión .fp. Ejecuta cada prompt una vez con las mismas opciones y guarda stdout de exec --json en el hermano .jsonl. Comprueba por separado la configuración, los avisos y la correspondencia de las trazas con los prompts. No publiques trazas.

Ejecuta `python scripts/output_trial.py CARPETA`. Exige doce sesiones distintas, fuentes y huellas concordantes, igualdad exacta frente al cálculo local y uso válido. Si falla una ejecución, investiga y registra el fallo antes de repetir. No selecciones solo éxitos.
