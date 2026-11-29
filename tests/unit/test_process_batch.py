import json

import pytest

from transacore.application.process_batch import (
    ProcessingError,
    build_batch,
    persist_batch,
)
from transacore.storage import Storage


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


def test_build_batch_normalizes_without_touching_storage(normalization_config):
    batch = build_batch(
        json.dumps([_record(), _record(currency="XXX")]),
        "lote.json",
        normalization_config,
    )

    assert batch.run.total_count == 2
    assert batch.run.valid_count == 1
    assert batch.run.rejected_count == 1
    assert batch.accepted[0].currency == "USD"
    assert batch.rejected[0].reasons[0].code == "currency_invalid"
    assert batch.metrics.status_counts == {"exitosa": 1}


def test_build_batch_rejects_invalid_json_and_oversized_files(normalization_config):
    with pytest.raises(ProcessingError, match="JSON válido"):
        build_batch("{", "roto.json", normalization_config)

    with pytest.raises(ProcessingError, match="máximo permitido"):
        build_batch(
            json.dumps([_record()] * (normalization_config.max_records + 1)),
            "grande.json",
            normalization_config,
        )


def test_persist_batch_saves_a_prebuilt_batch(tmp_path, normalization_config):
    batch = build_batch(json.dumps([_record()]), "lote.json", normalization_config)
    storage = Storage(tmp_path / "test.sqlite3")
    storage.initialize()

    run_id = persist_batch(batch, storage)

    assert storage.get_run(run_id)["valid_count"] == 1
