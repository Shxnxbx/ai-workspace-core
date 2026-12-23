# Deduplicación segura y medición

Este procedimiento se usa solo al simplificar reglas de un proyecto. No se carga por defecto.

## Inventario y equivalencia
1. Identificar proyecto, revisión y todas las instrucciones activas (incluidas las locales anidadas y overrides). Consultar solo esos archivos; no analizar todo el código para migrar texto.
2. Separar cada regla en obligación, alcance, excepciones y evidencia. Clasificar: universal, procedimiento específico, dominio local o conflicto.
3. Mapear cada candidata a la regla o procedimiento central equivalente. Coincidencia de palabras no demuestra equivalencia. Conservar restricciones más fuertes, requisitos del dominio, comandos, políticas de ramas, permisos y decisiones locales. Si falta cobertura, mantener regla local o proponer mejora central.
4. Verificar acceso y selección de instrucciones en todos los entornos en que se ejecuta ese proyecto (móvil, escritorio, CI/agentes remotos según corresponda). Si algún entorno no puede acceder, no retirar obligaciones necesarias de sus reglas locales. Mantener una alternativa local mínima autorizada.
5. Presentar cambios como PR revisable con mapeo de obligaciones y riesgos. Jamás tocar otros repositorios como efecto lateral de una migración.

## Comparación de contexto
Comparar los archivos realmente consultados para la misma clase de tarea, no solo el AGENTS.md local. Incluir guía global, reglas locales, procedimientos y documentos específicos ambos lados. Evitar contar archivos que no se cargaron. El comparador calcula bytes de archivos distintos suministrados, no el contexto total (prompts, herramientas, fragmentos repetidos y salida quedan fuera).

Ejemplo, con las rutas reales de cada ensayo:
```
python scripts/context_budget.py --before old/AGENTS.md --after AGENTS.md --after new/AGENTS.md --after playbooks/change.md
```

Para medir tokens reales, ejecutar tareas equivalentes en una sesión nueva con modelo, esfuerzo, permisos, revisión y criterio de aceptación comparables. Registrar por separado (si el cliente lo muestra) tokens de entrada, salida, cache y razonamiento; no sumar métricas superpuestas. Registrar iteraciones, pruebas y fallos. Si no existen contadores fiables, declarar la limitación: bytes y duración no son tokens. Repetir si la tarea es no determinista; comparar resultados correctos, no solo respuestas breves.

## Puerta de calidad (obligatoria antes de comparar consumo)
Definir antes de medir criterios de aceptación observables: precisión, completitud, cobertura de requisitos, seguridad, pruebas y evidencia según la tarea. Evaluar ambos resultados contra los mismos criterios; los recortes, omisiones o errores críticos invalidan la optimización aunque consuma menos. Una respuesta concisa no es por sí sola una respuesta mejor. Si el resultado mejora con más recursos, puede ser la opción preferente, documentando el coste; si es equivalente, preferir menor consumo y menos retrabajo. Un contador de tokens o una coincidencia textual simple no evalúa calidad en tareas complejas. Cuando falte evidencia suficiente, no declarar mejora ni degradación demostrada.
