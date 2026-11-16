import pytest

from transacore.validation import (
    FilterValidationError,
    parse_date_range,
    validate_and_normalize_record,
)


def test_validation_collects_all_record_errors(normalization_config):
    raw = {
        "source": "alpha",
        "amount": "not money",
        "currency": "XYZ",
        "status": "mystery",
        "date": "not a date",
    }

    transaction, rejected = validate_and_normalize_record(raw, 4, normalization_config)

    assert transaction is None
    assert rejected.record_index == 4
    assert rejected.raw == raw
    assert len(rejected.reasons) == 4
    assert {reason.code for reason in rejected.reasons} == {
        "amount_invalid",
        "currency_invalid",
        "status_invalid",
        "date_invalid",
    }
    assert any("monto" in reason.message.lower() for reason in rejected.reasons)
    assert any("moneda" in reason.message.lower() for reason in rejected.reasons)
    assert any("estado" in reason.message.lower() for reason in rejected.reasons)
    assert any("fecha" in reason.message.lower() for reason in rejected.reasons)


def test_validation_rejects_unknown_source_and_missing_fields(normalization_config):
    _, unknown = validate_and_normalize_record({"source": "other"}, 1, normalization_config)
    _, missing = validate_and_normalize_record({"source": "alpha"}, 2, normalization_config)

    assert unknown.source is None
    assert unknown.reasons[0].code == "source_unknown"
    assert len(missing.reasons) == 4


def test_validation_rejects_non_object_record_without_losing_it(normalization_config):
    raw = ["not", "an", "object"]

    transaction, rejected = validate_and_normalize_record(raw, 1, normalization_config)

    assert transaction is None
    assert rejected.raw == raw
    assert rejected.reasons[0].code == "record_not_object"


def test_date_range_accepts_inclusive_iso_days():
    assert parse_date_range("2026-01-02", "2026-01-03") == (
        "2026-01-02",
        "2026-01-03",
    )
    assert parse_date_range(None, "2026-01-03") == (None, "2026-01-03")


@pytest.mark.parametrize(
    ("start", "end"),
    [
        ("2026-1-2", None),
        ("2026-02-30", None),
        ("2026-01-04", "2026-01-03"),
    ],
)
def test_date_range_rejects_invalid_or_reversed_days(start, end):
    with pytest.raises(FilterValidationError):
        parse_date_range(start, end)
