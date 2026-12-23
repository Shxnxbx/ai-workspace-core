# Especialización y colaboración de agentes (diseño, no despliegue)

Las reglas comunes son las del núcleo; un perfil de agente especifica misión, herramientas permitidas, entradas, salidas y criterios verificables. Una skill es un procedimiento cargado bajo demanda. Una herramienta ejecuta una operación concreta y verificable; no necesita un modelo si basta código. Los agentes no son conversaciones que compartan memoria automáticamente.

## Perfiles reutilizables
- Coordinador: entiende objetivo, alcance, riesgos y criterios; asigna solo trabajo necesario, conserva control humano y sintetiza.
- Investigador: obtiene evidencia primaria, selecciona fuentes y declara lagunas; no toma decisiones finales.
- Implementador: realiza cambios acotados, pruebas deterministas y evidencia de ejecución; no se autoaprueba.
- Revisor crítico: busca errores, contraejemplos, regresiones y riesgos; recibe la pregunta, restricciones y artefactos, no la conclusión como verdad.
- Verificador: contrasta resultados contra criterios observables y ejecuta comprobaciones autorizadas; diferencia verificación de opinión.

## Cuándo delegar
Una tarea simple se resuelve en una sesión; para tareas complejas usar perfiles independientes si aportan reducción de sesgo, especialización o paralelismo útil. Evitar comités por defecto, duplicar búsquedas y pedir a varios agentes la misma operación determinista. Si dos tareas dependen entre sí, pasar un handoff claro en vez de delegar simultáneamente. No delegar sin autorización cuando esta sea necesaria o ampliar acceso mediante delegación.

## Contrato de handoff
- Objetivo y límites explícitos; fuente/revisión exacta y contexto mínimo necesario.
- Responsabilidad y formato de salida.
- Hallazgos, evidencia, supuestos, contraevidencia y verificaciones reales.
- Bloqueos, incertidumbre y revisión requerida; no credenciales ni datos innecesarios.
- Coordinador resuelve conflictos por evidencia y criterio de aceptación, no mayoría. Si falta información, pedir decisión.

La independencia requiere instrucciones y contexto separados, no solo nombres o roles actuados dentro de un único mensaje. No asumir que dos modelos comparten fuentes independientes o son infalibles. Validar resultados con la batería de evaluación, seguridad y pruebas reales antes de adoptar. El perfil verificable del Verificador está en agents/verifier.toml; consultar docs/VERIFIER.md para instalarlo y utilizarlo. Este documento por sí solo no instala agentes, no crea GPTs ni habilita una integración. La configuración de herramientas/skills/perfiles depende del entorno y debe verificarse aparte.
