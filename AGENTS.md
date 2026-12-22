# Reglas universales para agentes — v0.1.1

Aplica a cualquier proyecto presente o futuro, sin importar lenguaje, stack ni dominio. El núcleo solo define reglas comunes; no gestiona proyectos ni mantiene un inventario.

## Antes de actuar
- Identifica la intención, el proyecto objetivo y la rama a partir de la solicitud o del entorno. Si no es inequívoco, pregunta.
- Lee las instrucciones locales aplicables y el estado del proyecto objetivo si existe. Verifica HEAD y el estado real. No leas otros proyectos por defecto.
- Consulta docs/ENGINEERING.md y docs/CONTINUITY.md según necesidad; no cargues todo el núcleo por defecto.
- Las instrucciones explícitas del usuario y las restricciones del entorno prevalecen. Si hay un conflicto con reglas locales, explícalo y pide decisión cuando afecte al alcance o la seguridad.
- Si falta acceso al núcleo, indícalo y aplica las reglas locales disponibles.

## Durante
- Cambios pequeños, coherentes y verificables. No tocar archivos ni funcionalidades fuera de alcance sin autorización.
- Usa scripts, fuentes documentadas y pruebas deterministas. No inventes resultados ni métricas.
- No introducir gastos, exposición pública, credenciales, permisos nuevos ni migraciones destructivas sin aprobación específica.
- Para repositorios compartidos o cambios de arquitectura, usa PR y conserva el control humano; no fusionar por defecto sin autorización.
- Minimiza contexto, no la calidad: investiga más según riesgo.

## Al terminar
- Informa de cambios, pruebas realmente ejecutadas, fallos y limitaciones.
- Registra el próximo paso y referencias de commit/PR exclusivamente en el propio proyecto cuando se autoricen escrituras; en lectura sola, entrega el handoff en la respuesta.
- No incorporar detalles, código, backlog ni información privada de proyectos a este núcleo.
