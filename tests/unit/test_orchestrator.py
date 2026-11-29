import pytest

from agent.loader import Agent
from agent.llm import MockLLM
from agent.orchestrator import OrchestrationError, Orchestrator, UnknownSkillError
from agent.registry import SkillRegistry
from agent.skill import Skill, SkillInputError, SkillResult


def _agent(skills):
    return Agent(
        name="demo",
        description="Agente de prueba.",
        system_prompt="Responde con evidencia.",
        tone="neutral",
        skills=tuple(skills),
    )


def _registry():
    return SkillRegistry(
        [
            Skill(
                "eco",
                "Devuelve el valor recibido.",
                lambda context: SkillResult(f"eco: {context['valor']}", {"valor": context["valor"]}),
                requires=("valor",),
            ),
            Skill(
                "corrida",
                "Resume una corrida.",
                lambda context: SkillResult("corrida resumida"),
                requires=("run",),
            ),
        ]
    )


def test_orchestrator_executes_agent_skills_and_returns_answer():
    orchestrator = Orchestrator(_agent(["eco"]), _registry(), MockLLM())

    response = orchestrator.run("¿Qué hay?", {"valor": "hola"})

    assert response.answer == "#### eco\neco: hola"
    assert response.skills_used == ("eco",)
    assert response.executions[0].data == {"valor": "hola"}
    assert "¿Qué hay?" in response.prompt
    assert "Responde con evidencia." == orchestrator.agent.system_prompt


def test_orchestrator_skips_skills_with_missing_context():
    orchestrator = Orchestrator(_agent(["eco", "corrida"]), _registry(), MockLLM())

    response = orchestrator.run("Analiza", {"valor": "hola"})

    assert response.skills_used == ("eco",)
    assert [item.name for item in response.skipped] == ["corrida"]
    assert "faltan datos: run" in response.skipped[0].reason


def test_orchestrator_skips_skill_errors_without_losing_the_run():
    def broken(context):
        raise SkillInputError("dato corrupto")

    registry = SkillRegistry([Skill("rota", "Falla.", broken)])
    orchestrator = Orchestrator(_agent(["rota"]), registry, MockLLM())

    response = orchestrator.run("Analiza")

    assert response.skills_used == ()
    assert "error controlado" in response.skipped[0].reason


def test_orchestrator_rejects_unknown_skills_and_empty_requests():
    with pytest.raises(UnknownSkillError, match="no registradas: falta"):
        Orchestrator(_agent(["falta"]), _registry(), MockLLM())

    orchestrator = Orchestrator(_agent(["eco"]), _registry(), MockLLM())
    with pytest.raises(OrchestrationError, match="vacía"):
        orchestrator.run("   ", {"valor": "x"})


def test_orchestrator_builds_evidence_and_request_markers():
    orchestrator = Orchestrator(_agent(["eco"]), _registry(), MockLLM())

    prompt = orchestrator.run("Petición final", {"valor": "x"}).prompt

    assert "### Evidencia de las skills" in prompt
    assert "### Borrador de respuesta" in prompt
    assert prompt.rstrip().endswith("Petición final")
