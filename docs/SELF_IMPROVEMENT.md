# Mejora continua supervisada

## Regla de gobierno
Todos los agentes pueden detectar y proponer mejoras, pero no pueden modificar, instalar ni promover reglas centrales o perfiles reutilizables por iniciativa propia. El usuario (o controlador expresamente autorizado para la modificación concreta) autoriza la promoción. Una propuesta, un resultado favorable, una aprobación técnica o acceso de escritura no equivalen a consentimiento. La autorización del controlador no se transmite a subagentes ni amplía permisos. No cambiar este principio por autoevaluación.

## 1. Detectar
En tareas complejas, incidentes, discrepancias de revisión o validaciones relevantes, comprobar al cerrar si hubo un fallo atribuible al sistema: requisito omitido, evidencia falsa/insuficiente, herramienta mal elegida, retrabajo evitable, delegación inútil, contexto ausente, instrucción contradictoria, riesgo o regresión. También detectar oportunidades reproducibles de mejorar resultados. No añadir evaluación ritual a consultas triviales correctas. Corregir primero el trabajo actual dentro del alcance autorizado.

## 2. Clasificar y registrar
Distinguir defecto local, limitación externa, error puntual del modelo y defecto reutilizable. No añadir una regla universal por una excepción local. Registrar únicamente el mínimo necesario en el proyecto o canal autorizado; para el núcleo, proponer un caso sintético/anónimo sin datos, nombres, secretos ni rutas de proyectos. No recopilar conversaciones ni telemetría por defecto. Un hallazgo grave no necesita repetirse para investigarse; una hipótesis no es un defecto confirmado.
Formato de propuesta: problema y evidencia, alcance, causa confirmada o hipótesis, efecto, cambio mínimo, alternativas (incluido no actuar), riesgos, criterios de aceptación, plan de validación y reversión. Unificar propuestas sobre la misma causa. Priorizar impacto y posibilidad de demostrar mejora, no ahorro aislado.

## 3. Probar sin autoaprobar
Identificar revisión exacta de base y candidato. Preparar cambios en una copia/artefacto autorizado sin promoverlos. Reproducir el fallo o establecer una comparación controlada; distinguir datos sintéticos y reales. Evaluar el mismo criterio con y sin cambio; proteger requisitos vigentes y casos de regresión; medir recursos después de calidad. La revisión independiente contrasta evidencia primaria y revisión exacta del candidato. Si no está disponible, marcar pendiente; no fingir delegación. Para cambios del núcleo, comprobar la suite del núcleo y criterios afectados; una suite verde no prueba por sí sola el comportamiento real.

## 4. Puerta de revisión
`scripts/review_improvement.py` comprueba la estructura y consistencia del expediente. No comprueba verdad de evidencia, identidad del revisor, autenticidad de la aprobación ni modifica archivos. El controlador debe verificar independientemente las fuentes, evaluaciones, revisiones y alcance antes de aceptar. Si falta evidencia, hay regresión, revisión obsoleta o disenso material, no recomendar promoción. Un resultado listo para aprobación nunca significa aprobado.

Ejemplo de estructura (datos ficticios, no evidencia):
```json
{
  "base": "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
  "candidate": "bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb",
  "problem": "La revisión omite un criterio material",
  "evidence": "Reproducción sintética identificada",
  "change": "Comprobar el criterio antes de recomendar aceptación",
  "rollback": "Restaurar el procedimiento anterior si hay regresión",
  "author": "implementer",
  "review": {
    "reviewer": "verifier",
    "candidate": "bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb",
    "verdict": "pass",
    "evidence": "Referencia a comprobaciones independientes"
  },
  "checks": {
    "original_problem": {"status": "pass", "evidence": "Reproducción antes/después"},
    "quality": {"status": "pass", "evidence": "Todos los criterios obligatorios"},
    "regressions": {"status": "pass", "evidence": "Suite, revisión y efectos relevantes"}
  }
}
```
Ejecutar desde el núcleo: `python scripts/review_improvement.py expediente.json --base <base-actual> --candidate <candidato-revisado>`. Los SHA son identificadores Git de 40 hexadecimales obtenidos externamente. No guardar expedientes privados en el núcleo; una propuesta universal anonimizada puede conservarse con autorización. No generar un expediente ficticio para obtener luz verde.

## 5. Promover y cerrar
Solo el controlador autorizado propone la promoción al usuario, o la ejecuta si este ya autorizó expresamente ese cambio concreto. Volver a comprobar que base y candidato no se movieron; si cambiaron, invalidar revisión y autorización afectadas y repetir lo necesario. Mantener historial de Git y forma de reversión. Registrar decisión, cambio, resultado de pruebas, limitaciones y próxima validación en estado del núcleo si pertinente. Una modificación nueva requiere autorización aplicable; no heredar una autorización indefinida. Si el entorno no puede probar la mejora real, señalarla como pendiente, no como mejora demostrada. No fusionar, publicar ni instalar por el mero resultado de este script.

## 6. Vigilar resultados
Cuando haya evidencia posterior de regresión, informar, proponer reversión o corrección concreta y repetir el ciclo. Mantener una sola fuente de verdad y evitar crecer por acumulación: consolidar o retirar reglas que no aportan valor solo mediante el mismo protocolo. Mejorar calidad primero; reducir recursos únicamente si se mantiene o mejora el resultado.
