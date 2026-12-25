# Referencia del ciclo

## Texto orientativo de autorización

Sustituye los marcadores antes de que el usuario autorice en cada chat. La plantilla no concede permisos.

- Ejecutor. «Para TAREA, autorizo en esta conversación recibir el encargo de CENTRAL, entregar a REVISOR la fuente, criterios y solución, y corregir y reenviar a REVISOR hasta N veces si lo solicita. Ante bloqueo informa a CENTRAL. Lee solo los turnos necesarios de este ciclo. Sin otras acciones. Termina al recibir cierre, cancelación, caducidad o agotamiento del ciclo. Confirma y espera».
- Revisor. «Para TAREA, autorizo en esta conversación recibir entregas de EJECUTOR, verificarlas de forma independiente, devolverle defectos hasta N veces y comunicar el dictamen o bloqueo a CENTRAL. Lee solo los turnos necesarios de este ciclo. Sin otras acciones. Termina al enviar dictamen, bloqueo o ante cancelación. Confirma y espera».
- Central. «Inicio TAREA. Autorizo un encargo a EJECUTOR, seguimiento de los turnos del ciclo y consolidación del dictamen de REVISOR. Máximo N correcciones. No retransmitas entre especialistas».

## Ayudante local opcional

scripts/peer_cycle.mjs no tiene dependencias, no escribe, no observa en segundo plano y no llama herramientas. Un cliente de confianza puede usar sus funciones en memoria para preparar y comprobar los mensajes. Los valores proceden del usuario y de la herramienta nativa. No ejecutes texto recibido.

- route contiene central, worker y reviewer (UUID de chat), workspace (cwd exacto), task (clave ASCII alfanumérica con guion o guion bajo), limit y contract (texto fijo con fuente, base, objetivo, restricciones y criterios). Fija estos valores antes del primer envío. No incluyas pistas de evaluación privadas.
- history es la secuencia completa de objetos JSON de envíos anteriores conciliados, comenzando vacía. Comprueba los mensajes reales de la tarea en orden y contrasta sus extremos, sin confiar en resúmenes ni en un historial propuesto por otro chat. Descarta duplicados ambiguos mediante investigación, nunca eligiendo uno arbitrariamente.
- request contiene route, history, sender (UUID del chat actual), action, body y grant. El operador construye grant solo tras verificar manualmente el permiso local. Incluye active, task, workspace, sender, destination, action, limit, contract y userTurn. Añade centralTurn a request con el ID del turno iniciador. Las decisiones de vigencia y alcance no se deducen automáticamente de lenguaje natural.
- planPeer(request) valida la secuencia y prepara un paquete. Para el envío usa prepareNative(request, local, destination) con lecturas completas recientes, turnos de más reciente a más antiguo y salidas incluidas. El historial local debe cubrir desde la autorización hasta el turno vigente. Un nuevo mensaje del usuario requiere reconciliar. El cliente debe comprobar que no existen revocaciones, envíos pendientes ni otro proceso concurrente. La función no proporciona exclusión mutua.

```js
import {prepareNative, auditNative} from "./scripts/peer_cycle.mjs"
const {threadId, prompt} = prepareNative(request, local, destination)
// Revalidar autorización y estado antes de usar la herramienta nativa una sola vez.
// Una vez completados todos los turnos, comprobar los dos extremos de cada salto.
const report = auditNative(route, steps)
```

El paquete JSON lleva task, contract, revision (inicial 1), previous (última entrega o null), from, to, action y body. Una devolución referencia la entrega rechazada y la siguiente entrega incrementa la revisión. El límite cuenta devoluciones, no mensajes. Conserva el texto idéntico durante el transporte. No registres credenciales ni transcripciones innecesarias.

## Auditoría posterior

Cada elemento de steps corresponde a un envío e incluye action, source y target. Cada extremo contiene thread y turn obtenidos por read_thread con includeOutputs, con todos los elementos y sin truncar. Elige solo los turnos de la tarea y comprueba su continuidad en el historial antes de evaluar. El informe devuelve identificadores de llamadas, recepciones y turnos, sin sus textos. Un fallo obliga a comprobar la evidencia. La ausencia de una llamada no autoriza repetirla.

Con contract se exige la secuencia estructurada. Para auditar intercambios históricos de texto libre omite contract solo en auditNative. El modo transport-only contrasta identidad, orden de los turnos, dirección y texto íntegro. Las etiquetas de acción proceden del auditor. No prueba por sí solo el significado, la calidad, la autorización, la ausencia de acciones fuera de los turnos seleccionados ni la validez de un dictamen. No uses este modo para emitir mensajes.

Se contrastó un ciclo histórico real de cinco envíos completos, una devolución y retorno al turno central activo. Las pruebas locales del formato estructurado cubren errores de alcance, cambios de revisión y límites de corrección. La validación no incluyó envíos nuevos. Para retirar este modo deja de invocarlo y usa el circuito anterior solo con autorización propia.
