"""Skill: traduce códigos de rechazo a explicaciones accionables."""

from __future__ import annotations

from collections import Counter
from collections.abc import Mapping
from typing import Any

from agent.skill import SkillResult


CATALOG: dict[str, tuple[str, str]] = {
    "record_not_object": (
        "El registro no es un objeto JSON.",
        "Cada elemento de la lista debe ser un objeto con llaves.",
    ),
    "source_unknown": (
        "No se reconoce la fuente del registro.",
        "Revisa el campo de detección configurado en sources[].match.",
    ),
    "amount_missing": (
        "Falta el monto obligatorio.",
        "Confirma que el campo configurado en sources[].fields.amount existe.",
    ),
    "amount_invalid": (
        "El monto no se pudo interpretar con los separadores configurados.",
        "Revisa sources[].amount.decimal_separator y thousands_separator.",
    ),
    "currency_missing": (
        "Falta la moneda obligatoria.",
        "Confirma el campo sources[].fields.currency.",
    ),
    "currency_invalid": (
        "La moneda no está soportada o su alias no existe.",
        "Agrega el código o alias en currencies.supported y currencies.aliases.",
    ),
    "status_missing": (
        "Falta el estado obligatorio.",
        "Confirma el campo sources[].fields.status.",
    ),
    "status_invalid": (
        "El estado de origen no tiene mapeo canónico.",
        "Agrega el valor en sources[].status_map apuntando a un estado canónico.",
    ),
    "date_missing": (
        "Falta la fecha obligatoria.",
        "Confirma el campo sources[].fields.date.",
    ),
    "date_invalid": (
        "La fecha no coincide con ninguno de los formatos configurados.",
        "Revisa sources[].date_formats y la zona horaria de la fuente.",
    ),
}


def handle(context: Mapping[str, Any]) -> SkillResult:
    counts = _collect(context)
    if not counts:
        return SkillResult(
            "No se encontraron rechazos que explicar en el contexto.",
            {"total": 0, "codes": {}},
        )

    lines = [f"Se explican {sum(counts.values())} motivos de rechazo:"]
    data: dict[str, dict[str, Any]] = {}
    for code, count in counts.most_common():
        explanation, action = CATALOG.get(
            code,
            (
                f"Código no documentado: {code}.",
                "Revisa validation.py para documentar este motivo.",
            ),
        )
        lines.append(f"- {code} ({count}): {explanation} Acción: {action}")
        data[code] = {"count": count, "explanation": explanation, "action": action}

    return SkillResult(
        "\n".join(lines),
        {"total": sum(counts.values()), "codes": data},
    )


def _collect(context: Mapping[str, Any]) -> Counter[str]:
    counts: Counter[str] = Counter()
    code = context.get("code")
    if isinstance(code, str) and code:
        counts[code] += 1
    for record in context.get("rejections") or ():
        if not isinstance(record, Mapping):
            continue
        for reason in record.get("reasons") or ():
            if isinstance(reason, Mapping):
                reason_code = reason.get("code")
                if isinstance(reason_code, str) and reason_code:
                    counts[reason_code] += 1
    return counts
