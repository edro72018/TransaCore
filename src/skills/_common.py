"""Utilidades compartidas por las skills (no es una skill en sí)."""

from __future__ import annotations

from collections import Counter
from collections.abc import Iterable, Mapping
from typing import Any


def reason_counts(rejections: Iterable[Mapping[str, Any]] | None) -> Counter[str]:
    counts: Counter[str] = Counter()
    for record in rejections or ():
        if not isinstance(record, Mapping):
            continue
        for reason in record.get("reasons") or ():
            if isinstance(reason, Mapping):
                code = reason.get("code")
                if isinstance(code, str) and code:
                    counts[code] += 1
    return counts


def source_counts(rejections: Iterable[Mapping[str, Any]] | None) -> Counter[str]:
    counts: Counter[str] = Counter()
    for record in rejections or ():
        if not isinstance(record, Mapping):
            continue
        source = record.get("source")
        counts[str(source) if source else "desconocida"] += 1
    return counts


def percent(part: int, total: int) -> float:
    return round((part / total) * 100, 1) if total else 0.0
