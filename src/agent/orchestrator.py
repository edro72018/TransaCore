"""Orquestador: ejecuta las skills del agente y compone la respuesta final."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

from agent.llm import LLMClient
from agent.loader import Agent
from agent.registry import SkillRegistry
from agent.skill import SkillError


class OrchestrationError(ValueError):
    """El agente o su configuración no se puede ejecutar."""


class UnknownSkillError(OrchestrationError):
    """El agente declara una skill que el registro no contiene."""


@dataclass(frozen=True)
class SkillExecution:
    name: str
    description: str
    text: str
    data: dict[str, Any]


@dataclass(frozen=True)
class SkippedSkill:
    name: str
    reason: str


@dataclass(frozen=True)
class AgentResponse:
    agent: str
    request: str
    answer: str
    executions: tuple[SkillExecution, ...]
    skipped: tuple[SkippedSkill, ...]
    prompt: str

    @property
    def skills_used(self) -> tuple[str, ...]:
        return tuple(execution.name for execution in self.executions)


class Orchestrator:
    """Aplica el comportamiento declarado de un agente sobre un contexto."""

    def __init__(
        self,
        agent: Agent,
        registry: SkillRegistry,
        llm: LLMClient,
    ) -> None:
        unknown = [name for name in agent.skills if name not in registry]
        if unknown:
            raise UnknownSkillError(
                f"El agente '{agent.name}' declara skills no registradas: "
                + ", ".join(unknown)
            )
        self._agent = agent
        self._registry = registry
        self._llm = llm

    @property
    def agent(self) -> Agent:
        return self._agent

    def run(
        self,
        request: str,
        context: Mapping[str, Any] | None = None,
    ) -> AgentResponse:
        if not isinstance(request, str) or not request.strip():
            raise OrchestrationError("La petición al agente no puede estar vacía.")
        data = dict(context or {})

        executions: list[SkillExecution] = []
        skipped: list[SkippedSkill] = []
        for name in self._agent.skills:
            skill = self._registry.get(name)
            missing = [key for key in skill.requires if key not in data]
            if missing:
                skipped.append(
                    SkippedSkill(name, f"faltan datos: {', '.join(missing)}")
                )
                continue
            try:
                result = skill.run(data)
            except SkillError as exc:
                skipped.append(SkippedSkill(name, f"error controlado: {exc}"))
                continue
            executions.append(
                SkillExecution(
                    name=skill.name,
                    description=skill.description,
                    text=result.text,
                    data=result.data,
                )
            )

        prompt = self._build_prompt(request, executions)
        answer = self._llm.complete(prompt, system=self._agent.system_prompt).strip()
        if not answer:
            raise OrchestrationError("El modelo devolvió una respuesta vacía.")
        return AgentResponse(
            agent=self._agent.name,
            request=request,
            answer=answer,
            executions=tuple(executions),
            skipped=tuple(skipped),
            prompt=prompt,
        )

    def _build_prompt(
        self,
        request: str,
        executions: list[SkillExecution],
    ) -> str:
        lines = [
            f"### Agente: {self._agent.name}",
            self._agent.description,
            f"Tono solicitado: {self._agent.tone}.",
            "",
            "### Skills disponibles",
        ]
        for name in self._agent.skills:
            skill = self._registry.get(name)
            lines.append(f"- {skill.name}: {skill.description}")

        lines.extend(["", "### Evidencia de las skills"])
        if executions:
            for execution in executions:
                lines.extend([f"#### {execution.name}", execution.text])
        else:
            lines.append("No hubo skills aplicables con el contexto disponible.")

        draft = "\n".join(
            f"#### {execution.name}\n{execution.text}" for execution in executions
        ) or "No hubo evidencia suficiente para responder."

        lines.extend(
            [
                "",
                "### Borrador de respuesta",
                draft,
                "",
                "### Petición",
                request.strip(),
            ]
        )
        return "\n".join(lines)
