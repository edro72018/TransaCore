from collections import defaultdict
from decimal import Decimal

from transacore.models import Metrics, NormalizedTransaction


def calculate_metrics(transactions: list[NormalizedTransaction]) -> Metrics:
    status_counts: dict[str, int] = defaultdict(int)
    currency_totals: dict[str, Decimal] = defaultdict(Decimal)
    for transaction in transactions:
        status_counts[transaction.status] += 1
        currency_totals[transaction.currency] += transaction.amount
    return Metrics(dict(status_counts), dict(currency_totals))
