"""Registro en memoria de skills, indexado por nombre."""

from __future__ import annotations

from collections.abc import Iterable, Iterator

from agent.skill import Skill


class SkillNotFoundError(LookupError):
    """Se pidió una skill que no está registrada."""


class SkillRegistry:
    """Colección ordenada de skills con búsqueda por nombre."""

    def __init__(self, skills: Iterable[Skill] = ()) -> None:
        self._skills: dict[str, Skill] = {}
        for skill in skills:
            self.register(skill)

    def register(self, skill: Skill) -> None:
        if not isinstance(skill, Skill):
            raise TypeError("Solo se pueden registrar instancias de Skill.")
        if skill.name in self._skills:
            raise ValueError(f"La skill '{skill.name}' ya está registrada.")
        self._skills[skill.name] = skill

    def get(self, name: str) -> Skill:
        try:
            return self._skills[name]
        except KeyError as exc:
            disponibles = ", ".join(self.names()) or "(ninguna)"
            raise SkillNotFoundError(
                f"No existe la skill '{name}'. Disponibles: {disponibles}."
            ) from exc

    def select(self, names: Iterable[str]) -> list[Skill]:
        """Devuelve las skills pedidas respetando el orden solicitado."""
        return [self.get(name) for name in names]

    def all(self) -> tuple[Skill, ...]:
        return tuple(self._skills.values())

    def names(self) -> tuple[str, ...]:
        return tuple(self._skills)

    def __contains__(self, name: object) -> bool:
        return name in self._skills

    def __len__(self) -> int:
        return len(self._skills)

    def __iter__(self) -> Iterator[Skill]:
        return iter(self._skills.values())
