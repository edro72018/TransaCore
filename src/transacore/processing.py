import hashlib
import json
import sqlite3
from dataclasses import asdict
from datetime import datetime, timezone
from decimal import Decimal
from typing import Any

from transacore.config import NormalizationConfig
from transacore.metrics import calculate_metrics
from transacore.models import ProcessingRun
from transacore.storage import Storage
from transacore.validation import validate_and_normalize_record


class ProcessingError(ValueError):
    """Fallo de archivo que impide completar una ejecución."""


def process_json(
    contents: str | bytes,
    file_name: str,
    config: NormalizationConfig,
    storage: Storage,
) -> int:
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

    accepted = []
    rejected = []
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
    metrics = calculate_metrics(accepted)
    try:
        return storage.save_processing(run, accepted, rejected, metrics)
    except (sqlite3.Error, OSError, ValueError) as exc:
        raise ProcessingError(f"No se pudo guardar el procesamiento: {exc}") from exc


def _reject_nonfinite_number(value: str) -> Any:
    raise ValueError(f"El número JSON {value} no es finito.")


def _config_digest(config: NormalizationConfig) -> str:
    data = asdict(config)
    data["currencies"]["supported"] = sorted(data["currencies"]["supported"])
    encoded = json.dumps(data, sort_keys=True, ensure_ascii=False, default=str)
    return hashlib.sha256(encoded.encode("utf-8")).hexdigest()
