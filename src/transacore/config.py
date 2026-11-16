import json
import re
from pathlib import Path
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from transacore.models import (
    AmountRules,
    CurrencyConfig,
    NormalizationConfig,
    SourceConfig,
)


class ConfigurationError(ValueError):
    """Error legible al leer o validar las reglas de normalización."""


_ISO_CURRENCY = re.compile(r"^[A-Z]{3}$")


def load_config(path: str | Path) -> NormalizationConfig:
    config_path = Path(path)
    try:
        raw = json.loads(config_path.read_text(encoding="utf-8"))
    except FileNotFoundError as exc:
        raise ConfigurationError(f"No existe el archivo de configuración: {config_path}") from exc
    except OSError as exc:
        raise ConfigurationError(
            f"No se pudo leer el archivo de configuración {config_path}: {exc}"
        ) from exc
    except json.JSONDecodeError as exc:
        raise ConfigurationError(
            f"JSON inválido en {config_path}, línea {exc.lineno}, columna {exc.colno}: {exc.msg}"
        ) from exc

    return _parse_config(raw, config_path)


def _parse_config(raw: object, path: Path) -> NormalizationConfig:
    if not isinstance(raw, dict):
        raise ConfigurationError(f"La configuración {path} debe ser un objeto JSON.")

    max_records = raw.get("max_records")
    if isinstance(max_records, bool) or not isinstance(max_records, int) or max_records < 1:
        raise ConfigurationError("max_records debe ser un entero positivo.")

    statuses = raw.get("canonical_statuses")
    if (
        not isinstance(statuses, list)
        or not statuses
        or any(not isinstance(status, str) or not status.strip() for status in statuses)
        or len(set(statuses)) != len(statuses)
    ):
        raise ConfigurationError("canonical_statuses debe ser una lista de estados únicos.")
    canonical_statuses = tuple(statuses)

    currency_data = raw.get("currencies")
    if not isinstance(currency_data, dict):
        raise ConfigurationError("currencies debe ser un objeto.")
    supported = currency_data.get("supported")
    aliases = currency_data.get("aliases")
    if (
        not isinstance(supported, list)
        or not supported
        or any(not isinstance(code, str) or not _ISO_CURRENCY.fullmatch(code) for code in supported)
        or len(set(supported)) != len(supported)
    ):
        raise ConfigurationError("currencies.supported debe contener códigos ISO 4217 únicos.")
    if not isinstance(aliases, dict):
        raise ConfigurationError("currencies.aliases debe ser un objeto de alias a código ISO.")
    normalized_aliases: dict[str, str] = {code.casefold(): code for code in supported}
    for alias, code in aliases.items():
        if not isinstance(alias, str) or not alias.strip() or code not in supported:
            raise ConfigurationError(
                f"Alias de moneda inválido: {alias!r} debe apuntar a una moneda soportada."
            )
        key = alias.strip().casefold()
        if key in normalized_aliases and normalized_aliases[key] != code:
            raise ConfigurationError(f"Alias de moneda ambiguo: {alias!r}.")
        normalized_aliases[key] = code

    source_data = raw.get("sources")
    if not isinstance(source_data, list) or not source_data:
        raise ConfigurationError("sources debe contener al menos una definición.")
    sources = tuple(
        _parse_source(item, index, canonical_statuses)
        for index, item in enumerate(source_data, start=1)
    )
    names = [source.name for source in sources]
    if len(set(names)) != len(names):
        raise ConfigurationError("Cada fuente debe tener un nombre único.")
    match_keys = [(source.match_field, repr(source.match_value)) for source in sources]
    if len(set(match_keys)) != len(match_keys):
        raise ConfigurationError("Hay definiciones de fuente con criterios de detección duplicados.")

    return NormalizationConfig(
        max_records=max_records,
        canonical_statuses=canonical_statuses,
        currencies=CurrencyConfig(frozenset(supported), normalized_aliases),
        sources=sources,
    )


def _parse_source(
    item: object, index: int, canonical_statuses: tuple[str, ...]
) -> SourceConfig:
    prefix = f"sources[{index}]"
    if not isinstance(item, dict):
        raise ConfigurationError(f"{prefix} debe ser un objeto.")
    name = item.get("name")
    match = item.get("match")
    fields = item.get("fields")
    amount = item.get("amount")
    status_map = item.get("status_map")
    date_formats = item.get("date_formats")
    timezone = item.get("timezone")

    if not isinstance(name, str) or not name.strip():
        raise ConfigurationError(f"{prefix}.name debe ser texto no vacío.")
    if (
        not isinstance(match, dict)
        or not isinstance(match.get("field"), str)
        or not match["field"].strip()
        or "value" not in match
    ):
        raise ConfigurationError(f"{prefix}.match requiere field y value.")
    if not isinstance(fields, dict):
        raise ConfigurationError(f"{prefix}.fields debe ser un objeto.")

    required_fields = ("amount", "currency", "status", "date")
    for key in required_fields:
        if not isinstance(fields.get(key), str) or not fields[key].strip():
            raise ConfigurationError(f"{prefix}.fields.{key} debe ser un nombre de campo.")
    source_id_field = fields.get("source_id")
    if source_id_field is not None and (
        not isinstance(source_id_field, str) or not source_id_field.strip()
    ):
        raise ConfigurationError(f"{prefix}.fields.source_id debe ser texto o null.")

    if not isinstance(amount, dict):
        raise ConfigurationError(f"{prefix}.amount debe definir separadores.")
    decimal_separator = amount.get("decimal_separator")
    thousands_separator = amount.get("thousands_separator")
    if not isinstance(decimal_separator, str) or len(decimal_separator) != 1:
        raise ConfigurationError(f"{prefix}.amount.decimal_separator debe ser un carácter.")
    if thousands_separator is not None and (
        not isinstance(thousands_separator, str) or len(thousands_separator) != 1
    ):
        raise ConfigurationError(
            f"{prefix}.amount.thousands_separator debe ser un carácter o null."
        )
    if decimal_separator == thousands_separator:
        raise ConfigurationError(f"{prefix}.amount los separadores deben ser distintos.")

    if (
        not isinstance(status_map, dict)
        or not status_map
        or any(
            not isinstance(source_status, str)
            or not source_status.strip()
            or target_status not in canonical_statuses
            for source_status, target_status in status_map.items()
        )
    ):
        raise ConfigurationError(
            f"{prefix}.status_map debe mapear estados a canonical_statuses."
        )
    if (
        not isinstance(date_formats, list)
        or not date_formats
        or any(not isinstance(date_format, str) or not date_format for date_format in date_formats)
    ):
        raise ConfigurationError(f"{prefix}.date_formats debe contener formatos no vacíos.")
    if not isinstance(timezone, str) or not timezone:
        raise ConfigurationError(f"{prefix}.timezone debe ser una zona horaria IANA.")
    try:
        ZoneInfo(timezone)
    except (ZoneInfoNotFoundError, ValueError) as exc:
        raise ConfigurationError(f"{prefix}.timezone no es una zona IANA válida: {timezone}") from exc

    return SourceConfig(
        name=name.strip(),
        match_field=match["field"],
        match_value=match["value"],
        amount_field=fields["amount"],
        currency_field=fields["currency"],
        status_field=fields["status"],
        date_field=fields["date"],
        source_id_field=source_id_field,
        amount_rules=AmountRules(decimal_separator, thousands_separator),
        status_map={key.casefold(): value for key, value in status_map.items()},
        date_formats=tuple(date_formats),
        timezone=timezone,
    )
