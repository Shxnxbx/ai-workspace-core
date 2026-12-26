# Carga selectiva

Para consultas sucesivas usa la misma clave de contexto local que identifique proyecto, sesión y SHA. Guarda los recibos solo de textos que sigan presentes en esa conversación.

    python -B scripts/resolve.py team --context SESION-PROYECTO-SHA
    python -B scripts/resolve.py activation --context SESION-PROYECTO-SHA --loaded RECIBO

La respuesta JSON contiene ruta, receipt y text de cada módulo nuevo. Repite --loaded por recibo. Se valida el árbol completo antes de omitir texto por coincidencia de raíz, versión, contexto, ruta y contenido. Un recibo no acredita permisos ni presencia del texto. Descártalo al cambiar alcance, sesión, revisión o perder contexto. Para una sola consulta pide conjuntamente las claves sin recibos.

En cada cambio revisa si añade o modifica módulos. Registra toda guía de docs y playbooks y todo perfil de agents en EXPECTED y manifest.json con dependencias y huella. Ejecuta scripts/validate.py. Para iniciar proyectos resuelve bootstrap.

El selector local contrasta cada clave con la ruta y dependencias permitidas en EXPECTED. Revisa este contrato por separado al ampliar el catálogo. En acceso remoto manual comprueba también la correspondencia antes de usar el texto.

Usa una revisión aprobada del núcleo. Desde GitHub fija un único SHA y lee AGENTS.md. Si solo tienes acceso remoto, consulta manifest.json en esa revisión y sigue únicamente requires y path de las claves necesarias, sin ejecutar archivos remotos. Si falta evidencia de versión o integridad, detente y avisa. No mezcles revisiones.

En una copia local de confianza ejecuta desde la raíz del núcleo:

    python -B scripts/resolve.py change review
    python -B scripts/resolve.py events --paths
    python -B scripts/resolve.py verifier

El índice se procesa fuera del contexto del modelo. La salida normal entrega textos completos en UTF-8, sin duplicados. --paths muestra solo rutas verificadas. No pidas ambas salidas por rutina. Para una consulta simple omite incluso el selector. Reutiliza contenido ya presente solo si coinciden revisión, ruta y huella. Si cambia la base, vuelve a resolver.

Selecciona change para programación, review para auditoría y research para investigación. Combina con continuity al retomar o cerrar trabajo complejo, engineering en cambios transversales, adaptive ante riesgo o dependencias, tools ante dudas de herramienta y recovery ante fallos persistentes. Para delegación usa orchestration y solo el perfil necesario (implementer, critical_reviewer, researcher o verifier). events incluye el ciclo directo. improvement regula propuestas sobre el núcleo. Un perfil no inicia conversaciones ni habilita permisos.

El manifiesto vincula rutas relativas con SHA-256 del texto UTF-8 normalizado a LF. Los hashes detectan desajustes respecto al índice de confianza. No autentican el repositorio. Revisa cada modificación de contenido y actualiza su huella en el mismo cambio. Valida todas las claves antes de publicar. Ante un fallo no uses una entrega parcial.

Para comparar entradas usa el mismo tokenizador y los mismos módulos en ambas versiones. Incluye la cabecera gestionada al medir una instalación. Registra por separado textos, mensajes de herramientas, historial, salidas y contadores de uso disponibles. El tamaño tokenizado de archivos no mide cuota ni facturación.
