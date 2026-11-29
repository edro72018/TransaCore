# Evidencia de refactorización

## Cambios implementados

| Antes | Después | Beneficio |
|---|---|---|
| `process_json` interpreta, normaliza y guarda | `build_batch` construye el lote y `persist_batch` lo guarda | Normalización reutilizable sin escribir en SQLite |
| Contexto de transacciones repetido en la web | `_transactions_context` compartido | Una sola definición de los datos de plantilla |
| Sin comportamiento de agente en ejecución | Catálogo declarativo, orquestador y cliente LLM intercambiable | Personalización mediante JSON |
| Sin capacidades de diagnóstico registrables | Cuatro skills descubiertas desde `SKILL.md` | Extensión sin modificar el orquestador |

La firma de `process_json` se conserva para mantener la compatibilidad.
Las skills existentes de Spec Kit apoyan el desarrollo; las nuevas skills
Python son capacidades ejecutadas por el agente de la aplicación.

## Demostración reproducible

1. Ejecuta `uv sync --extra dev` y `uv run pytest -q`.
2. Inicia `uv run transacore` y carga `data/samples/transacciones_ejemplo.json`.
3. Ejecuta `uv run transacore-agent --agente analista`.
4. Ejecuta `uv run transacore-agent --agente auditor --json`.
5. Compara `skills_used` y la evidencia: el analista explica motivos; el auditor
   agrupa patrones y propone revisiones de configuración.

La muestra debe conservar 10 registros, 3 aceptados y 7 rechazados, con totales
EUR -1234.50 y USD 2501.50. Las pruebas de integración verifican estos valores.

## Alcance respecto de la actividad

TransaCore no tenía un flujo LLM en la versión de partida. Esta entrega añade
esa infraestructura; no demuestra que el proyecto previo ya utilizara agentes.
El modo mock es una simulación determinista y no cuenta como inferencia real.
El adaptador HTTP tiene pruebas con respuestas simuladas; la demostración con
un proveedor real requiere configurar un modelo y ejecutar la consulta.

## Registro de uso de IA

El asistente implementó el contrato, registro, descubrimiento, configuración,
orquestador, adaptador LLM, skills, CLI, extracciones y pruebas. También redactó
la documentación. Las decisiones técnicas observables son conservar la firma
pública, separar el procesamiento de la escritura y evitar dependencias nuevas
en la capa de agentes.

## Mi reflexión sobre el proyecto

La IA es un mounstro jaja, hace un gran trabajo si aprendes a usarla correctamente.

### Qué cambió y por qué

Tomé TransaCore como base para trabajar en una refactorización. 
El proyecto ya tenía módulos separados, pero algunas funciones todavía reunían varias tareas.
Por ejemplo, `process_json` leía los datos, los normalizaba y los guardaba.

En la versión refactorizada, `build_batch` prepara el resultado y `persist_batch`
lo guarda. Esta separación permite normalizar un lote sin tener que escribirlo
en la base de datos. Para mí, este ejemplo muestra que refactorizar no consiste
solo en mover archivos: también se trata de dar una responsabilidad clara a
cada parte del programa.

### Cómo funcionan las skills y los agentes

Una skill es una capacidad específica. En este proyecto hay cuatro:

- `resumir_corrida`: presenta los conteos y totales de un procesamiento.
- `explicar_rechazo`: explica los códigos de rechazo y propone qué revisar.
- `detectar_patrones`: agrupa los motivos de rechazo y las fuentes afectadas.
- `sugerir_configuracion`: señala reglas de configuración que conviene revisar.

El orquestador coordina la ejecución de las skills habilitadas para un agente
y prepara la información que recibe el cliente LLM. No hace por sí mismo todos
los análisis: utiliza las capacidades registradas.

El analista resume y explica; el auditor también busca patrones y propone
ajustes. Puedo cambiar sus skills, instrucciones y tono en `config/agents.json`.
Así, el comportamiento se configura sin modificar la lógica de normalización.

### Qué comprobé personalmente

Cloné el repositorio y comencé creando los archivos `skill.py` y `registry.py`.
Después continué el desarrollo con ayuda del asistente de IA.

Al ejecutar los comandos desde la carpeta superior obtuve un error porque no
se encontraba `transacore-agent`. Cambié a la carpeta `TransaCore/` y pude
ejecutar ambos agentes. Esto me mostró la importancia de trabajar desde el
directorio correcto del proyecto.

En la muestra comprobé que el analista mostró 10 registros, 3 válidos y 7
rechazados. También ejecuté el auditor en formato JSON y observé las skills
utilizadas y la evidencia de cada una. Ejecuté las pruebas y todas pasaron,
aunque apareció un warning. La advertencia corresponde a una deprecación en
la integración de pruebas de Starlette con HTTPX; no fue una prueba fallida.

### Qué hizo la IA y qué limitaciones identifiqué

Utilicé la IA para apoyar la implementación, las pruebas, la documentación y
la explicación de conceptos. La mayor parte del código nuevo fue implementada
por el asistente. Mi participación incluyó preparar el repositorio, comenzar
los archivos, ejecutar el programa y las pruebas, compartir los resultados y
pedir explicaciones sobre su funcionamiento. Esta reflexión también fue
redactada con apoyo de IA.

Una distinción importante es que los datos y las skills son reales, pero el
cliente `MockLLM` simula la parte del modelo. Devuelve el informe preparado por
el programa: no interpreta una pregunta libre ni adapta la redacción al tono
solicitado. Por eso, esta ejecución comprueba la integración, pero no demuestra
una consulta a un modelo real.

Durante la revisión de los resultados, el asistente también señaló que se
anunciaba una causa dominante cuando todos los motivos tenían la misma
frecuencia. Ese caso necesita manejarse como un empate. Tener pruebas que pasan
no significa que todos los mensajes o conclusiones sean correctos.

Como siguientes mejoras, corregiría ese caso y probaría el adaptador con un LLM
real. Mi conclusión es que la IA ayuda a avanzar, pero debo entender qué hace
el sistema, comprobar sus resultados y distinguir lo implementado de lo que
todavía está simulado.
