# Migración de contratos de activación 0.27.0

Para integraciones de 0.26 y de la propuesta inicial 0.27. Conserva los permisos anteriores. Ante discrepancias detén la acción y contrasta la evidencia.

## Solicitud y herramientas

El controlador pasa la solicitud original completa en request, junto con inventory y client_compatible. Sin solicitud solo se conserva el uso anterior de team y los cálculos locales sobre datos autorizados. No omitas una solicitud existente. Una escritura necesita authorized explícito. Si la selección de herramientas devuelve un bloqueo, falta de acceso o coste pendiente, el plan no puede iniciar, optimizar ni terminar. Identificadores y proveedores deben ser canónicos, no vacíos y sin espacios exteriores. Los proveedores que solo difieren en mayúsculas no son independientes. La ausencia de inventario se trata como inventario vacío para esa comprobación.

Ejemplo de entrada para python -B scripts/activation.py con dos consultas independientes ya autorizadas:

    {"facts":{"task":"p/t","revision":"r1","authorized":true,"complete":true,"checked":false,"available":["researcher"],"active":{},"question":true},"request":{"source":"provided","operation":"read"},"inventory":[],"client_compatible":true,"self_contained":true,"shared_read_only":true,"questions":["Cuenta elementos\n[1,2]","Suma elementos\n[1,2]"]}

Si select_tools exige verificación externa, consigue primero la fuente independiente autorizada. Mantén request e inventory al recalcular. Solo para planned_with_verification acepta verification contrastada con el plan, por ejemplo:

    {"task":"p/t","revision":"r1","source":"provided","operation":"read","primary":"direct","tool":"external","evidence":"referencia-verificada","verdict":"pass"}

tool identifica la alternativa de verificación, no el proveedor principal. El controlador debe autenticar el origen, su independencia y la vigencia. No sustituye a review.

## Reanudación y revisión

Una indicación cheaper aislada ya no basta. Ejemplo de idle con valores ilustrativos:

    {"id":"R1","role":"researcher","task":"p/t","revision":"r1","authorized":true,"idle":true,"compatible":true,"cheaper":true,"comparison":{"session":"R1","task":"p/t","revision":"r1","evidence":"par-de-trazas","fresh_tokens":100,"resume_tokens":90}}

Comprueba ambas trazas antes de proponer reuse. Sin costes comparables conserva el alta ordinaria si procede. La comparación numérica no autentica los registros.

Un review sin verdict ya no acredita aprobación. Ejemplo de dictamen completo tras verificar a los participantes:

    {"task":"p/t","revision":"r1","authors":["A"],"reviewer":"B","evidence":"dictamen-verificado","verdict":"pass"}

Guarda pending_review, rejected_revision y la lista completa rejected_revisions del resultado por tarea. Conserva la lista tras el cierre y al volver a revisiones anteriores. Si verdict es reject, concilia, corrige y verifica sobre una nueva revisión. No vuelvas a solicitar el dictamen del mismo artefacto. Los clientes que validan una lista cerrada de campos de salida deben aceptar rejected_revision, rejected_revisions y, cuando corresponda, tool_status y verification_required.

## Referencias numéricas y contexto

Para direct_trial.measure, replay y team_trial.compare usa quality_usage.exact_json sobre el texto de referencia o Decimal desde la cadena original. Evita float. team_trial.canonical sigue disponible para consumidores JSON históricos, no para puntuar decimales. Las claves duplicadas y valores no finitos se rechazan.

activation depende de team. Para no duplicar instrucciones resuelve ambas claves juntas o usa los recibos de pointers. Los recibos no cambian la interfaz ordinaria de resolve.
