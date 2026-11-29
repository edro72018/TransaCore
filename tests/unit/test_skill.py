import pytest

from agent.skill import Skill, SkillError, SkillInputError, SkillResult


def _handler(context):
    return SkillResult("ok", {"keys": sorted(context)})


def test_skill_runs_when_required_keys_are_present():
    skill = Skill("demo", "Una skill de prueba.", _handler, requires=("code",))

    result = skill.run({"code": "amount_invalid"})

    assert result.text == "ok"
    assert result.data == {"keys": ["code"]}


def test_skill_reports_missing_required_inputs():
    skill = Skill("demo", "Una skill de prueba.", _handler, requires=("run", "rejections"))

    with pytest.raises(SkillInputError, match="run, rejections"):
        skill.run({})


def test_skill_rejects_invalid_names_and_results():
    with pytest.raises(SkillError):
        Skill("Nombre Inválido", "desc", _handler)
    with pytest.raises(SkillError):
        Skill("demo", "   ", _handler)

    bad = Skill("demo", "desc", lambda context: "texto")

    with pytest.raises(SkillError, match="SkillResult"):
        bad.run({})


def test_skill_result_requires_text_and_dict_data():
    with pytest.raises(SkillError):
        SkillResult("   ")
    with pytest.raises(SkillError):
        SkillResult("ok", [])
