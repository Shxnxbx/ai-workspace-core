# Selección de herramientas — bajo demanda

Para sesiones independientes autocontenidas, consulta [contexto selectivo](FOCUS.md) antes de omitir aplicaciones. Conserva toda herramienta necesaria para obtener o contrastar evidencia.

Calidad primero: elegir la fuente que puede responder al requisito con evidencia suficiente, no la herramienta más llamativa ni la más barata. Si el dato ya está verificado en el contexto y no exige actualización, responder directamente. Una ruta simple evidente no necesita el selector.

## Matriz de elección

| Necesidad | Primera elección | Alternativa o comprobación |
|---|---|---|
| Dato proporcionado, estable, redacción | Razonamiento directo | Preguntar si falta un dato bloqueante |
| Cálculos, validaciones, deduplicación, transformaciones | Código determinista | Prueba del resultado y unidades |
| Repositorio activo local | Git y lectura dirigida; scripts/tests | GitHub para estado remoto, CI y PR cuando proceda |
| Repositorio privado remoto | Conector GitHub | CLI autenticada y autorizada; no búsqueda pública para datos privados |
| Documentación de una versión concreta | Docs oficiales / Context7 si aporta contexto preciso | Contrastar API/versión con fuente oficial o código instalado |
| Información actual pública | Búsqueda directa, fuentes primarias | Firecrawl cuando extracción estructurada o varias páginas añaden valor; no duplicar búsquedas |
| Estado interactivo o cuenta privada | Conector específico, si soporta el dato/acción | Navegador solo si necesario y autorizado; no eludir bloqueos |
| Mercados/fundamentales | FMP u otro proveedor estructurado | Informes, comunicados y fuentes oficiales; fecha/moneda y límites |
| Métricas on-chain | Nansen u otro proveedor especializado | Explorador/documentación de la red, confirmar cobertura y periodo |
| Demanda/competencia | Similarweb, Semrush u otros datos especializados | Contrastar estimaciones, mercado, fechas y muestra |
| Pagos y eventos | Stripe o herramienta oficial del servicio | Logs locales de la integración y docs; lectura antes de escritura |
| Diseño existente y prototipos | Figma si se trabaja con archivos de Figma | Capacidades de diseño nativas, assets y especificación |
| Archivos y entregables | Herramientas nativas de documentos/código | Conector donde reside la fuente, si es necesario |

Los nombres son ejemplos, no conexiones confirmadas, requisitos ni recomendaciones automáticas. Descubrir disponibilidad y capacidades reales durante la sesión. En caso de petición explícita de proveedor/medio, respetarla salvo restricción superior y comunicar limitaciones.

## Cómo elegir
1. Clasificar fuente y operación. Si requiere datos privados, permanecer en el servicio autorizado. Si requiere evidencia pública actual, no responder por memoria.
2. Preferir acceso mínimo y herramienta específica que devuelva solo campos/rangos necesarios, siempre que cubra el requisito. Consultar fuente oficial/independiente cuando el riesgo lo requiera.
3. Separar lectura y escritura; confirmar permisos, cuota y coste incremental antes de operaciones potencialmente facturables o sensibles. No tratar una conexión como autorización para actuar. No autorizar transacciones, desplegar ni ampliar acceso por recomendación del selector.
4. Si una herramienta no existe, falla o no cubre el dato, usar la alternativa pertinente permitida con el mismo alcance, o reconocer el bloqueo. No repetir sin razón ni evadir restricciones.
5. Conservar evidencia suficiente para verificar y no pedir a dos herramientas el mismo dato si no hace falta contraste.

## Planificador opcional
`python scripts/select_tools.py request.json inventory.json`

Petición: {"source":"remote_repo","operation":"read","high_stakes":false,"authorized":false}
Inventario: [{"id":"github","provider":"github","capabilities":["remote_git"],"modes":["read"],"available":true,"incremental_cost":"none"}]

Usar capacidades abstractas, no inventar disponibilidad. incremental_cost admite none, approved, unapproved y unknown; unknown se usa solo cuando puede existir coste incremental desconocido. approved exige autorización vigente ya obtenida para esa acción. high_stakes exige verificación externa adicional; la aplicación de reglas de seguridad, permisos, fuentes y citas sigue siendo responsabilidad del agente.

El resultado es un plan, no ejecución, selección automática de plugin, aprobación, garantía de veracidad ni garantía de ahorro. Alternativas son candidatos, no pasos obligatorios; el verificador propuesto puede compartir fuentes subyacentes y requiere revisión de independencia. Las decisiones complejas y excepciones se resuelven mediante juicio y normativa aplicable.
