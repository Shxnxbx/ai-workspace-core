# Revisión y auditoría

- Confirma alcance, revisión exacta (SHA/diff), reglas locales y si es solo lectura.
- Prioriza comportamiento incorrecto, regresiones, seguridad, integridad de datos y contratos; no estilo que ya controla el lint.
- Traza cada hallazgo a evidencia concreta y verifica contraejemplos. Separa confirmado, posible y no evaluado; no inventar severidad ni tests.
- Reporta impacto, localización, condiciones y corrección mínima o prueba recomendada. Los resultados limpios no demuestran ausencia de errores.
- No editar por defecto durante revisión de solo lectura.
