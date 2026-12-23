# Estado del núcleo

## 0.12.0 en revisión

- Base 2f92e36, PR #11 integrada. Coordinación local por proyecto en docs/MULTICHAT.md y scripts/chat_tasks.py. Sin activación automática.
- Ensayo sintético de traspaso entre contextos con devolución y corrección. Pendiente de verificar el transporte entre chats persistentes del cliente. El registro no autentica actores ni concede autorización.
- Siguiente paso tras revisión y aprobación humana: comprobar el flujo de recepción con dos conversaciones autorizadas. No fusionar o instalar por inferencia.

## 0.11.0

- Investigador, implementador y revisor crítico verificados en sesiones nuevas con casos sintéticos. El implementador necesitó repetir el ensayo con contrato JSON exacto. No se infiere superioridad frente a la ejecución directa.
- Medición agregada local limitada a un nivel de delegación y un turno por hilo. Ver docs/RELEASE_011.md.

## Historial de 0.10.0

- Versión 0.10.0: protocolo de mejora continua supervisada, informe de consistencia del expediente y controles negativos. Sin autoaprobación por agentes.
- Prioridad absoluta: calidad antes que tokens; núcleo universal sin inventario ni datos de otros proyectos.
- v0.9: coordinación condicional, handoff, integración y puerta de calidad. El interlocutor principal coordina.
- Perfil verifier y skill v0.8; una prueba ficticia independiente favorable, sin generalización demostrada.
