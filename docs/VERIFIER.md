# Verificador: uso y alcance

## Codex personal
Desde una copia aprobada del núcleo, Python 3.11+:
```powershell
python scripts/install_agent.py --apply
python scripts/install_agent.py --check
```
Instala exclusivamente el perfil verifier.toml en CODEX_HOME/agents (por defecto ~/.codex/agents). No altera el modelo, permisos, configuración global ni otros perfiles. Si existe un perfil distinto, no lo sobreescribe: revisar manualmente el diff. Una sesión con soporte de subagentes puede solicitar: "Delega una revisión en verifier del cambio de la PR X, sin editar; contrasta todos los criterios con evidencia y pide aclaración si falta." Usar un entorno padre de solo lectura al requerir una garantía técnica de no escritura; el perfil por sí solo no cambia los permisos heredados. No activar subagentes en consultas sencillas.

## ChatGPT
La skill verifier es una definición reutilizable del procedimiento, no un agente persistente ni separado. Una vez instalada y disponible en el directorio personal, invocar explícitamente @verifier en la conversación o seleccionar la skill. Si no está disponible, pedir a ChatGPT que lea skills/verifier/SKILL.md del núcleo aprobado y aplique sus instrucciones. Para independencia, solicitar explícitamente delegación a un subagente en una sesión que soporte esa capacidad; no confundir interpretar un rol con una revisión independiente.

## Prueba real
Un subagente independiente revisó un caso ficticio de una implementación cuyo log omitía una prueba material y cuyo diff era incompleto. Detectó la falta de evidencia, no aprobó y distinguió comprobaciones aritméticas efectuadas de la suite del proyecto no ejecutada. Una prueba favorable no demuestra generalización ni ahorro. Realizar evaluaciones adicionales con criterios objetivos antes de delegar trabajos sensibles.
