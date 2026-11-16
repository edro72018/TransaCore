import json
from decimal import Decimal
from pathlib import Path

import pytest

from transacore.config import load_config
from transacore.processing import ProcessingError, process_json
from transacore.storage import Storage


def _record(record_id="one"):
    return {
        "source": "alpha",
        "amount": "10.00",
        "currency": "USD",
        "status": "complete",
        "date": "2026-01-02",
        "id": record_id,
    }


def test_processing_counts_duplicate_occurrences_independently(
    tmp_path, normalization_config
):
    storage = Storage(tmp_path / "test.sqlite3")
    storage.initialize()

    run_id = process_json(
        json.dumps([_record(), _record()]),
        "dupes.json",
        normalization_config,
        storage,
    )

    with storage.connection() as connection:
        run = connection.execute(
            "SELECT total_count, valid_count, rejected_count FROM processing_runs WHERE id = ?",
            (run_id,),
        ).fetchone()
        indices = connection.execute(
            "SELECT record_index FROM transactions WHERE run_id = ? ORDER BY record_index",
            (run_id,),
        ).fetchall()
    assert tuple(run) == (2, 2, 0)
    assert [row["record_index"] for row in indices] == [1, 2]


def test_processing_accepts_exactly_one_thousand_records(
    tmp_path, normalization_config
):
    storage = Storage(tmp_path / "test.sqlite3")
    storage.initialize()

    run_id = process_json(
        json.dumps([_record(str(index)) for index in range(1000)]),
        "limit.json",
        normalization_config,
        storage,
    )

    run = storage.get_run(run_id)
    assert run["total_count"] == 1000
    assert run["valid_count"] == 1000
    assert run["rejected_count"] == 0


@pytest.mark.parametrize(
    "contents",
    [
        "{",
        json.dumps({"source": "alpha"}),
        json.dumps([_record()] * 1001),
    ],
)
def test_invalid_or_over_limit_files_do_not_save_runs(
    tmp_path, normalization_config, contents
):
    storage = Storage(tmp_path / "test.sqlite3")
    storage.initialize()

    with pytest.raises(ProcessingError):
        process_json(contents, "bad.json", normalization_config, storage)

    with storage.connection() as connection:
        assert connection.execute("SELECT COUNT(*) FROM processing_runs").fetchone()[0] == 0


def test_processing_counts_non_object_records_as_rejections(
    tmp_path, normalization_config
):
    storage = Storage(tmp_path / "test.sqlite3")
    storage.initialize()

    run_id = process_json(
        json.dumps([_record(), "bad record"]),
        "mixed.json",
        normalization_config,
        storage,
    )

    with storage.connection() as connection:
        counts = connection.execute(
            "SELECT total_count, valid_count, rejected_count FROM processing_runs WHERE id = ?",
            (run_id,),
        ).fetchone()
        rejected = connection.execute(
            "SELECT raw_json, reasons_json FROM rejected_records WHERE run_id = ?",
            (run_id,),
        ).fetchone()
    assert tuple(counts) == (2, 1, 1)
    assert json.loads(rejected["raw_json"]) == "bad record"
    assert json.loads(rejected["reasons_json"]) == [
        {"code": "record_not_object", "message": "El registro debe ser un objeto JSON."}
    ]


def test_sample_file_matches_expected_valid_rejected_and_currency_totals(tmp_path):
    root = Path(__file__).parents[2]
    config = load_config(root / "config/normalization.json")
    storage = Storage(tmp_path / "test.sqlite3")
    storage.initialize()
    contents = (root / "data/samples/transacciones_ejemplo.json").read_bytes()

    run_id = process_json(contents, "transacciones_ejemplo.json", config, storage)

    run = storage.get_run(run_id)
    metrics = storage.get_metrics(run_id)
    assert (run["total_count"], run["valid_count"], run["rejected_count"]) == (10, 3, 7)
    assert metrics.status_counts == {"exitosa": 3}
    assert metrics.currency_totals == {
        "EUR": Decimal("-1234.50"),
        "USD": Decimal("2501.50"),
    }


def test_numeric_json_amount_and_original_value_keep_decimal_precision(
    tmp_path, normalization_config
):
    storage = Storage(tmp_path / "test.sqlite3")
    storage.initialize()
    contents = (
        '[{"source":"alpha","amount":0.1234567890123456789,'
        '"currency":"USD","status":"complete","date":"2026-01-02"}]'
    )

    run_id = process_json(contents, "numeric.json", normalization_config, storage)

    with storage.connection() as connection:
        row = connection.execute(
            "SELECT amount, raw_json FROM transactions WHERE run_id = ?", (run_id,)
        ).fetchone()
    raw = json.loads(row["raw_json"], parse_float=Decimal)
    assert Decimal(row["amount"]) == Decimal("0.1234567890123456789")
    assert raw["amount"] == Decimal("0.1234567890123456789")
