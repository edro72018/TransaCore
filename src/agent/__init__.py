"""Capa de agentes: contrato de skills, registro, carga y orquestación."""

from agent.loader import Agent, AgentCatalog, AgentConfigError, load_agents, parse_agents
from agent.llm import LLMClient, LLMError, MockLLM, OpenAICompatibleLLM, build_llm
from agent.orchestrator import (
    AgentResponse,
    OrchestrationError,
    Orchestrator,
    SkillExecution,
    SkippedSkill,
    UnknownSkillError,
)
from agent.registry import SkillNotFoundError, SkillRegistry
from agent.skill import Skill, SkillError, SkillInputError, SkillResult

__all__ = [
    "Agent",
    "AgentCatalog",
    "AgentConfigError",
    "AgentResponse",
    "LLMClient",
    "LLMError",
    "MockLLM",
    "OpenAICompatibleLLM",
    "OrchestrationError",
    "Orchestrator",
    "Skill",
    "SkillError",
    "SkillExecution",
    "SkillInputError",
    "SkillNotFoundError",
    "SkillRegistry",
    "SkillResult",
    "SkippedSkill",
    "UnknownSkillError",
    "build_llm",
    "load_agents",
    "parse_agents",
]
