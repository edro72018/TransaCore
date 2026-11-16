from datetime import datetime, timezone
from decimal import Decimal

import pytest

from transacore.normalization import (
    NormalizationError,
    find_source,
    normalize_currency,
    normalize_status,
    parse_amount,
    parse_date,
)


def test_parse_amount_obeys_per_source_separators(normalization_config):
    alpha, beta = normalization_config.sources

    assert parse_amount("-1,234.50", alpha.amount_rules) == Decimal("-1234.50")
    assert parse_amount("1.234,50", beta.amount_rules) == Decimal("1234.50")
    assert parse_amount("+42", alpha.amount_rules) == Decimal("42")


def test_parse_amount_rejects_malformed_or_ambiguous_values(normalization_config):
    alpha = normalization_config.sources[0]

    for value in ("1,23.45", "12,34,567.00", "1.2.3", ""):
        with pytest.raises(NormalizationError):
            parse_amount(value, alpha.amount_rules)


def test_currency_and_status_aliases_are_normalized(normalization_config):
    alpha = normalization_config.sources[0]

    assert normalize_currency(" usd ", normalization_config.currencies) == "USD"
    assert normalize_currency("€", normalization_config.currencies) == "EUR"
    assert normalize_status("COMPLETE", alpha) == "exitosa"
    with pytest.raises(NormalizationError):
        normalize_currency("XYZ", normalization_config.currencies)
    with pytest.raises(NormalizationError):
        normalize_status("unmapped", alpha)


def test_dates_support_multiple_formats_and_convert_to_utc(normalization_config):
    alpha, beta = normalization_config.sources

    assert parse_date("2026-01-02", alpha) == datetime(
        2026, 1, 2, 6, 0, tzinfo=timezone.utc
    )
    assert parse_date("2026-01-02T12:00:00+0200", alpha) == datetime(
        2026, 1, 2, 10, 0, tzinfo=timezone.utc
    )
    assert parse_date("02/01/2026", beta) == datetime(
        2026, 1, 2, tzinfo=timezone.utc
    )
    with pytest.raises(NormalizationError):
        parse_date("not-a-date", alpha)


def test_source_detection_uses_configured_match(normalization_config):
    assert find_source({"source": "beta"}, normalization_config).name == "beta"
    assert find_source({"source": "unknown"}, normalization_config) is None
