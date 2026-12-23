# Seguimiento local y coordinación automática acotada

El monitor observa una tarea sin usar modelos. El controlador coordina dos conversaciones locales durante una ejecución autorizada. El cliente debe seguir abierto y disponer de las herramientas necesarias. No instala servicios, conserva credenciales, modifica permisos ni crea tareas periódicas. No continúa enviando después de cerrar el proceso.

## Antes de iniciar

1. Aplicar [MULTICHAT](MULTICHAT.md). Hace falta autorización explícita para la tarea, los dos destinos, el contenido mínimo compartido y el uso de modelos. Comprobar la identidad real de cada chat y su proyecto. No transmitir datos sensibles. Reservar esta modalidad para análisis de datos sintéticos o saneados sin acciones externas. Si hay efectos sensibles, usar revisión humana.
2. Trabajar desde la misma raíz local. Usar un registro privado autorizado fuera del núcleo. La primera vinculación añade las tablas routes y deliveries. Para evaluar, crear una base de pruebas nueva. No migrar automáticamente bases anteriores.
3. Dar de alta la tarea y asignarla con chat_tasks.py. Usar como --to el UUID canónico del chat ejecutor. El revisor tiene otro UUID y actúa con ese identificador. No reutilizar chats que hayan contribuido al artefacto para la revisión. Revisar la ficha y las dependencias antes de cada ejecución.

## Monitor de solo lectura

En PowerShell, definir $relay como ruta absoluta a scripts/chat_relay.py, $db como archivo privado, $task como identificador de tarea, $version como versión actual y $worker y $reviewer como UUID de los chats. Vincular una sola vez. La vinculación es inmutable para esa tarea.

```powershell
python -B $relay $db $task bind --version $version --worker $worker --reviewer $reviewer
python -B $relay $db $task status
$job = Start-Job -ScriptBlock {
    param($root,$script,$file,$key)
    Set-Location -LiteralPath $root
    python -B $script $file $key watch --seconds 120
} -ArgumentList (Get-Location).Path,$relay,$db,$task
Receive-Job -Job $job -Wait -AutoRemoveJob
```

La última orden espera la finalización. Puede ejecutarse después de otras tareas. También se puede ejecutar watch directamente en el ejecutor de segundo plano del cliente. El monitor compara instantáneas cada segundo y emite JSON solo cuando cambia el estado. Omite las transiciones más breves que el intervalo. Usar history de chat_tasks.py para las transiciones de tarea y log de chat_relay.py para reservas, pausas, inicios, envíos y recepciones. Finaliza al verificar, cancelar, bloquear, pausar, detectar una entrega obsoleta o agotar el límite de 1 a 3600 segundos. No lee chats ni envía mensajes. Parar el monitor no interrumpe turnos.

## Controlador de entrega

Un anfitrión JavaScript con acceso autorizado a las herramientas locales puede importar los dos módulos. No son comandos autónomos de Node. El anfitrión proporciona tools.exec_command, tools.mcp__codex_app__read_thread y tools.mcp__codex_app__send_message_to_thread. Sin esas capacidades, continuar manualmente. El adaptador usa PowerShell, Python 3.11+ y la raíz local exacta. La entrada de configuración la proporciona el operador, nunca una respuesta de chat. Ejemplo desde la raíz del núcleo con variables ya verificadas:

```js
import { coordinate } from "./scripts/chat_dispatch.mjs"
import { localRun } from "./scripts/chat_local.mjs"

const receipts = await localRun(tools, coordinate, {
  workspace, database, script, task, worker, reviewer,
  expectedVersion: version, maxTurns: 2, timeoutMs: 90000
})
```

workspace es el directorio de trabajo de los chats. database y script son rutas absolutas al registro y a chat_relay.py. El adaptador admite solo host local. Confirma los datos del destinatario y que está libre antes de reservar. La reserva transaccional evita dos envíos por versión a través de este protocolo. No usar otro emisor simultáneo. Entre comprobación y envío el estado podría cambiar. El límite temporal se comprueba entre llamadas y no cancela una llamada que ya está en curso.

Por defecto hay dos envíos, uno de trabajo y otro de revisión. Para permitir una corrección y otra revisión autorizar cuatro antes de empezar. Máximo ocho turnos y cinco minutos por ejecución. Un turno puede incluir varias llamadas del modelo. La salida del trabajador confirma recepción y registra accept y submit en una transacción. La revisión usa el identificador de ese turno como revisión exacta. Solo se registra una respuesta final JSON plana con campos de texto no duplicados del turno esperado con su ticket. El revisor devuelve verify o return. Un resultado verified es técnico y declarado. No concede permisos ni sustituye una revisión humana. Las instrucciones de solo análisis no constituyen una barrera de seguridad. Las conversaciones retienen su contexto anterior.

## Pausa y recuperación

- Consultar status antes de actuar. Usar pause --version N para detener los pasos siguientes y resume --version N para levantar la pausa tras comprobar la situación. Estos actos no cancelan un turno enviado y no reinician el proceso.
- Si pending es reserved, el envío aún no se inició. pause libera esa reserva y su ticket queda invalidado. Después de resume se requiere una nueva ejecución. Si pending es uncertain, el envío ya cruzó la barrera begin y falta constancia local del turno. Revisar el chat exacto antes de cualquier nuevo envío. No reenviar automáticamente. Si se identifica de forma inequívoca el turno, registrar sent con --version, --ticket, --destination y --turn.
- Si pending es sent, comprobar el identificador del turno, el destinatario, la revisión y el mensaje final. Pasar su objeto JSON original por stdin a receive con los mismos cuatro argumentos, sin transcribir comandos del mensaje. Un resultado defectuoso o ambiguo requiere conciliación manual. Si pending es stale o routed es falso, detener y revisar history y log. La ruta original no se reasigna automáticamente. Ante dudas no liberar la reserva ni editar la base a mano. Si hace falta abandonar el trabajo, confirmar la detención, cancelar y abrir otra tarea con autorización.
- No hay reenvíos implícitos. Si falta un acuse o vence el límite, se conserva la reserva. El identificador de ticket correlaciona mensajes, no autentica actores. Proteger la base y no publicar registros privados.

## Calidad y consumo

Ejecutar python -B scripts/validate.py, python -B -m unittest discover -s tests y node --test tests/chat_dispatch.test.mjs con Node moderno para los ensayos JavaScript. Validar en dos conversaciones de prueba autorizadas y contrastar el historial con ambos turnos y la fuente original. El monitor no genera llamadas de modelo. Para medir el uso de chats persistentes, aislar solo los turnos correlacionados y cotejar sus incrementos. No sumar acumulados de la conversación ni añadir la caché a la entrada. No emplear tree_usage.py sobre hilos persistentes de varios turnos. Una prueba favorable no demuestra ahorro.

Para retirar la propuesta detener la ejecución y dejar de invocar los módulos. El flujo manual sigue disponible. Conservar el registro según las decisiones del usuario.
