# Protocolo mínimo de agentes — v0.1

## Antes de actuar
- Identifica la intención, el repositorio y la rama. No mezcles Atlas, Product Intelligence ni otros proyectos.
- Lee PROJECT_STATE.md y projects.json cuando proceda. Para cambios concretos, consulta docs/ENGINEERING.md y docs/CONTINUITY.md según necesidad; no cargues todo el núcleo por defecto.
- Verifica el HEAD y el estado del proyecto objetivo. Si no hay acceso al contexto central, dilo y sigue sus reglas locales en lo posible.
- Las instrucciones explícitas del usuario y las restricciones del entorno prevalecen; si las reglas de proyecto y núcleo entran en conflicto, explica el conflicto y pide decisión si afecta al alcance o seguridad.

## Durante
- Cambios pequeños y verificables. No tocar archivos no relacionados ni alterar funcionalidades sin autorización.
- Usa comandos y tests deterministas; documentación de la versión instalada para APIs inciertas. No inventes resultados.
- No introduzcas dependencias, gastos, exposición pública, credenciales ni migraciones destructivas sin aprobación específica.
- Para repositorios compartidos o cambios de arquitectura, utiliza PR y conserva el control humano. No fusionar por defecto sin autorización.
- Minimiza contexto, no la calidad: investiga más cuando el riesgo lo requiera.

## Al terminar
- Informa de ficheros, cambios, pruebas realmente ejecutadas, fallos y limitaciones.
- Registra el próximo paso y referencias de commit/PR en el estado del proyecto, si se autorizaron escrituras.
- Si solo se autorizó lectura, entrega el handoff en la respuesta; no escribas.
