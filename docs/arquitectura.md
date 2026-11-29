# Arquitectura de agentes y skills

## Capas

```
                 config/agents.json          config/normalization.json
                        |                              |
                 agent.loader                   transacore.config
                        |                              |
  petición --> agent.orchestrator --> agent.registry --+--> skills/*/handler.py
                        |                              |         |
                        |                              |    transacore.models
                        +--> agent.llm (Mock / API) ---+
                        |
                    CLI o web
```

- **Dominio** (`transacore/`): normaliza, valida, mide y persiste. No conoce la
  existencia de agentes.
- **Aplicación** (`transacore/application/`): casos de uso. `build_batch` no
  escribe; `persist_batch` no interpreta registros.
- **Agente** (`agent/`): contrato de skill, registro, carga de configuración,
  clientes LLM y orquestación. No conoce FastAPI.
- **Skills** (`skills/`): capacidades concretas sobre diccionarios. No conocen
  la base de datos ni la web.
- **Interfaces**: `transacore/web/app.py` y `agent/cli.py` solo adaptan.

## Flujo de una consulta

1. `load_agents` lee `config/agents.json` y valida tono, prompt y skills.
2. `build_registry` recorre `src/skills/*/SKILL.md` e importa cada `handler.py`.
3. El CLI carga una corrida desde SQLite y arma un contexto plano:
   `run`, `metrics`, `rejections` y `config`.
4. `Orchestrator` ejecuta, en orden, las skills del agente cuyas entradas
   obligatorias estén presentes. Si falta una, la omite y lo informa.
5. Con la evidencia construye un prompt con secciones estables y llama al LLM.
6. Devuelve `AgentResponse`: respuesta, skills usadas, omitidas y prompt.

## Añadir una skill (3 pasos)

1. Crear `src/skills/mi_skill/` con `__init__.py`.
2. Crear `SKILL.md`:

   ```
   ---
   name: mi_skill
   description: Qué hace, en una frase.
   requires: run
   ---
   ```

3. Crear `handler.py`:

   ```python
   from agent.skill import SkillResult

   def handle(context):
       return SkillResult("texto para el agente", {"dato": 1})
   ```

La skill se descubre sola. Para usarla, añádela a `skills` del agente en
`config/agents.json`. No hay que editar imports ni el registro.

## Añadir un agente (solo configuración)

```json
{
  "soporte": {
    "description": "Ayuda a interpretar un rechazo puntual.",
    "tone": "paciente",
    "system_prompt": "Responde en español y cita el código de rechazo.",
    "skills": ["explicar_rechazo"]
  }
}
```

Después: `python -m agent --agente soporte --run 3`.

Inserta el objeto `soporte` dentro de `agents` en el archivo existente.

## Proveedores LLM

El valor por defecto es `mock`: devuelve el borrador que arma el orquestador,
sin red ni claves. Para conectar una API compatible con chat completions:

```json
"llm": {
  "provider": "openai-compatible",
  "model": "qwen2.5:7b",
  "base_url": "http://localhost:11434/v1",
  "api_key_env": "OPENAI_API_KEY"
}
```

La clave se lee del entorno; nunca se guarda en el repositorio. La
implementación usa solo `urllib`.

Para un servidor local que no requiere autenticación, este cliente acepta una
clave de relleno: `export OPENAI_API_KEY=local`. El modelo indicado debe estar
instalado y el servidor debe ofrecer `/v1/chat/completions`. Para un servicio
remoto, configura su URL, modelo y clave reales. El adaptador se ha probado con
HTTP simulado; no se ha verificado aquí una inferencia real.

## Decisiones de diseño

- **Configuración declarativa**: el comportamiento del agente (tono, prompt,
  skills) vive en JSON, no en `if` dentro del código.
- **Contrato pequeño**: `Skill.run` valida entradas y el tipo de salida. Una
  skill que lanza `SkillError` se omite y se reporta. Los errores inesperados de
  programación se propagan para poder diagnosticarlos.
- **Skills puras**: reciben diccionarios; se pueden probar sin SQLite ni HTTP.
- **Compatibilidad**: `process_json` conserva su firma y delega en la capa de
  aplicación; la web existente no cambió de contrato.
- **Sin dependencias nuevas**: descubrimiento con `importlib.resources`, LLM
  con `urllib`.

## Límites conocidos

- `MockLLM` no razona: repite el borrador. Sirve para probar el flujo.
- La selección de skills es determinista (todas las del agente con datos
  disponibles). Un LLM real podría elegir un subconjunto.
- La CLI analiza corridas ya guardadas; no normaliza archivos nuevos.
