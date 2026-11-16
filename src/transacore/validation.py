from datetime import datetime
from typing import Any

from transacore.models import (
    NormalizationConfig,
    NormalizedTransaction,
    RejectedRecord,
    RejectionReason,
)
from transacore.normalization import (
    NormalizationError,
    find_source,
    normalize_currency,
    normalize_status,
    parse_amount,
    parse_date,
)


class FilterValidationError(ValueError):
    """Error legible al validar filtros de consulta."""


def parse_date_range(
    start_date: str | None, end_date: str | None
) -> tuple[str | None, str | None]:
    parsed_start = _parse_filter_date(start_date, "inicial")
    parsed_end = _parse_filter_date(end_date, "final")
    if parsed_start and parsed_end and parsed_start > parsed_end:
        raise FilterValidationError(
            "La fecha inicial no puede ser posterior a la fecha final."
        )
    return (
        parsed_start.isoformat() if parsed_start else None,
        parsed_end.isoformat() if parsed_end else None,
    )


def _parse_filter_date(value: str | None, label: str):
    if value is None or value == "":
        return None
    try:
        parsed = datetime.strptime(value, "%Y-%m-%d").date()
    except ValueError as exc:
        raise FilterValidationError(
            f"La fecha {label} debe tener el formato AAAA-MM-DD y ser válida."
        ) from exc
    if parsed.isoformat() != value:
        raise FilterValidationError(
            f"La fecha {label} debe tener el formato AAAA-MM-DD."
        )
    return parsed


def validate_and_normalize_record(
    raw: Any, record_index: int, config: NormalizationConfig
) -> tuple[NormalizedTransaction | None, RejectedRecord | None]:
    if not isinstance(raw, dict):
        return None, RejectedRecord(
            record_index=record_index,
            source=None,
            raw=raw,
            reasons=[
                RejectionReason(
                    code="record_not_object",
                    message="El registro debe ser un objeto JSON.",
                )
            ],
        )

    source = find_source(raw, config)
    if source is None:
        return None, RejectedRecord(
            record_index=record_index,
            source=None,
            raw=raw,
            reasons=[
                RejectionReason(
                    code="source_unknown",
                    message="No se reconoce la fuente del registro.",
                )
            ],
        )

    reasons: list[RejectionReason] = []
    normalized_values = {}
    fields = (
        ("amount", source.amount_field, "monto", lambda value: parse_amount(value, source.amount_rules)),
        (
            "currency",
            source.currency_field,
            "moneda",
            lambda value: normalize_currency(value, config.currencies),
        ),
        ("status", source.status_field, "estado", lambda value: normalize_status(value, source)),
        ("date", source.date_field, "fecha", lambda value: parse_date(value, source)),
    )
    for key, field_name, label, normalize in fields:
        value = raw.get(field_name)
        if value is None or (isinstance(value, str) and not value.strip()):
            reasons.append(
                RejectionReason(
                    code=f"{key}_missing",
                    message=f"Falta el {label} obligatorio ('{field_name}').",
                )
            )
            continue
        try:
            normalized_values[key] = normalize(value)
        except NormalizationError as exc:
            adjective = "inválida" if label in ("moneda", "fecha") else "inválido"
            reasons.append(
                RejectionReason(
                    code=f"{key}_invalid",
                    message=f"{label.capitalize()} {adjective}: {exc}",
                )
            )

    if reasons:
        return None, RejectedRecord(
            record_index=record_index,
            source=source.name,
            raw=raw,
            reasons=reasons,
        )

    source_id = (
        raw.get(source.source_id_field)
        if source.source_id_field is not None
        else None
    )
    if source_id is not None and not isinstance(source_id, str):
        source_id = str(source_id)
    return (
        NormalizedTransaction(
            record_index=record_index,
            source=source.name,
            source_id=source_id,
            amount=normalized_values["amount"],
            currency=normalized_values["currency"],
            status=normalized_values["status"],
            occurred_at=normalized_values["date"],
            raw=raw,
        ),
        None,
    )
