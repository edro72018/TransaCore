from datetime import datetime, timezone
from decimal import Decimal
import sqlite3

import pytest

from transacore.models import (
    Metrics,
    NormalizedTransaction,
    ProcessingRun,
    RejectionReason,
    RejectedRecord,
)
from transacore.storage import Storage


def _transaction(record_index):
    return NormalizedTransaction(
        record_index=record_index,
        source="alpha",
        source_id=None,
        amount=Decimal("12.34"),
        currency="USD",
        status="exitosa",
        occurred_at=datetime(2026, 1, 2, tzinfo=timezone.utc),
        raw={"source": "alpha"},
    )


def _run(total=2, valid=1, rejected=1):
    return ProcessingRun(
        created_at=datetime(2026, 1, 2, tzinfo=timezone.utc),
        file_name="muestra.json",
        total_count=total,
        valid_count=valid,
        rejected_count=rejected,
        config_digest="abc123",
    )


def test_initialize_creates_tables_and_enables_foreign_keys(tmp_path):
    storage = Storage(tmp_path / "test.sqlite3")

    storage.initialize()

    with storage.connection() as connection:
        names = {
            row["name"]
            for row in connection.execute(
                "SELECT name FROM sqlite_master WHERE type = 'table'"
            )
        }
        assert {"processing_runs", "transactions", "rejected_records"} <= names
        assert connection.execute("PRAGMA foreign_keys").fetchone()[0] == 1


def test_save_processing_rolls_back_all_rows_on_constraint_failure(tmp_path):
    storage = Storage(tmp_path / "test.sqlite3")
    storage.initialize()
    accepted = [_transaction(1), _transaction(1)]
    rejected = [
        RejectedRecord(
            record_index=2,
            source=None,
            raw={"broken": True},
            reasons=[
                RejectionReason(
                    code="source_unknown",
                    message="No se reconoce la fuente del registro.",
                )
            ],
        )
    ]

    with pytest.raises(sqlite3.IntegrityError):
        storage.save_processing(_run(total=3, valid=2, rejected=1), accepted, rejected)

    with storage.connection() as connection:
        assert connection.execute("SELECT COUNT(*) FROM processing_runs").fetchone()[0] == 0
        assert connection.execute("SELECT COUNT(*) FROM transactions").fetchone()[0] == 0


def test_metrics_are_persisted_and_read_after_reopening_storage(tmp_path):
    database = tmp_path / "test.sqlite3"
    storage = Storage(database)
    storage.initialize()
    transaction = _transaction(1)
    run_id = storage.save_processing(
        _run(total=1, valid=1, rejected=0),
        [transaction],
        [],
        Metrics(
            status_counts={"exitosa": 1},
            currency_totals={"USD": Decimal("12.34")},
        ),
    )

    reopened = Storage(database)
    metrics = reopened.get_metrics(run_id)

    assert metrics.status_counts == {"exitosa": 1}
    assert metrics.currency_totals == {"USD": Decimal("12.34")}
