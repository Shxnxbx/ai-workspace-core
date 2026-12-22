# Cambio de código o corrección de fallo

1. Comprueba instrucciones locales, estado Git y cambios ajenos; no sobrescribas. Para un fallo, reproduce y aísla causa antes de modificar.
2. Define criterio de aceptación proporcional. Localiza símbolos, pruebas y contratos; evita exploración masiva.
3. Implementa el menor cambio coherente. Publica código, fixtures y tests acoplados de forma atómica; no estados intermedios incompatibles.
4. Ejecuta las pruebas relevantes (amplía si hay impacto transversal) y comprueba el diff. Si no pueden correr antes de publicar, indícalo y verifica CI del commit exacto cuando esté disponible.
5. Conserva ramas y política de publicación locales; no hacer push forzado. Entrega evidencia, límites y próximo paso.
