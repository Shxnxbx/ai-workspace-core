# Propuesta 0.11.0

Base 0.10.0. Pendiente de decisión humana. La guía global conserva las reglas existentes. Esta propuesta añade herramientas opcionales sin telemetría automática ni instalación de dependencias.

## Especialistas

El coordinador elige por necesidad. El investigador (researcher) contrasta fuentes, el implementador (implementer) cambia solo archivos autorizados y el revisor crítico (critical_reviewer) busca contraejemplos. El verificador (verifier) comprueba requisitos sobre la revisión final. Mantener contextos independientes y respetar el formato de entrega. No delegar consultas triviales. Ningún agente puede promover sus propios cambios.

Previsualizar con `python scripts/install_agent.py --profile researcher`. Elegir un perfil por invocación. Sin nombre se conserva verifier. Solo tras aprobación específica añadir `--apply`, después `--check`. Un destino diferente bloquea la escritura. La descripción de solo lectura no sustituye al sandbox. Probar en sesión nueva rol, relación padre-hijo, instrucciones y resultados antes de adoptar. Comparar contra el mismo caso sin especialista. No se afirma superioridad.

## CLI independiente de Windows

Una CLI iniciada dentro de Desktop puede fallar antes de ejecutar el comando. Desde una terminal independiente con la misma cuenta y políticas, usar un ejecutable oficial previamente verificado de la versión 0.180.0. No instalar paquetes, desactivar restricciones ni cambiar configuración para superar una prueba. Revisar la confianza del binario antes de invocarlo, pues la versión no acredita procedencia.

```powershell
python scripts/cli_check.py $rutaAbsolutaCodexExe
python scripts/cli_check.py $rutaAbsolutaCodexExe --run
```

La primera orden consulta versión. La segunda consume uso del modelo y requiere autorización. Comprueba en una sesión efímera la salida de una lectura del AGENTS.md local con sandbox de solo lectura, sin subagentes ni aprobaciones. No valida toda la instalación ni prueba la ausencia de otras herramientas. Si falla, conservar la política y diagnosticar la fase según FAILURE_RECOVERY.md.

## Medición local

El resumen del padre puede omitir el uso del hijo. Para pruebas autorizadas con registros locales de Codex 0.180.0 (rollout JSONL, no la salida de exec --json), proporcionar solo los archivos exactos de la prueba. No copiar registros al repositorio, publicar conversaciones ni buscar sesiones ajenas. Las sesiones efímeras del diagnóstico anterior no producen estos registros.

```powershell
python scripts/tree_usage.py $padre $hijo
```

Se admite un turno nuevo por hilo, raíz exec y sus hijos directos creados con spawn_agent, con ruta de tarea registrada. No usar con nietos, reanudaciones, contexto bifurcado ni formatos desconocidos. Comprobar externamente contra los eventos de ejecución los identificadores de todos los hilos y las instrucciones activas. La herramienta verifica consistencia de las trazas suministradas, no su autenticidad ni eventos ausentes de todas las fuentes. Rechaza relaciones incompletas observables y discrepancias entre incrementos y acumulados. Suma entrada y salida una vez por hilo. La caché ya forma parte de la entrada. No estima coste ni atribuye ahorro. El comparador token_usage.py sigue limitado al turno que recibe.

## Validación y reversión

Ejecutar validate.py y unittest según README. Probar casos de EVALUATION.md y verificar cobertura antes de comparar recursos. Validar rechazo de perfiles desconocidos, destinos distintos, registros repetidos, caché inválida y lecturas fallidas. Mantener 0.10.0 si falta evidencia. Descartar esta copia no cambia la instalación activa. Si se promoviera, revertir el cambio en Git y revisar por separado los perfiles instalados y la guía gestionada, sin borrar personalizaciones.
