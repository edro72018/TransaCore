import json

import pytest

from agent.loader import AgentConfigError, load_agents, parse_agents


def _raw():
    return {
        "version": 1,
        "default_agent": "analista",
        "llm": {"provider": "mock", "model": "mock-1"},
        "agents": {
            "analista": {
                "description": "Explica corridas.",
                "tone": "cercano",
                "system_prompt": "Responde en español.",
                "skills": ["resumir_corrida", "explicar_rechazo"],
            }
        },
    }


def test_parse_agents_builds_catalog_and_resolves_default():
    catalog = parse_agents(_raw())

    agent = catalog.get()

    assert agent.name == "analista"
    assert agent.tone == "cercano"
    assert agent.skills == ("resumir_corrida", "explicar_rechazo")
    assert catalog.llm["provider"] == "mock"


def test_load_agents_reads_json_file(tmp_path):
    path = tmp_path / "agents.json"
    path.write_text(json.dumps(_raw()), encoding="utf-8")

    catalog = load_agents(path)

    assert catalog.default_agent == "analista"


def test_load_agents_reports_missing_and_invalid_files(tmp_path):
    with pytest.raises(AgentConfigError, match="No existe"):
        load_agents(tmp_path / "missing.json")

    path = tmp_path / "agents.json"
    path.write_text("{", encoding="utf-8")
    with pytest.raises(AgentConfigError, match="JSON inválido"):
        load_agents(path)


@pytest.mark.parametrize(
    "mutate, message",
    [
        (lambda raw: raw.update(default_agent="otro"), "no existe"),
        (lambda raw: raw["agents"]["analista"].update(skills=[]), "skills"),
        (lambda raw: raw["agents"]["analista"].update(skills=["a", "a"]), "repetir"),
        (lambda raw: raw["agents"]["analista"].update(system_prompt=""), "system_prompt"),
        (lambda raw: raw.update(llm={"provider": "otro"}), "llm.provider"),
        (lambda raw: raw.update(llm={"provider": []}), "llm.provider"),
        (
            lambda raw: raw.update(llm={"provider": "openai-compatible", "model": "m"}),
            "base_url",
        ),
    ],
)
def test_parse_agents_rejects_invalid_configuration(mutate, message):
    raw = _raw()
    mutate(raw)

    with pytest.raises(AgentConfigError, match=message):
        parse_agents(raw)


def test_catalog_get_rejects_unknown_agent():
    catalog = parse_agents(_raw())

    with pytest.raises(AgentConfigError, match="No existe el agente 'auditor'"):
        catalog.get("auditor")
