"""Skill: propone cambios concretos en ``normalization.json``."""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Mapping
from typing import Any

from agent.skill import SkillResult
from skills._common import reason_counts


def handle(context: Mapping[str, Any]) -> SkillResult:
    config = context.get("config")
    rejections = context.get("rejections") or ()
    if not isinstance(config, Mapping):
        return SkillResult("No se recibió la configuración de normalización.", {})

    counts = reason_counts(rejections)
    if not counts:
        return SkillResult(
            "No hay rechazos: no hay cambios de configuración que sugerir.",
            {"suggestions": []},
        )

    affected = _affected_sources(rejections)
    currencies = _currencies(config)
    statuses = _statuses(config)
    sources = config.get("sources") if isinstance(config.get("sources"), list) else []

    lines = ["Cambios sugeridos en config/normalization.json:"]
    suggestions: list[dict[str, Any]] = []
    for index, (code, count) in enumerate(counts.most_common(), start=1):
        action = _action_for(code, affected.get(code, set()), currencies, statuses, sources)
        origen = ", ".join(sorted(affected.get(code, set()))) or "sin fuente identificada"
        lines.append(f"{index}. {code} ({count} veces; fuentes: {origen}). {action}")
        suggestions.append(
            {
                "code": code,
                "count": count,
                "sources": sorted(affected.get(code, set())),
                "action": action,
            }
        )

    lines.append(
        "Después de cambiar la configuración, vuelve a cargar el mismo archivo "
        "para confirmar que los rechazos disminuyen."
    )
    return SkillResult("\n".join(lines), {"suggestions": suggestions})


def _affected_sources(rejections: Any) -> dict[str, set[str]]:
    result: dict[str, set[str]] = defaultdict(set)
    for record in rejections or ():
        if not isinstance(record, Mapping):
            continue
        source = str(record.get("source") or "desconocida")
        for reason in record.get("reasons") or ():
            if isinstance(reason, Mapping):
                code = reason.get("code")
                if isinstance(code, str) and code:
                    result[code].add(source)
    return result


def _currencies(config: Mapping[str, Any]) -> list[str]:
    data = config.get("currencies")
    if not isinstance(data, Mapping):
        return []
    supported = data.get("supported")
    return sorted(item for item in supported or () if isinstance(item, str))


def _statuses(config: Mapping[str, Any]) -> list[str]:
    statuses = config.get("canonical_statuses")
    return sorted(item for item in statuses or () if isinstance(item, str))


def _action_for(
    code: str,
    sources: set[str],
    currencies: list[str],
    statuses: list[str],
    sources_config: list[Any],
) -> str:
    if code == "source_unknown":
        matches = [
            f"{item.get('match', {}).get('field')}={item.get('match', {}).get('value')!r}"
            for item in sources_config
            if isinstance(item, Mapping)
        ]
        return f"Revisa sources[].match; valores esperados: {', '.join(matches) or 'sin definir'}."
    if code == "currency_invalid":
        return (
            "Agrega el código ISO o alias en currencies.supported y "
            f"currencies.aliases; soportadas: {', '.join(currencies) or 'ninguna'}."
        )
    if code == "status_invalid":
        return (
            "Agrega el estado de origen en sources[].status_map; estados canónicos: "
            f"{', '.join(statuses) or 'ninguno'}."
        )
    if code == "date_invalid":
        return "Revisa sources[].date_formats y sources[].timezone para la fuente afectada."
    if code == "amount_invalid":
        return (
            "Revisa sources[].amount.decimal_separator y thousands_separator; "
            "no pueden ser iguales."
        )
    if code.endswith("_missing"):
        field = code.removesuffix("_missing")
        return f"Verifica que sources[].fields.{field} apunte al campo correcto del origen."
    if code == "record_not_object":
        return "Corrige el archivo de entrada: cada elemento debe ser un objeto JSON."
    return "Documenta el motivo en validation.py y decide si requiere una regla nueva."
