"""Caso de uso: normalizar un lote y persistirlo.

``build_batch`` no toca la base de datos; ``persist_batch`` no interpreta
registros. Esa separación permite reutilizar la normalización en tests, en la
web y en el agente sin efectos secundarios.
"""

from __future__ import annotations

import hashlib
import json
import sqlite3
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from decimal import Decimal
from typing import Any

from transacore.config import NormalizationConfig
from transacore.metrics import calculate_metrics
from transacore.models import (
    Metrics,
    NormalizedTransaction,
    ProcessingRun,
    RejectedRecord,
)
from transacore.storage import Storage
from transacore.validation import validate_and_normalize_record


class ProcessingError(ValueError):
    """Fallo de archivo que impide completar una ejecución."""


@dataclass(frozen=True)
class NormalizedBatch:
    """Resultado de normalizar un archivo, todavía sin guardar."""

    run: ProcessingRun
    accepted: list[NormalizedTransaction]
    rejected: list[RejectedRecord]
    metrics: Metrics


def build_batch(
    contents: str | bytes,
    file_name: str,
    config: NormalizationConfig,
) -> NormalizedBatch:
    """Interpreta y normaliza el archivo, sin escribir en almacenamiento."""
    try:
        records = json.loads(
            contents,
            parse_float=Decimal,
            parse_constant=_reject_nonfinite_number,
        )
    except (json.JSONDecodeError, UnicodeDecodeError, TypeError, ValueError) as exc:
        raise ProcessingError(f"El archivo no contiene JSON válido: {exc}") from exc
    if not isinstance(records, list):
        raise ProcessingError("La raíz del archivo JSON debe ser una lista de registros.")
    if len(records) > config.max_records:
        raise ProcessingError(
            f"El archivo contiene {len(records)} registros; el máximo permitido es "
            f"{config.max_records}."
        )

    accepted: list[NormalizedTransaction] = []
    rejected: list[RejectedRecord] = []
    for record_index, raw in enumerate(records, start=1):
        transaction, rejection = validate_and_normalize_record(
            raw, record_index, config
        )
        if transaction is not None:
            accepted.append(transaction)
        elif rejection is not None:
            rejected.append(rejection)

    run = ProcessingRun(
        created_at=datetime.now(timezone.utc),
        file_name=file_name.rsplit("/", maxsplit=1)[-1].rsplit("\\", maxsplit=1)[-1],
        total_count=len(records),
        valid_count=len(accepted),
        rejected_count=len(rejected),
        config_digest=_config_digest(config),
    )
    return NormalizedBatch(
        run=run,
        accepted=accepted,
        rejected=rejected,
        metrics=calculate_metrics(accepted),
    )


def persist_batch(batch: NormalizedBatch, storage: Storage) -> int:
    """Guarda un lote ya normalizado y devuelve el id de la corrida."""
    try:
        return storage.save_processing(
            batch.run, batch.accepted, batch.rejected, batch.metrics
        )
    except (sqlite3.Error, OSError, ValueError) as exc:
        raise ProcessingError(f"No se pudo guardar el procesamiento: {exc}") from exc


def _reject_nonfinite_number(value: str) -> Any:
    raise ValueError(f"El número JSON {value} no es finito.")


def _config_digest(config: NormalizationConfig) -> str:
    data = asdict(config)
    data["currencies"]["supported"] = sorted(data["currencies"]["supported"])
    encoded = json.dumps(data, sort_keys=True, ensure_ascii=False, default=str)
    return hashlib.sha256(encoded.encode("utf-8")).hexdigest()
