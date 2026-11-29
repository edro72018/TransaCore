"""Contrato mínimo que debe cumplir toda skill del proyecto.

Una skill encapsula una capacidad concreta: recibe un contexto (diccionario con
datos ya cargados) y devuelve un ``SkillResult`` con texto para el agente y
datos estructurados reutilizables. No conoce la base de datos ni la web.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any, Callable, Mapping


_NAME_PATTERN = re.compile(r"^[a-z][a-z0-9_]*$")


class SkillError(ValueError):
    """Error base de definición o ejecución de una skill."""


class SkillInputError(SkillError):
    """El contexto no contiene las claves que la skill declara necesitar."""


@dataclass(frozen=True)
class SkillResult:
    """Salida de una skill: texto legible y datos para encadenar o probar."""

    text: str
    data: dict[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if not isinstance(self.text, str) or not self.text.strip():
            raise SkillError("SkillResult.text debe ser texto no vacío.")
        if not isinstance(self.data, dict):
            raise SkillError("SkillResult.data debe ser un diccionario.")


SkillHandler = Callable[[Mapping[str, Any]], SkillResult]


@dataclass(frozen=True)
class Skill:
    """Capacidad registrable con nombre, descripción y entradas requeridas."""

    name: str
    description: str
    handler: SkillHandler
    requires: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        if not isinstance(self.name, str) or not _NAME_PATTERN.fullmatch(self.name):
            raise SkillError(
                "El nombre de la skill debe usar minúsculas, dígitos y guiones bajos."
            )
        if not isinstance(self.description, str) or not self.description.strip():
            raise SkillError("La skill necesita una descripción no vacía.")
        if not callable(self.handler):
            raise SkillError("El handler de la skill debe ser invocable.")
        if not isinstance(self.requires, tuple) or any(
            not isinstance(key, str) or not key for key in self.requires
        ):
            raise SkillError("requires debe ser una tupla de claves no vacías.")

    def run(self, context: Mapping[str, Any]) -> SkillResult:
        if not isinstance(context, Mapping):
            raise SkillInputError("El contexto de la skill debe ser un diccionario.")
        missing = [key for key in self.requires if key not in context]
        if missing:
            raise SkillInputError(
                f"La skill '{self.name}' requiere: {', '.join(missing)}."
            )
        result = self.handler(context)
        if not isinstance(result, SkillResult):
            raise SkillError(
                f"El handler de '{self.name}' debe devolver un SkillResult."
            )
        return result
