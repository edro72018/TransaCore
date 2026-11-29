import pytest

from agent.registry import SkillNotFoundError, SkillRegistry
from agent.skill import Skill, SkillResult


def _skill(name):
    return Skill(name, f"Descripción de {name}.", lambda context: SkillResult("ok"))


def test_registry_registers_and_returns_skills_in_order():
    first = _skill("primera")
    second = _skill("segunda")

    registry = SkillRegistry([first, second])

    assert registry.names() == ("primera", "segunda")
    assert registry.get("segunda") is second
    assert registry.select(["segunda", "primera"]) == [second, first]
    assert len(registry) == 2


def test_registry_rejects_duplicates_and_unknown_names():
    registry = SkillRegistry([_skill("demo")])

    with pytest.raises(ValueError, match="ya está registrada"):
        registry.register(_skill("demo"))

    with pytest.raises(SkillNotFoundError, match="No existe la skill 'falta'"):
        registry.get("falta")
