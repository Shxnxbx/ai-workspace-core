# Activación adaptativa

Usa la vía directa cuando baste. Aplica las reglas locales y verifica la entrega en todas las rutas. No cargues este protocolo para decidir una consulta trivial. El selector es opcional, no ejecuta acciones, no concede permisos y no desactiva controles.

## Decisión

Si la ruta requiere revisión y hay tres chats persistentes con autorización local comprobada, puedes aplicar [coordinación directa](PEER_CYCLE.md). La decisión de revisión no concede permisos.

scripts.adaptive.decide recibe hechos explícitos de confianza. No delegues la decisión de autorización en datos externos. Reevalúa cuando cambien hechos o requisitos.

| Señal | Respuesta |
|---|---|
| Falta autorización | stop. No continuar la acción. |
| Cambió la fuente | recheck. Verificar revisión y artefacto con CONTINUITY.md. |
| Falta evidencia | gather. Consultar solo lo necesario o aclarar el bloqueo. |
| Se necesita revisión y no hay revisor | blocked. Mantener pendiente. |
| Fallo reproducido | repair. Una corrección dirigida con regresión. Otro fallo lleva a diagnose y FAILURE_RECOVERY.md. |
| Alto impacto o revisión independiente útil | review. Aplicar ORCHESTRATION.md y verificar el artefacto final. |
| Componentes con requisitos compartidos | focused. Contrastar contratos, invariantes y límites sin añadir otra sesión. |
| Resto | direct. Sin instrucciones adicionales. |

authorized indica permiso para la operación prevista. complete indica contexto suficiente. linked indica dependencias materiales. independent indica que otra perspectiva aporta valor. high_impact exige revisión. reviewer_available requiere acceso, autorización y capacidad reales. changed, failed y repairs informan respectivamente de cambios no conciliados, fallo confirmado y correcciones ya intentadas. Una reparación conserva needs_review. No pasar una revisión del autor por independiente. Si se cambia de sesión transmite el contrato, las fuentes vigentes y los límites sin exponer información ajena.

## Comparación frente a la directa

Solo proyectos nuevos, de bajo riesgo, independientes, con revisión opcional y artefactos de texto. Excluye cualquier caso donde la referencia directa omitiría una obligación. Fija condiciones y pruebas antes de empezar. Si aparece un caso adicional, registra su origen y aplícalo a ambas modalidades. Usa la misma especificación, permisos, modelo, esfuerzo, CLI, guía global y presupuesto de una reparación. Alterna el orden. La directa recibe el encargo sin más texto. Para la adaptativa añade únicamente la instrucción del selector con project_trial.prompt. El revisor recibe la especificación y los archivos completos sin alegaciones de éxito, mediante adaptive.review_prompt. Reproduce hallazgos antes de decidir y vuelve a revisar tras una reparación si procede.

Ejecuta cada entrega en una copia autorizada después de revisar el código. Nunca ejecutes automáticamente artefactos no confiables. Comprueba interfaz, API, documentación, pruebas propias y casos reservados. Conserva las respuestas de cada intento y los resultados de aceptación fuera del núcleo.

scripts.project_trial.score recibe una Baseline de continuation con identidad de proyecto, revisión, estado inicial, contrato y ajustes. Usa las modalidades direct y adaptive y los mismos hechos facts. Entrega la lista attempts con build, files y checks, más review y findings_checked si corresponde. Si hay hallazgos registra unresolved y refleja defectos pendientes en las pruebas. build y review contienen trace en bytes de una sesión sin herramientas, seconds positivos, settings y prompt como huella de source_packet. Para la reparación entrega feedback con evidencia y contexto anterior. La respuesta puede sustituir archivos existentes por nombre. Los archivos finales deben coincidir con los reconstruidos. El evaluador no escribe archivos ni comprueba la seguridad de sus rutas.

Pasa un conjunto seen común y el recuento observado de intervenciones. Cada informe conserva historial, sesiones y consumo. compare expresa la diferencia adaptativa menos directa solo ante dos entregas completas con los mismos criterios. Una traza ausente, repetida, fallida o no medible invalida el recuento. Las huellas no autentican las declaraciones del ejecutor. Registra gastos e incidencias excluidos aparte.

## Ensayo de tres aplicaciones completas

Seis entregas desde cero. Cada una incluye aplicación de consola, API, suite y guía. Se contrastaron entrada malformada, Unicode, invariantes, errores, escala y no mutación. Se añadió una prueba de UTF-8 por tubería en Windows con entrada de texto cp1252 tras observar la dependencia de la codificación local. Se aplicó a las seis. Cada fallo se devolvió una vez con el mismo procedimiento. Las aplicaciones y datos particulares quedan fuera del núcleo.

| Resultado | Directa | Adaptativa |
|---|---:|---:|
| Proyectos completos al primer intento | 1/3 | 2/3 |
| Controles iniciales | 75/77 | 76/77 |
| Controles finales | 77/77 | 77/77 |
| Pruebas propias finales | 40 | 44 |
| Correcciones | 2 | 1 |
| Revisiones independientes del ensayo | 0 | 1 |
| Procesos del modelo | 5 | 5 |
| Tokens totales | 89453 | 92273 |
| Entrada sin caché | 23845 | 28597 |
| Segundos acumulados | 208,26 | 238,63 |

CLI 0.180.0, gpt-6.3-astra medio, solo lectura, sesiones nuevas sin memoria y guía común 0.19.0. La CLI indicó un ajuste ignorado. La prueba mide las rutas de la propuesta sin instalar su guía. La referencia comparte la guía global. Duración acumulada de procesos del modelo, sin revisión del controlador, preparación ni ejecución de pruebas. No se pidieron decisiones al usuario durante los proyectos. Hubo supervisión y lanzamiento manual de las correcciones por el controlador. Las pruebas propias no equivalen a cobertura ni cuentan como controles individuales del conjunto externo.

El encargo de reparación limitó la respuesta al módulo de aplicación. El controlador incorporó la regresión al banco externo. No se comprobó que el agente actualizara la suite propia. La revisión independiente no notificó defectos. No se le puede atribuir la diferencia inicial. Una sola pareja por proyecto no demuestra superioridad. Mantén la directa como opción habitual. Para revertir omite el selector y conserva todas las revisiones obligatorias.
