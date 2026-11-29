import pytest

from agent.skill import SkillError
from skills import build_registry
from skills._common import percent, reason_counts, source_counts
from skills.detectar_patrones.handler import handle as detectar
from skills.explicar_rechazo.handler import handle as explicar
from skills.resumir_corrida.handler import handle as resumir
from skills.sugerir_configuracion.handler import handle as sugerir
from skills.discovery import parse_front_matter


def _rejections():
    return [
        {
            "record_index": 1,
            "source": "alpha",
            "reasons": [{"code": "currency_invalid", "message": "Moneda no soportada."}],
        },
        {
            "record_index": 2,
            "source": "alpha",
            "reasons": [{"code": "currency_invalid", "message": "Moneda no soportada."}],
        },
        {
            "record_index": 3,
            "source": "beta",
            "reasons": [{"code": "date_invalid", "message": "Fecha no válida."}],
        },
    ]


def _run():
    return {
        "id": 7,
        "file_name": "lote.json",
        "created_at": "2026-01-02T00:00:00+00:00",
        "total_count": 10,
        "valid_count": 3,
        "rejected_count": 7,
    }


def test_discovery_finds_all_project_skills():
    registry = build_registry()

    assert set(registry.names()) == {
        "detectar_patrones",
        "explicar_rechazo",
        "resumir_corrida",
        "sugerir_configuracion",
    }
    for skill in registry.all():
        assert skill.description
        assert callable(skill.handler)


def test_explicar_rechazo_counts_codes_and_suggests_actions():
    result = explicar({"rejections": _rejections()})

    assert "currency_invalid (2)" in result.text
    assert "currencies.aliases" in result.text
    assert result.data["total"] == 3
    assert result.data["codes"]["currency_invalid"]["count"] == 2


def test_explicar_rechazo_accepts_a_single_code_and_empty_context():
    assert "amount_invalid" in explicar({"code": "amount_invalid"}).text
    assert explicar({}).data["total"] == 0


def test_resumir_corrida_uses_metrics_and_computes_rate():
    result = resumir(
        {
            "run": _run(),
            "metrics": {
                "status_counts": {"exitosa": 3},
                "currency_totals": {"EUR": "-1234.50", "USD": "2501.50"},
            },
        }
    )

    assert "70.0% de rechazo" in result.text
    assert "EUR: -1234.50" in result.text
    assert result.data == {
        "run_id": 7,
        "total": 10,
        "valid": 3,
        "rejected": 7,
        "rejection_rate": 70.0,
    }


def test_resumir_corrida_handles_an_empty_run():
    result = resumir({"run": {"total_count": 0, "valid_count": 0, "rejected_count": 0}})

    assert result.data["rejection_rate"] == 0.0


def test_detectar_patrones_reports_dominant_cause_and_sources():
    result = detectar({"rejections": _rejections()})

    assert "currency_invalid" in result.text
    assert result.data["top_code"] == "currency_invalid"
    assert result.data["sources"] == {"alpha": 2, "beta": 1}
    assert "alpha: 2" in result.text


def test_detectar_patrones_without_rejections():
    result = detectar({"rejections": []})

    assert result.data["codes"] == {}
    assert "No hay rechazos" in result.text


def test_sugerir_configuracion_maps_codes_to_config_keys():
    config = {
        "canonical_statuses": ["exitosa", "fallida"],
        "currencies": {"supported": ["USD"], "aliases": {"usd": "USD"}},
        "sources": [
            {
                "name": "alpha",
                "match": {"field": "source", "value": "alpha"},
            }
        ],
    }

    result = sugerir({"config": config, "rejections": _rejections()})

    assert "currencies.supported" in result.text
    assert "date_formats" in result.text
    assert [item["code"] for item in result.data["suggestions"]] == [
        "currency_invalid",
        "date_invalid",
    ]


def test_sugerir_configuracion_without_rejections():
    result = sugerir({"config": {}, "rejections": []})

    assert result.data["suggestions"] == []


def test_common_helpers_tolerate_malformed_entries():
    assert reason_counts([None, {"reasons": [None, {"code": ""}]}]) == {}
    assert source_counts([None, {"source": None}]) == {"desconocida": 1}
    assert percent(1, 0) == 0.0


def test_parse_front_matter_validates_structure():
    metadata = parse_front_matter("---\nname: demo\ndescription: Prueba\n---\n# Demo")

    assert metadata == {"name": "demo", "description": "Prueba"}

    with pytest.raises(SkillError, match="bloque"):
        parse_front_matter("# Sin metadatos")
    with pytest.raises(SkillError, match="no está cerrado"):
        parse_front_matter("---\nname: demo")
    with pytest.raises(SkillError, match="description"):
        parse_front_matter("---\nname: demo\n---")
