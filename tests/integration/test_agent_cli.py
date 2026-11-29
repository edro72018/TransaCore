import json
from pathlib import Path

from agent.cli import main
from transacore.processing import process_json
from transacore.storage import Storage


ROOT = Path(__file__).parents[2]
AGENTS_CONFIG = ROOT / "config/agents.json"


def _record(**overrides):
    record = {
        "source": "alpha",
        "amount": "10.00",
        "currency": "USD",
        "status": "complete",
        "date": "2026-01-02",
    }
    record.update(overrides)
    return record


def _prepare_run(tmp_path, config_path, normalization_config, records=None):
    database = tmp_path / "agent.sqlite3"
    storage = Storage(database)
    storage.initialize()
    process_json(
        json.dumps(records if records is not None else [_record()]),
        "lote.json",
        normalization_config,
        storage,
    )
    return database


def _arguments(database, config_path, *extra):
    return [
        "--db",
        str(database),
        "--config",
        str(config_path),
        "--config-agentes",
        str(AGENTS_CONFIG),
        *extra,
    ]


def test_cli_analiza_la_ultima_corrida(
    tmp_path, config_path, normalization_config, capsys
):
    database = _prepare_run(tmp_path, config_path, normalization_config)

    code = main(_arguments(database, config_path))

    output = capsys.readouterr().out
    assert code == 0
    assert "Agente: analista" in output
    assert "Skills ejecutadas: resumir_corrida, explicar_rechazo" in output
    assert "1 registros: 1 válidos y 0 rechazados" in output


def test_cli_emite_json_con_evidencia(
    tmp_path, config_path, normalization_config, capsys
):
    database = _prepare_run(tmp_path, config_path, normalization_config)

    code = main(_arguments(database, config_path, "--json"))

    payload = json.loads(capsys.readouterr().out)
    assert code == 0
    assert payload["agent"] == "analista"
    assert payload["llm"]["provider"] == "mock"
    assert payload["evidence"][0]["name"] == "resumir_corrida"


def test_cli_auditor_usa_skills_de_diagnostico(
    tmp_path, config_path, normalization_config, capsys
):
    records = [_record(currency="XXX", status="failed")]
    database = _prepare_run(tmp_path, config_path, normalization_config, records)

    code = main(_arguments(database, config_path, "--agente", "auditor", "--json"))

    payload = json.loads(capsys.readouterr().out)
    assert code == 0
    assert payload["agent"] == "auditor"
    assert "detectar_patrones" in payload["skills_used"]
    assert "sugerir_configuracion" in payload["skills_used"]
    assert "currency_invalid" in payload["answer"]


def test_cli_sin_corridas_devuelve_error(tmp_path, config_path, capsys):
    database = tmp_path / "empty.sqlite3"
    Storage(database).initialize()

    code = main(_arguments(database, config_path))
    error = capsys.readouterr().err

    assert code == 2
    assert "No hay corridas guardadas" in error


def test_cli_reports_missing_run(tmp_path, config_path, normalization_config, capsys):
    database = _prepare_run(tmp_path, config_path, normalization_config)

    code = main(_arguments(database, config_path, "--run", "999"))

    assert code == 2
    assert "No existe la corrida #999" in capsys.readouterr().err


def test_cli_reports_invalid_database(tmp_path, config_path, capsys):
    database = tmp_path / "invalid.sqlite3"
    database.write_text("not a database", encoding="utf-8")

    code = main(_arguments(database, config_path))

    assert code == 2
    assert "Error:" in capsys.readouterr().err
