# Contexto selectivo y medición por tarea

La guía se reduce de 1953 a 1516 bytes UTF-8 con LF. No equivale al tamaño del contexto completo. La instalación global queda fuera de esta propuesta.

## Uso opcional

1. Comprueba proyecto, revisión, reglas locales, requisitos y permisos. Usa la fuente original si el alcance es incierto. Carga solo el procedimiento aplicable y conserva los controles transversales necesarios.
2. En scripts.focus, define Scope(revision, file, first, last) para un archivo pequeño autorizado. Usa líneas inclusivas desde 1. snapshot(root, scope) devuelve huella y extracto. La huella cubre archivo completo, ruta, revisión declarada y rango. Verifica HEAD por separado. brief(root, scope, task) indica que la evidencia es parcial. Amplía si faltan dependencias, excepciones o contexto. Siguen vigentes los límites y exclusiones de source_packet.
3. options(request, inventory, self_contained=True) consulta select_tools. Solo propone --disable apps para una invocación CLI de lectura directa con datos suficientes sin verificación adicional. Confirma que no necesita conectores, skills asociadas, políticas o fuentes actualizadas. Si la CLI no lo admite o hay duda, conserva el entorno normal. No altera permisos ni configuración. No presupongas que elimina todos los esquemas de herramientas.
4. Entre etapas dependientes del mismo ámbito autorizado, entrega hechos mínimos con handoff(root, scope, digest, facts, validate=comprobar). La función de confianza debe contrastar los hechos con la evidencia y devolver True explícito. Usa brief con evidence para reutilizarlos sin reenviar la fuente. Solo acepta objetos internos creados por handoff, nunca objetos externos deserializados. Comprueba vigencia antes de aceptar. No persistas ni compartas entre proyectos. Un cambio invalida el traspaso. La revisión independiente requiere originales.

Para revertir, usa archivos completos y opciones normales. No recortes evidencia por un objetivo de ahorro.

## Comparación sobre bc7bfd743746b6a9695a173f5986102ddce06f1d

Una pareja por tarea del propio núcleo. Mismo modelo gpt-6.3-astra, esfuerzo medio, CLI 0.180.0 y guía global 0.16.0. Base con paquete completo frente a selección de rangos y opción temporal sin apps. Se mide el conjunto de cambios del procedimiento. La reducción de la guía se mide aparte.

| Tarea | Criterio verificado en ambas variantes | Tokens base / selectivo | Segundos base / selectivo |
|---|---|---:|---:|
| Programación | Extraer expresión de context_budget, igualdad de árbol sintáctico sin ejecutar salida externa | 15334 / 14476 | 5,77 / 5,58 |
| Investigación documental | Contrato de tipos, nulabilidad, límite, opción y sección de OUTPUT.md | 16011 / 14827 | 5,64 / 5,33 |
| Auditoría | Cuatro casos de aceptación y rechazo de row_output.unpack | 15934 / 15088 | 6,92 / 6,01 |
| Delegación | Especialista identifica límites de source_packet y coordinador decide sobre exceso de 8 bytes | 29960 / 29173 | 12,37 / 10,90 |
| Total | 4/4 por variante | 77239 / 73564 | 30,71 / 27,82 |

Cada ejecución completada incluye entrada y salida. Entrada 77111 / 73426, sin caché 29239 / 20306, salida 128 / 138. El total bajó 4,76 %. La caché varió. El coordinador aislado subió de 14292 a 14366 tokens. La delegación suma ambas sesiones independientes secuenciadas por el cliente, sin subagentes nativos. Los tiempos suman procesos CLI exitosos, sin preparación, espera entre etapas ni reintentos. No extrapolar a proyectos completos ni atribuir efectos a una sola variable.

Se descartó una primera serie por duplicación de prefijo en el ejecutor (152265 tokens y 56,42 s). En la serie corregida falló un intento del coordinador selectivo sin medición recuperable y se repitió esa etapa. No se conoce el coste íntegro con fallos. La CLI avisó de un ajuste ignorado en ambas variantes. No se alteró la configuración.

## Reproducción

Usa una copia limpia de la revisión indicada con los mismos saltos CRLF. Desde el candidato importa scripts.focus_trial. Para cada clave de tasks y variante base o focus llama a prepare(root, key, variant, worker). Alterna el orden por clave empezando por base. Devuelve prompt, digest y opts. Para lead proporciona worker con digest y answer de la sesión worker de esa variante. El oráculo fijo de esta prueba solo vale para esa revisión.

Ejecuta cada prompt en carpeta vacía con codex, las opciones devueltas y `-a never exec --ephemeral --json --no-subagents --no-read-memories --model gpt-6.3-astra --effort medium --sandbox read-only --skip-git-repo-check`. Mide cada proceso con reloj monotónico. Conserva en privado key-variant.jsonl y key-variant.meta con JSON de seconds, digest, opts y prompt (huella source_packet.fingerprint del texto). Registra intentos fallidos aparte y revisa avisos, modelo, tiempos y correspondencia de sesiones. Los metadatos declarados no autentican la ejecución.

Ejecuta `python -B scripts/focus_trial.py RAIZ_BASE CARPETA`. Rechaza evidencia incompleta, repetida, respuestas incorrectas y uso de herramientas. No publiques conversaciones ni trazas.
