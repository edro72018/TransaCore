"""Carga declarativa de agentes desde JSON.

La configuración describe *comportamiento* (tono, prompt de sistema y skills),
nunca implementación. Añadir un agente nuevo no requiere tocar código Python.
"""

from __future__ import annotations

import json
import re
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any


_NAME_PATTERN = re.compile(r"^[a-z][a-z0-9_]*$")
_PROVIDERS = {"mock", "openai-compatible"}


class AgentConfigError(ValueError):
    """Configuración de agentes ausente, inválida o incoherente."""


@dataclass(frozen=True)
class Agent:
    name: str
    description: str
    system_prompt: str
    tone: str
    skills: tuple[str, ...]


@dataclass(frozen=True)
class AgentCatalog:
    agents: Mapping[str, Agent]
    default_agent: str
    llm: Mapping[str, Any]
    version: int = 1

    def get(self, name: str | None = None) -> Agent:
        selected = name or self.default_agent
        try:
            return self.agents[selected]
        except KeyError as exc:
            disponibles = ", ".join(sorted(self.agents))
            raise AgentConfigError(
                f"No existe el agente '{selected}'. Disponibles: {disponibles}."
            ) from exc


def load_agents(path: str | Path) -> AgentCatalog:
    config_path = Path(path)
    try:
        raw = json.loads(config_path.read_text(encoding="utf-8"))
    except FileNotFoundError as exc:
        raise AgentConfigError(
            f"No existe el archivo de agentes: {config_path}"
        ) from exc
    except OSError as exc:
        raise AgentConfigError(
            f"No se pudo leer {config_path}: {exc}"
        ) from exc
    except json.JSONDecodeError as exc:
        raise AgentConfigError(
            f"JSON inválido en {config_path}, línea {exc.lineno}, "
            f"columna {exc.colno}: {exc.msg}"
        ) from exc
    return parse_agents(raw, source=str(config_path))


def parse_agents(raw: object, source: str = "<configuración>") -> AgentCatalog:
    if not isinstance(raw, dict):
        raise AgentConfigError(f"{source} debe ser un objeto JSON.")

    version = raw.get("version", 1)
    if isinstance(version, bool) or not isinstance(version, int) or version < 1:
        raise AgentConfigError(f"{source}: version debe ser un entero positivo.")

    llm = _parse_llm(raw.get("llm"), source)

    agents_raw = raw.get("agents")
    if not isinstance(agents_raw, dict) or not agents_raw:
        raise AgentConfigError(f"{source}: agents debe ser un objeto no vacío.")

    agents: dict[str, Agent] = {}
    for name, item in agents_raw.items():
        agents[name] = _parse_agent(name, item, source)

    default_agent = raw.get("default_agent")
    if not isinstance(default_agent, str) or not default_agent.strip():
        raise AgentConfigError(f"{source}: default_agent debe ser texto no vacío.")
    if default_agent not in agents:
        raise AgentConfigError(
            f"{source}: default_agent '{default_agent}' no existe en agents."
        )

    return AgentCatalog(
        agents=agents,
        default_agent=default_agent,
        llm=llm,
        version=version,
    )


def _parse_llm(item: object, source: str) -> dict[str, Any]:
    if not isinstance(item, dict):
        raise AgentConfigError(f"{source}: llm debe ser un objeto.")
    provider = item.get("provider", "mock")
    if not isinstance(provider, str) or provider not in _PROVIDERS:
        raise AgentConfigError(
            f"{source}: llm.provider debe ser uno de {sorted(_PROVIDERS)}."
        )
    model = item.get("model", "mock-transacore")
    if not isinstance(model, str) or not model.strip():
        raise AgentConfigError(f"{source}: llm.model debe ser texto no vacío.")

    parsed: dict[str, Any] = {"provider": provider, "model": model}
    if provider == "openai-compatible":
        base_url = item.get("base_url")
        if not isinstance(base_url, str) or not base_url.startswith(("http://", "https://")):
            raise AgentConfigError(
                f"{source}: llm.base_url debe ser una URL http(s) para "
                "openai-compatible."
            )
        api_key_env = item.get("api_key_env", "OPENAI_API_KEY")
        if not isinstance(api_key_env, str) or not api_key_env.strip():
            raise AgentConfigError(
                f"{source}: llm.api_key_env debe ser un nombre de variable."
            )
        parsed["base_url"] = base_url
        parsed["api_key_env"] = api_key_env

    temperature = item.get("temperature")
    if temperature is not None:
        if (
            isinstance(temperature, bool)
            or not isinstance(temperature, (int, float))
            or not 0 <= temperature <= 2
        ):
            raise AgentConfigError(
                f"{source}: llm.temperature debe estar entre 0 y 2."
            )
        parsed["temperature"] = float(temperature)
    return parsed


def _parse_agent(name: object, item: object, source: str) -> Agent:
    if not isinstance(name, str) or not _NAME_PATTERN.fullmatch(name):
        raise AgentConfigError(
            f"{source}: el nombre de agente '{name}' debe usar minúsculas, "
            "dígitos y guiones bajos."
        )
    prefix = f"{source}: agents.{name}"
    if not isinstance(item, dict):
        raise AgentConfigError(f"{prefix} debe ser un objeto.")

    description = item.get("description")
    if not isinstance(description, str) or not description.strip():
        raise AgentConfigError(f"{prefix}.description debe ser texto no vacío.")

    system_prompt = item.get("system_prompt")
    if not isinstance(system_prompt, str) or not system_prompt.strip():
        raise AgentConfigError(f"{prefix}.system_prompt debe ser texto no vacío.")

    tone = item.get("tone", "neutral")
    if not isinstance(tone, str) or not tone.strip():
        raise AgentConfigError(f"{prefix}.tone debe ser texto no vacío.")

    skills = item.get("skills")
    if (
        not isinstance(skills, list)
        or not skills
        or any(not isinstance(skill, str) or not _NAME_PATTERN.fullmatch(skill) for skill in skills)
    ):
        raise AgentConfigError(
            f"{prefix}.skills debe ser una lista no vacía de nombres válidos."
        )
    if len(set(skills)) != len(skills):
        raise AgentConfigError(f"{prefix}.skills no puede repetir skills.")

    return Agent(
        name=name,
        description=description.strip(),
        system_prompt=system_prompt.strip(),
        tone=tone.strip(),
        skills=tuple(skills),
    )
