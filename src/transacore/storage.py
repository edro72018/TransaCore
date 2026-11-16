import json
import math
import sqlite3
from contextlib import contextmanager
from datetime import timezone
from decimal import Decimal
from pathlib import Path
from typing import Iterator

from transacore.models import (
    Metrics,
    NormalizedTransaction,
    ProcessingRun,
    RejectedRecord,
    TransactionFilters,
)


class Storage:
    def __init__(self, path: str | Path):
        self.path = Path(path)

    @contextmanager
    def connection(self) -> Iterator[sqlite3.Connection]:
        if str(self.path) != ":memory:":
            self.path.parent.mkdir(parents=True, exist_ok=True)
        connection = sqlite3.connect(str(self.path))
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")
        try:
            yield connection
        finally:
            connection.close()

    def initialize(self) -> None:
        schema = """
        CREATE TABLE IF NOT EXISTS processing_runs (
            id INTEGER PRIMARY KEY,
            created_at TEXT NOT NULL,
            file_name TEXT NOT NULL,
            total_count INTEGER NOT NULL CHECK (total_count >= 0),
            valid_count INTEGER NOT NULL CHECK (valid_count >= 0),
            rejected_count INTEGER NOT NULL CHECK (rejected_count >= 0),
            config_digest TEXT NOT NULL,
            CHECK (total_count = valid_count + rejected_count)
        );
        CREATE TABLE IF NOT EXISTS transactions (
            id INTEGER PRIMARY KEY,
            run_id INTEGER NOT NULL REFERENCES processing_runs(id) ON DELETE CASCADE,
            record_index INTEGER NOT NULL CHECK (record_index >= 1),
            source TEXT NOT NULL,
            source_id TEXT,
            amount TEXT NOT NULL,
            currency TEXT NOT NULL,
            status TEXT NOT NULL,
            occurred_at TEXT NOT NULL,
            raw_json TEXT NOT NULL CHECK (json_valid(raw_json)),
            UNIQUE (run_id, record_index)
        );
        CREATE TABLE IF NOT EXISTS rejected_records (
            id INTEGER PRIMARY KEY,
            run_id INTEGER NOT NULL REFERENCES processing_runs(id) ON DELETE CASCADE,
            record_index INTEGER NOT NULL CHECK (record_index >= 1),
            source TEXT,
            raw_json TEXT NOT NULL CHECK (json_valid(raw_json)),
            reasons_json TEXT NOT NULL CHECK (
                json_valid(reasons_json)
                AND json_type(reasons_json) = 'array'
                AND json_array_length(reasons_json) > 0
            ),
            UNIQUE (run_id, record_index)
        );
        CREATE TABLE IF NOT EXISTS status_metrics (
            run_id INTEGER NOT NULL REFERENCES processing_runs(id) ON DELETE CASCADE,
            status TEXT NOT NULL,
            count INTEGER NOT NULL CHECK (count >= 0),
            PRIMARY KEY (run_id, status)
        );
        CREATE TABLE IF NOT EXISTS currency_metrics (
            run_id INTEGER NOT NULL REFERENCES processing_runs(id) ON DELETE CASCADE,
            currency TEXT NOT NULL,
            total TEXT NOT NULL,
            PRIMARY KEY (run_id, currency)
        );
        """
        with self.connection() as connection:
            connection.executescript(schema)

    def list_runs(self) -> list[dict]:
        with self.connection() as connection:
            rows = connection.execute(
                "SELECT * FROM processing_runs ORDER BY created_at DESC, id DESC"
            ).fetchall()
            return [dict(row) for row in rows]

    def get_run(self, run_id: int) -> dict | None:
        with self.connection() as connection:
            row = connection.execute(
                "SELECT * FROM processing_runs WHERE id = ?", (run_id,)
            ).fetchone()
            return dict(row) if row is not None else None

    def get_metrics(self, run_id: int) -> Metrics:
        with self.connection() as connection:
            statuses = connection.execute(
                "SELECT status, count FROM status_metrics WHERE run_id = ? ORDER BY status",
                (run_id,),
            ).fetchall()
            currencies = connection.execute(
                "SELECT currency, total FROM currency_metrics WHERE run_id = ? ORDER BY currency",
                (run_id,),
            ).fetchall()
        from decimal import Decimal

        return Metrics(
            status_counts={row["status"]: row["count"] for row in statuses},
            currency_totals={
                row["currency"]: Decimal(row["total"]) for row in currencies
            },
        )

    def list_transactions(
        self, run_id: int, filters: TransactionFilters | None = None
    ) -> list[dict]:
        filters = filters or TransactionFilters()
        conditions = ["run_id = ?"]
        parameters: list[object] = [run_id]
        for column, value in (
            ("status", filters.status),
            ("currency", filters.currency),
            ("source", filters.source),
        ):
            if value:
                conditions.append(f"{column} = ?")
                parameters.append(value)
        if filters.start_date:
            conditions.append("substr(occurred_at, 1, 10) >= ?")
            parameters.append(filters.start_date)
        if filters.end_date:
            conditions.append("substr(occurred_at, 1, 10) <= ?")
            parameters.append(filters.end_date)
        query = (
            "SELECT * FROM transactions WHERE "
            + " AND ".join(conditions)
            + " ORDER BY occurred_at, record_index"
        )
        with self.connection() as connection:
            return [
                dict(row)
                for row in connection.execute(query, parameters).fetchall()
            ]

    def list_rejections(self, run_id: int) -> list[dict]:
        with self.connection() as connection:
            rows = connection.execute(
                """
                SELECT * FROM rejected_records
                WHERE run_id = ?
                ORDER BY record_index
                """,
                (run_id,),
            ).fetchall()
        result = []
        for row in rows:
            item = dict(row)
            item["reasons"] = json.loads(item.pop("reasons_json"))
            result.append(item)
        return result

    def save_processing(
        self,
        run: ProcessingRun,
        accepted: list[NormalizedTransaction],
        rejected: list[RejectedRecord],
        metrics: Metrics | None = None,
    ) -> int:
        if run.total_count != run.valid_count + run.rejected_count:
            raise ValueError("El total debe ser igual a aceptados más rechazados.")
        if run.valid_count != len(accepted) or run.rejected_count != len(rejected):
            raise ValueError("Los conteos de la ejecución no coinciden con sus registros.")

        with self.connection() as connection:
            try:
                connection.execute("BEGIN IMMEDIATE")
                cursor = connection.execute(
                    """
                    INSERT INTO processing_runs
                        (created_at, file_name, total_count, valid_count,
                         rejected_count, config_digest)
                    VALUES (?, ?, ?, ?, ?, ?)
                    """,
                    (
                        _utc_isoformat(run.created_at),
                        run.file_name,
                        run.total_count,
                        run.valid_count,
                        run.rejected_count,
                        run.config_digest,
                    ),
                )
                run_id = int(cursor.lastrowid)
                connection.executemany(
                    """
                    INSERT INTO transactions
                        (run_id, record_index, source, source_id, amount,
                         currency, status, occurred_at, raw_json)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    [
                        (
                            run_id,
                            item.record_index,
                            item.source,
                            item.source_id,
                            str(item.amount),
                            item.currency,
                            item.status,
                            _utc_isoformat(item.occurred_at),
                            _dump_json(item.raw),
                        )
                        for item in accepted
                    ],
                )
                connection.executemany(
                    """
                    INSERT INTO rejected_records
                        (run_id, record_index, source, raw_json, reasons_json)
                    VALUES (?, ?, ?, ?, ?)
                    """,
                    [
                        (
                            run_id,
                            item.record_index,
                            item.source,
                            _dump_json(item.raw),
                            json.dumps(
                                [
                                    {"code": reason.code, "message": reason.message}
                                    for reason in item.reasons
                                ],
                                ensure_ascii=False,
                            ),
                        )
                        for item in rejected
                    ],
                )
                if metrics is not None:
                    self._save_metrics(connection, run_id, metrics)
                connection.commit()
                return run_id
            finally:
                if connection.in_transaction:
                    connection.rollback()

    @staticmethod
    def _save_metrics(
        connection: sqlite3.Connection, run_id: int, metrics: Metrics
    ) -> None:
        connection.executemany(
            "INSERT INTO status_metrics (run_id, status, count) VALUES (?, ?, ?)",
            [(run_id, status, count) for status, count in metrics.status_counts.items()],
        )
        connection.executemany(
            "INSERT INTO currency_metrics (run_id, currency, total) VALUES (?, ?, ?)",
            [
                (run_id, currency, str(total))
                for currency, total in metrics.currency_totals.items()
            ],
        )


def _utc_isoformat(value):
    if value.tzinfo is None or value.utcoffset() is None:
        raise ValueError("Las fechas guardadas deben incluir zona horaria.")
    return value.astimezone(timezone.utc).isoformat()


def _dump_json(value) -> str:
    if value is None:
        return "null"
    if value is True:
        return "true"
    if value is False:
        return "false"
    if isinstance(value, str):
        return json.dumps(value, ensure_ascii=False)
    if isinstance(value, int):
        return str(value)
    if isinstance(value, float):
        if not math.isfinite(value):
            raise ValueError("El JSON de origen contiene un número no finito.")
        return json.dumps(value, allow_nan=False)
    if isinstance(value, Decimal):
        if not value.is_finite():
            raise ValueError("El JSON de origen contiene un número no finito.")
        return str(value)
    if isinstance(value, list):
        return "[" + ",".join(_dump_json(item) for item in value) + "]"
    if isinstance(value, dict):
        if any(not isinstance(key, str) for key in value):
            raise ValueError("Las claves del JSON de origen deben ser texto.")
        return "{" + ",".join(
            f"{json.dumps(key, ensure_ascii=False)}:{_dump_json(item)}"
            for key, item in value.items()
        ) + "}"
    raise ValueError(f"El valor de origen no se puede conservar como JSON: {type(value).__name__}.")
