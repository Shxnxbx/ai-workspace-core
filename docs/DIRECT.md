# Evaluación con referencia directa

Empieza con la forma directa más razonable para el trabajo. Si las preguntas son compatibles y se conocen juntas, incluye también una referencia directa agrupada. No atribuyas a la herramienta las ventajas de abrir menos sesiones. Si un cálculo determinista ya resuelve la tarea, úsalo directamente fuera del ensayo.

Para measure y replay conserva decimales de referencia con Decimal desde el texto original. La comparación exacta distingue enteros, decimales y booleanos. Los float binarios no son referencias decimales válidas.

## Condiciones

- Solo lectura y respuestas JSON verificables contra un oráculo independiente. Fija antes de empezar proyectos autorizados, revisiones, versiones, preguntas, criterios, fuentes, opciones, orden y número de rondas. Conserva los detalles particulares fuera del núcleo.
- Un ámbito por proyecto. No incluyas secretos, otros proyectos, encargos dependientes, revisión independiente ni casos que necesiten aplicaciones o fuentes externas. El operador verifica que todos los datos pueden compartirse con el mismo destinatario. Consulta UNCACHED.md para exclusiones.
- En cada proyecto usa de dos a cinco tareas distintas con una sola fuente común. Cada pregunta consta de una línea de encargo seguida de un salto LF y el texto íntegro aprobado para la prueba. Cada respuesta esperada es una lista JSON no vacía. No trunques para caber en el límite. Si el caso no encaja, evalúalo por separado.
- Las sesiones directas reciben la pregunta sin cambios. Las selectivas usan exactamente el mismo prompt y solo añaden la opción temporal de focus.options para omitir aplicaciones. Conserva controles obligatorios y guía común. Si se aplica una guía global en ambas vías, declara su presencia. Este contraste no mide una instalación vacía.

## Reproducción local

El módulo scripts.direct_trial no ejecuta modelos ni escribe archivos. Usa una carpeta privada nueva para cada serie. Construye cases con pares de pregunta y respuesta esperada. Para cada ronda desde 1, alterna el orden de las modalidades direct y selective. Repite al menos dos veces.

1. Ejecuta cada pregunta con índice de base cero y también bundle(questions, shared_read_only=True) con índice igual al número de preguntas. Usa prepare(prompt, mode) para obtener huella y opciones. La agrupación exige fuentes idénticas. Comprueba las instrucciones originales antes de enviar.
2. Mantén modelo, esfuerzo, CLI, sandbox de lectura y permisos constantes. Usa sesiones efímeras independientes sin memoria, herramientas ejecutadas ni delegación. Registra cada intento en archivos hermanos con patrón PROYECTO-RONDA-INDICE-MODO-INTENTO.jsonl y .meta. Identificador de proyecto local en minúsculas sin guiones. Los archivos contienen respectivamente stdout de exec --json y un objeto JSON con model, effort, cli, sandbox, fp (huella), opts (lista), seconds (reloj monotónico del proceso) y ok (éxito del proceso). Conserva aparte los avisos. Revisa procedencia, versión, tiempos y correspondencia con los prompts. Las huellas no autentican la sesión.
3. No repitas respuestas erróneas para mejorar resultados. Si falla el proceso permite como máximo un segundo intento y contabiliza ambos. Si el intento carece de uso verificable, declara incompleta la serie. No omitas los fallos.
4. Usa un mismo conjunto seen para todos los proyectos de la serie. Agrega únicamente los informes devueltos una vez por proyecto, sin combinar configuración o criterios distintos.

```python
from scripts.direct_trial import replay, compare

seen = set()
reports = [replay(folder, key, cases, settings, rounds=2,
                  shared_read_only=True, seen=seen)
           for key, cases in workloads.items()]
summary = compare(reports)
```

settings contiene solo model, effort, cli y sandbox (read-only). Los resultados agrupados se aceptan como unidad completa. Si alguna respuesta difiere en tipo, valor u orden, esa comparación carece de ahorro y promedios por tarea. Separa entrada sin caché, salida, tiempo y total. El total incluye entrada completa y salida, sin sumar de nuevo la caché. Los tiempos se acumulan aunque existan procesos simultáneos. No estiman coste monetario.

## Validación de la propuesta

Dos proyectos abiertos, cuatro tareas de regresión por proyecto, ocho resultados por tarea, dos rondas y cuatro modalidades. Los resultados esperados se calcularon con las bibliotecas reales. Las 40 sesiones completaron 128 comprobaciones por modalidad, sin reintentos. CLI 0.180.0, gpt-6.3-astra, esfuerzo medio, guía 0.17.0 común. La CLI indicó un ajuste ignorado. No se modificó configuración.

| Modalidad | Sesiones | Tokens totales | Entrada sin caché | Salida | Segundos acumulados |
|---|---:|---:|---:|---:|---:|
| Directa individual | 16 | 239186 | 65269 | 605 | 102,29 |
| Selectiva individual | 16 | 231973 | 103750 | 607 | 95,13 |
| Directa agrupada | 4 | 61952 | 15482 | 646 | 32,90 |
| Selectiva agrupada | 4 | 59780 | 16654 | 630 | 34,42 |

La selección redujo tokens totales un 3,02 % en individual y un 3,51 % en grupo. Aumentó la entrada sin caché en ambos y el tiempo agrupado. La agrupación directa redujo el total un 74,10 % frente a la directa individual. Mantén la opción directa agrupada como referencia y evita desactivar aplicaciones por defecto. La caché varió y el bloque agrupado se midió después del individual. Son series de pruebas sobre funciones, no sesiones persistentes ni mantenimiento integral. Para revertir, omite el comparador y las opciones selectivas.
