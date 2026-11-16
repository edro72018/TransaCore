import json

import pytest

from transacore.config import ConfigurationError, load_config


VALID_CONFIG = {
    "max_records": 1000,
    "canonical_statuses": ["pendiente", "exitosa", "fallida", "cancelada"],
    "currencies": {
        "supported": ["USD"],
        "aliases": {"usd": "USD", "$": "USD"},
    },
    "sources": [
        {
            "name": "alpha",
            "match": {"field": "source", "value": "alpha"},
            "fields": {
                "amount": "amount",
                "currency": "currency",
                "status": "status",
                "date": "date",
                "source_id": "id",
            },
            "amount": {"decimal_separator": ".", "thousands_separator": ","},
            "status_map": {"complete": "exitosa"},
            "date_formats": ["%Y-%m-%d"],
            "timezone": "UTC",
        }
    ],
}


def test_load_config_parses_valid_rules(tmp_path):
    path = tmp_path / "normalization.json"
    path.write_text(json.dumps(VALID_CONFIG), encoding="utf-8")

    config = load_config(path)

    assert config.max_records == 1000
    assert config.canonical_statuses == ("pendiente", "exitosa", "fallida", "cancelada")
    assert config.currencies.aliases["$"] == "USD"
    assert config.sources[0].name == "alpha"


@pytest.mark.parametrize(
    ("filename", "contents", "message"),
    [
        ("bad.json", "{", "JSON"),
        ("bad.json", json.dumps({**VALID_CONFIG, "max_records": 0}), "max_records"),
        (
            "bad.json",
            json.dumps(
                {
                    **VALID_CONFIG,
                    "sources": [
                        {**VALID_CONFIG["sources"][0], "timezone": "No/Such_Zone"}
                    ],
                }
            ),
            "timezone",
        ),
    ],
)
def test_load_config_reports_invalid_rules_with_context(
    tmp_path, filename, contents, message
):
    path = tmp_path / filename
    path.write_text(contents, encoding="utf-8")

    with pytest.raises(ConfigurationError, match=message):
        load_config(path)


def test_load_config_reports_missing_file(tmp_path):
    with pytest.raises(ConfigurationError, match="No existe"):
        load_config(tmp_path / "missing.json")
