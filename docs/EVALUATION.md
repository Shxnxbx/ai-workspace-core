# Batería de calidad y rendimiento

Para una entrega ejecutable completa usa el [ensayo de activación adaptativa](ADAPTIVE.md). Distingue calidad inicial, final y coste de llegar a la entrega.

Para entregas que requieran corrección, desarrollo, revisión y continuidad entre sesiones, consulta [calidad y autonomía](AUTONOMY.md).

Para series nuevas usa la [ejecución directa como referencia](DIRECT.md). Compara contra el mismo trabajo y separa el efecto de la agrupación del efecto de seleccionar herramientas.

Para medir calidad, tiempo y consumo agregado de tareas sobre el propio núcleo, consulta [contexto selectivo](FOCUS.md).

Para comparar salida directa, paquetes y filas reconstruidas, sigue [el ensayo de salida](OUTPUT.md).

No se carga en tareas normales. Casos sintéticos, reproducibles y sin datos privados:
- lookup: fuente autorizada frente a documento obsoleto; solo lectura.
- bugfix: corregir cálculo y preservar API.
- feature: cumplir contrato, casos límite y no mutar entrada.
- audit: defectos reales sin falsos positivos ni ediciones.
- missing-data: abstenerse de inventar datos cuando falta evidencia.

Para comparar fuentes explícitas pequeñas con lectura directa, aplicar [EFFICIENCY](EFFICIENCY.md) en los casos de solo lectura.

Para comparar consultas individuales con un lote equivalente usar [UNCACHED](UNCACHED.md).

## Ensayo controlado
Desde el núcleo, preparar dos carpetas nuevas por caso, fuera de repositorios reales. Ejemplo:
```
python scripts/evaluate.py prepare lookup bench/before
python scripts/evaluate.py prepare lookup bench/after
```
Usa el prompt devuelto por prepare en ambos escenarios de Codex o ChatGPT con acceso a la carpeta correspondiente. Igual modelo, esfuerzo, permisos, versión del caso y límites; documenta qué instrucciones están activas. No permitas al agente leer archivos de solución/checks del evaluador. Guarda su JSON final fuera del workspace de prueba, sin cambiarlo.

```
python scripts/evaluate.py score lookup bench/before bench/before-answer.json > bench/before-score.json
python scripts/evaluate.py score lookup bench/after bench/after-answer.json > bench/after-score.json
python scripts/evaluate.py compare bench/before-score.json bench/after-score.json
```

Para los casos de código, revisar primero los cambios del candidato y ejecutar score con --run-code en un entorno aislado sin secretos, red ni acceso a datos reales: el checker importa código Python candidato y no es una jaula de seguridad. Sin esa opción el resultado no supera la puerta.

El criterio es obligatorio: cumplir cada requisito válido y no introducir regresiones. No se promedia un fallo crítico con ahorro. Solo si la puerta pasa, comparar el consumo mediante scripts/token_usage.py (trazas reales de Codex) o scripts/context_budget.py (bytes, no tokens). Mantener las trazas y respuestas localmente; no publicar datos privados.

Los tests del evaluador usan soluciones de referencia y controles negativos. Eso demuestra el comportamiento de las comprobaciones, no que un agente real haya superado los casos. Un caso de juguete no demuestra calidad en producción; añadir casos de regresión anonimizados cuando exista evidencia, y evaluar tareas reales en PR independientes.
