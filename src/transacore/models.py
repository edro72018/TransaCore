from dataclasses import dataclass, field
from datetime import datetime
from decimal import Decimal
from typing import Any


@dataclass(frozen=True)
class AmountRules:
    decimal_separator: str
    thousands_separator: str | None


@dataclass(frozen=True)
class SourceConfig:
    name: str
    match_field: str
    match_value: Any
    amount_field: str
    currency_field: str
    status_field: str
    date_field: str
    source_id_field: str | None
    amount_rules: AmountRules
    status_map: dict[str, str]
    date_formats: tuple[str, ...]
    timezone: str


@dataclass(frozen=True)
class CurrencyConfig:
    supported: frozenset[str]
    aliases: dict[str, str]


@dataclass(frozen=True)
class NormalizationConfig:
    max_records: int
    canonical_statuses: tuple[str, ...]
    currencies: CurrencyConfig
    sources: tuple[SourceConfig, ...]


@dataclass(frozen=True)
class NormalizedTransaction:
    record_index: int
    source: str
    source_id: str | None
    amount: Decimal
    currency: str
    status: str
    occurred_at: datetime
    raw: dict[str, Any]


@dataclass(frozen=True)
class RejectedRecord:
    record_index: int
    source: str | None
    raw: Any
    reasons: list["RejectionReason"]


@dataclass(frozen=True)
class RejectionReason:
    code: str
    message: str


@dataclass(frozen=True)
class ProcessingRun:
    created_at: datetime
    file_name: str
    total_count: int
    valid_count: int
    rejected_count: int
    config_digest: str


@dataclass(frozen=True)
class Metrics:
    status_counts: dict[str, int] = field(default_factory=dict)
    currency_totals: dict[str, Decimal] = field(default_factory=dict)


@dataclass(frozen=True)
class TransactionFilters:
    status: str | None = None
    currency: str | None = None
    source: str | None = None
    start_date: str | None = None
    end_date: str | None = None
