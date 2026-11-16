import json

import pytest

from transacore.config import load_config


CONFIG_DATA = {
    "max_records": 1000,
    "canonical_statuses": ["pendiente", "exitosa", "fallida", "cancelada"],
    "currencies": {
        "supported": ["EUR", "USD"],
        "aliases": {"eur": "EUR", "€": "EUR", "usd": "USD", "$": "USD"},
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
            "status_map": {
                "pending": "pendiente",
                "complete": "exitosa",
                "failed": "fallida",
                "cancelled": "cancelada",
            },
            "date_formats": ["%Y-%m-%d", "%Y-%m-%dT%H:%M:%S%z"],
            "timezone": "America/Mexico_City",
        },
        {
            "name": "beta",
            "match": {"field": "source", "value": "beta"},
            "fields": {
                "amount": "importe",
                "currency": "moneda",
                "status": "estado",
                "date": "fecha",
            },
            "amount": {"decimal_separator": ",", "thousands_separator": "."},
            "status_map": {"completada": "exitosa"},
            "date_formats": ["%d/%m/%Y"],
            "timezone": "UTC",
        },
    ],
}


@pytest.fixture
def normalization_config():
    from transacore.config import _parse_config

    return _parse_config(CONFIG_DATA, "test-config.json")


@pytest.fixture
def config_path(tmp_path):
    path = tmp_path / "normalization.json"
    path.write_text(json.dumps(CONFIG_DATA), encoding="utf-8")
    return path
