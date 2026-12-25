# Reposo por eventos

Aplica a todos los emisores del [ciclo directo](PEER_CYCLE.md), incluso durante correcciones. No inicia servicios ni cambia permisos.

1. Acuerda una ruta por tarea y un único responsable por paso. Conserva localmente la identidad comprobada, el contrato mínimo y las parejas de mensajes ya conciliadas. No repitas list_threads por rutina. Invalida al cambiar proyecto, fuente, identidad o autorización.
2. Al recibir un mensaje nativo comprueba tarea, remitente, destino, revisión y enlace con la entrega anterior. Reutiliza evidencia inmutable del mismo ciclo. Lee solo extremos nuevos o ausentes. Agrupa por chat y reutiliza una misma vista reciente para varias comprobaciones del turno. Para prepareNative conserva las vistas completas exigidas del emisor y destino y comprueba siempre vigencia y revocaciones. Si falta contexto amplía la lectura antes de decidir.
3. Envía una vez el contrato compacto literal y el artefacto exigido, defecto concreto o dictamen. Omite conversaciones, razonamiento interno e informes de progreso. Conserva la fuente necesaria para la revisión independiente. El central solo recibe verify o block.
4. Registra el acuse disponible y termina inmediatamente el turno tras enviar. No uses wait_threads, consultas de estado, temporizadores, recordatorios ni mensajes de cortesía. Si falta acuse detente sin reenvío. El silencio deja la tarea pendiente. Solo el cliente puede activar un turno al recibir un mensaje. Si no lo soporta, declara el límite. Un retorno en el mismo turno no demuestra reactivación.
5. Al cierre comprueba ambos extremos de cada salto con la evidencia disponible. Si se autorizó auditoría adicional, agrupa las lecturas pendientes por chat. Distingue entrega, corrección y aceptación. Si el turno final sigue abierto, la medición completa queda pendiente hasta una observación posterior autorizada, sin sondeo.

Para medir el consumo al cierre o filtrar fuentes periódicas resuelve event_metrics.
