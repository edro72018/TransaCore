from datetime import datetime, timezone
from decimal import Decimal

from transacore.metrics import calculate_metrics
from transacore.models import NormalizedTransaction


def _transaction(amount, currency, status):
    return NormalizedTransaction(
        record_index=1,
        source="alpha",
        source_id=None,
        amount=Decimal(amount),
        currency=currency,
        status=status,
        occurred_at=datetime(2026, 1, 1, tzinfo=timezone.utc),
        raw={},
    )


def test_metrics_count_states_and_sum_exactly_by_currency():
    metrics = calculate_metrics(
        [
            _transaction("10.10", "USD", "exitosa"),
            _transaction("0.20", "USD", "exitosa"),
            _transaction("4.25", "EUR", "pendiente"),
        ]
    )

    assert metrics.status_counts == {"exitosa": 2, "pendiente": 1}
    assert metrics.currency_totals == {
        "USD": Decimal("10.30"),
        "EUR": Decimal("4.25"),
    }


def test_metrics_support_empty_processing():
    assert calculate_metrics([]).status_counts == {}
    assert calculate_metrics([]).currency_totals == {}
