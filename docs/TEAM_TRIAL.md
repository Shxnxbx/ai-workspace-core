# Comparación controlada por etapas

Para comparar el coste de distribuir validaciones de software usa scripts.team_trial.compare. Trabaja sobre código revisado en una revisión fija, con datos saneados y de bajo riesgo. Fija primero las entradas, resultados de referencia, modelo, esfuerzo, permisos y límite de intentos. No omitas revisiones obligatorias en la directa.

Usa Decimal desde el texto original para referencias decimales. La comparación exacta distingue decimales, enteros y booleanos, también en estructuras anidadas.

Cada modalidad recibe las mismas entradas y produce un objeto JSON que asocia identificadores de grupos con listas ordenadas de resultados. La directa agrupa la etapa en una sesión central. El equipo conserva la vía central o distribuye grupos independientes. Alterna el orden de las modalidades. No ejecutes texto producido por el modelo.

| Caso | Etapas del equipo |
|---|---|
| simple | central |
| growth | central, después researcher |
| parallel | researcher e implementer simultáneos |
| shrink | ambos simultáneos, después central |

Pasa case, expected (lista de mapas de resultados por etapa), direct y team (listas de mapas por perfil) y un set seen compartido entre comparaciones. En paralelo se asigna el primer grupo del mapa al investigador y el segundo al implementador. Cada perfil aporta groups (lista de claves asignadas), trace JSONL nativa en bytes de un turno sin herramientas, start y end del mismo reloj monotónico y settings como identificador de condiciones comunes. Conserva fuera del núcleo la asociación entre fuentes, instrucciones, grupos, perfiles y trazas. Comprueba esa correspondencia y la integridad del registro antes de puntuar. Las etiquetas del operador no autentican los eventos.

El informe suma tokens de todas las sesiones, distingue caché y salida, y mide el intervalo de cada etapa desde el primer inicio hasta el último fin. seconds incluye las pausas entre etapas y stage_seconds las excluye. Ambos excluyen preparación y coordinación fuera del intervalo. Una entrega incorrecta suprime la diferencia de rendimiento. Las trazas incompletas, duplicadas o sin solapamiento exigido invalidan la comparación.

Registra por separado intervenciones, retrabajo y tareas no completadas. Repite con orden alterno antes de extrapolar. Un ensayo con señales inyectadas mide distribución y coste. Para evaluar detección autónoma requiere observación independiente del cambio sin anticiparlo al controlador.
