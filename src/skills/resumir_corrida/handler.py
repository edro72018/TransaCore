"""Skill: resume el resultado de una corrida de normalización."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from agent.skill import SkillResult
from skills._common import percent


def handle(context: Mapping[str, Any]) -> SkillResult:
    run = context.get("run")
    if not isinstance(run, Mapping):
        return SkillResult("No se recibió una corrida para resumir.", {})

    total = _as_int(run.get("total_count"))
    valid = _as_int(run.get("valid_count"))
    rejected = _as_int(run.get("rejected_count"))
    run_id = run.get("id", "?")
    file_name = run.get("file_name") or "archivo sin nombre"
    created_at = run.get("created_at") or "fecha desconocida"

    lines = [
        f"Corrida #{run_id} ({file_name}), creada en {created_at}:",
        f"- {total} registros: {valid} válidos y {rejected} rechazados "
        f"({percent(rejected, total)}% de rechazo).",
    ]

    metrics = context.get("metrics")
    if isinstance(metrics, Mapping):
        statuses = metrics.get("status_counts") or {}
        if statuses:
            detalle = ", ".join(f"{key}: {value}" for key, value in sorted(statuses.items()))
            lines.append(f"- Estados de los válidos: {detalle}.")
        totals = metrics.get("currency_totals") or {}
        if totals:
            detalle = ", ".join(f"{key}: {value}" for key, value in sorted(totals.items()))
            lines.append(f"- Totales por moneda: {detalle}.")

    if total and rejected == 0:
        lines.append("Resultado: el lote se procesó sin rechazos.")
    elif total:
        lines.append("Resultado: hay registros que requieren revisión antes de reutilizar el lote.")

    return SkillResult(
        "\n".join(lines),
        {
            "run_id": run_id,
            "total": total,
            "valid": valid,
            "rejected": rejected,
            "rejection_rate": percent(rejected, total),
        },
    )


def _as_int(value: Any) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        return 0
    return value
