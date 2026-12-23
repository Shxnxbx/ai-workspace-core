# Coordinación entre chats por proyecto

No activa chats, perfiles ni servicios. Aplicar solo con autorización para guardar estado y para comunicar el encargo al destino. No mezclar proyectos, transcripciones, credenciales ni datos de terceros.

## Elección del contexto

Mantener una conversación principal por objetivo. Resolver directamente consultas pequeñas. Usar un subagente temporal si basta un resultado independiente. Abrir un chat persistente separado solo por petición del usuario y si el trabajo tendrá continuidad propia. No crear un chat por cada mensaje o especialidad. En revisiones separar contexto, personas que implementaron y quienes verifican.

## Almacenamiento

Para ciclos directos autorizados sin registro externo sigue [coordinación entre pares](PEER_CYCLE.md). El almacenamiento descrito a continuación corresponde al modo con registro.

Python 3.11+ con SQLite. Desde la raíz estable del proyecto de trabajo, indicar el script del núcleo y un archivo nuevo de confianza en una carpeta privada local fuera de repositorios y carpetas sincronizadas. Todos los contextos deben usar ese mismo directorio de trabajo y archivo. No usar ubicaciones de red. El programa comprueba la huella de la ruta del directorio actual. Un cambio de ruta requiere revisar la correspondencia antes de continuar. No hay un índice global. Guardar solo la evidencia mínima, preferentemente referencias saneadas. El historial conserva versiones antiguas. No usar secretos en argumentos, que también pueden permanecer en el historial del terminal.

## Flujo mínimo en PowerShell

Definir $tool como ruta absoluta a scripts/chat_tasks.py y $db como ruta del archivo privado. Las etiquetas son referencias locales en minúsculas. Mantener el mismo identificador por participante y otro por chat, sin incluir tokens de acceso.

```powershell
python -X utf8 $tool $db init --actor lead
python -X utf8 $tool $db new t1 --actor lead --chat control --goal 'Contrastar la fuente' --scope 'Documento de prueba, solo lectura' --criteria 'Indicar unidad y fecha' --base r1 --next 'Asignar'
python -X utf8 $tool $db assign t1 --actor lead --chat control --version 1 --owner researcher --to fuentes --next 'Confirmar recepción'
python -X utf8 $tool $db handoff t1
python -X utf8 $tool $db accept t1 --actor researcher --chat fuentes --version 2 --next 'Contrastar'
python -X utf8 $tool $db submit t1 --actor researcher --chat fuentes --version 3 --revision r1 --evidence 'Documento, página 2, EUR, enero de 2026' --next 'Verificar en original'
python -X utf8 $tool $db verify t1 --actor reviewer --chat control-qa --version 4 --revision r1 --evidence 'Página 2 contrastada con el original'
python -X utf8 $tool $db list
python -X utf8 $tool $db history t1
```

Los datos del ejemplo son ficticios. El programa no autentica actores ni comprueba el contenido de la evidencia. La base requiere usuarios cooperativos y almacenamiento protegido por el sistema. Las etiquetas pueden suplantarse. Un estado verified solo registra una comprobación técnica declarada. Nunca autoriza fusiones, publicación, modificación del núcleo o gastos.

Si el receptor aún conserva la ficha completa, puede comprobar [si ha cambiado](EFFICIENCY.md) antes de pedirla de nuevo. En un chat nuevo entregar siempre el contexto necesario.

## Reglas de operación

- El coordinador registra new y assign. Usar --depends por cada tarea previa ya existente. Solo se puede asignar tras verificarlas. Evitar dos escritores sobre el mismo artefacto. Revisar list antes de asignar y usar list --chat para consultar destino o último interlocutor.
- Registrar assign no entrega el encargo. Seguir skills/chat-coordination/SKILL.md. Solo quien recibe registra accept tras cotejar alcance, fuente, revisión y permisos. Sin respuesta mantener assigned. Si el usuario no autorizó el envío, devolver la ficha en la conversación actual.
- Usar siempre --version de la última ficha. Una escritura concurrente invalida el intento. Volver a consultar y resolver el conflicto sin repetir a ciegas. Cada cambio requiere --actor y --chat, y --next salvo para verify y cancel.
- El responsable usa block con --note para guardar avance y obstáculo, y resume con --note tras resolverlo. Para cambiar responsable, detener primero el trabajo, registrar block y después assign. Antes de reasignar una entrega pendiente, comprobar que el destino previo no está trabajando.
- En submit usar --revision exacta del resultado y --evidence con referencias de artefacto, pruebas, resultados y límites. Enviar al revisor el original y criterios, sin anticipar el veredicto. Verificar externamente que la revisión sigue vigente y que el revisor es independiente. Si falla, return con --revision del envío y --note devuelve a active y descarta evidencia vigente. Consultar history para recuperar el envío anterior.
- El coordinador puede registrar cancel con --note tras confirmar que el trabajo se detuvo. Cancelar primero las tareas dependientes pendientes. El registro no interrumpe procesos. Los estados terminales son inmutables. Si cambia un resultado verificado, crear tarea nueva, detener dependencias afectadas y revisar su vigencia manualmente.
- Para cambiar de dispositivo sin acceso al mismo archivo, transmitir únicamente la ficha autorizada y volver a validar en origen. No replicar bases en paralelo. Sin herramientas de comunicación se permite el traspaso manual.

## Verificación y límites

Si se interrumpe una escritura o no llega el recibo, consultar primero handoff e history. La transacción puede haberse confirmado antes del fallo de salida. No repetir sin comprobar la versión.

Ejecutar python -B -m unittest discover -s tests desde la copia de desarrollo. Comprobar recepción efectiva con una tarea sintética y un retorno independiente. El tiempo registrado es UTC. El registro por sí solo no sincroniza ni autentica identidades. El [monitor opcional](BACKGROUND.md) añade seguimiento y coordinación acotada. Para abandonar la propuesta basta con dejar de invocar el programa. Conservar el registro local conforme a las decisiones del usuario.
