"""Skill: detecta patrones repetidos entre los rechazos de una corrida."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from agent.skill import SkillResult
from skills._common import percent, reason_counts, source_counts


def handle(context: Mapping[str, Any]) -> SkillResult:
    rejections = context.get("rejections") or ()
    codes = reason_counts(rejections)
    sources = source_counts(rejections)
    total_records = len(list(rejections))

    if not codes:
        return SkillResult(
            "No hay rechazos: no se detectaron patrones que corregir.",
            {"total_rejections": total_records, "codes": {}, "sources": {}},
        )

    lines = [f"Patrones en {total_records} registros rechazados:"]
    top_code, top_count = codes.most_common(1)[0]
    lines.append(
        f"- Causa dominante: {top_code} con {top_count} ocurrencias "
        f"({percent(top_count, total_records)}% de los rechazos)."
    )
    detalle = ", ".join(f"{code}: {count}" for code, count in codes.most_common())
    lines.append(f"- Motivos: {detalle}.")
    if sources:
        detalle = ", ".join(f"{source}: {count}" for source, count in sources.most_common())
        lines.append(f"- Fuentes afectadas: {detalle}.")
    if len(codes) > 1:
        lines.append(
            "- Hay más de un motivo: conviene corregir primero la causa dominante "
            "y volver a cargar el lote."
        )

    return SkillResult(
        "\n".join(lines),
        {
            "total_rejections": total_records,
            "codes": dict(codes),
            "sources": dict(sources),
            "top_code": top_code,
        },
    )
