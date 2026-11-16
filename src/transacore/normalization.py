import re
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
from zoneinfo import ZoneInfo

from transacore.models import CurrencyConfig, SourceConfig, NormalizationConfig


class NormalizationError(ValueError):
    """Valor de origen que no puede normalizarse sin hacer suposiciones."""


def find_source(record: dict, config: NormalizationConfig) -> SourceConfig | None:
    for source in config.sources:
        if record.get(source.match_field) == source.match_value:
            return source
    return None


def parse_amount(value, rules) -> Decimal:
    if isinstance(value, bool) or value is None:
        raise NormalizationError("El monto no es numérico.")
    if isinstance(value, (int, float, Decimal)):
        try:
            amount = Decimal(str(value))
        except InvalidOperation as exc:
            raise NormalizationError("El monto no es numérico.") from exc
        if not amount.is_finite():
            raise NormalizationError("El monto debe ser finito.")
        return amount
    if not isinstance(value, str):
        raise NormalizationError("El monto debe ser un número o una cadena numérica.")

    text = value.strip()
    if not text:
        raise NormalizationError("El monto está vacío.")
    sign = ""
    if text[0] in "+-":
        sign, text = text[0], text[1:]
    if not text:
        raise NormalizationError("El monto no contiene dígitos.")

    decimal_separator = rules.decimal_separator
    if text.count(decimal_separator) > 1:
        raise NormalizationError("El monto contiene separadores decimales repetidos.")
    if decimal_separator in text:
        integer_part, fractional_part = text.split(decimal_separator, maxsplit=1)
        if not fractional_part.isdigit():
            raise NormalizationError("La parte decimal del monto no es válida.")
    else:
        integer_part, fractional_part = text, None

    thousands_separator = rules.thousands_separator
    if thousands_separator and thousands_separator in integer_part:
        groups = integer_part.split(thousands_separator)
        if (
            not 1 <= len(groups[0]) <= 3
            or not groups[0].isdigit()
            or any(len(group) != 3 or not group.isdigit() for group in groups[1:])
        ):
            raise NormalizationError("Los separadores de miles del monto no son válidos.")
        integer_digits = "".join(groups)
    else:
        integer_digits = integer_part
        if not integer_digits.isdigit():
            raise NormalizationError("La parte entera del monto no es válida.")

    normalized = sign + integer_digits
    if fractional_part is not None:
        normalized += "." + fractional_part
    if not re.fullmatch(r"[+-]?\d+(?:\.\d+)?", normalized):
        raise NormalizationError("El formato del monto no es válido.")
    try:
        return Decimal(normalized)
    except InvalidOperation as exc:
        raise NormalizationError("El monto no se puede interpretar.") from exc


def normalize_currency(value, currencies: CurrencyConfig) -> str:
    if not isinstance(value, str):
        raise NormalizationError("La moneda debe ser texto.")
    alias = value.strip().casefold()
    currency = currencies.aliases.get(alias)
    if currency is None or currency not in currencies.supported:
        raise NormalizationError(f"Moneda no soportada: {value!r}.")
    return currency


def normalize_status(value, source: SourceConfig) -> str:
    if not isinstance(value, str):
        raise NormalizationError("El estado debe ser texto.")
    status = source.status_map.get(value.strip().casefold())
    if status is None:
        raise NormalizationError(f"Estado sin mapeo: {value!r}.")
    return status


def parse_date(value, source: SourceConfig) -> datetime:
    if not isinstance(value, str) or not value.strip():
        raise NormalizationError("La fecha debe ser texto no vacío.")
    parsed = None
    for date_format in source.date_formats:
        try:
            parsed = datetime.strptime(value.strip(), date_format)
            break
        except ValueError:
            continue
    if parsed is None:
        raise NormalizationError(f"Fecha no válida para los formatos configurados: {value!r}.")
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=ZoneInfo(source.timezone))
    return parsed.astimezone(timezone.utc)
