"""Descubre skills leyendo las carpetas de ``src/skills``.

Cada skill es un paquete con ``SKILL.md`` (metadatos legibles) y ``handler.py``
(implementación). Añadir una skill consiste en crear la carpeta y reiniciar;
el registro se construye solo.
"""

from __future__ import annotations

import importlib
import importlib.resources
import re
from collections.abc import Iterable

from agent.registry import SkillRegistry
from agent.skill import Skill, SkillError


_REQUIRED_META = ("name", "description")
_NAME_PATTERN = re.compile(r"^[a-z][a-z0-9_]*$")


def parse_front_matter(text: str, *, source: str = "SKILL.md") -> dict[str, str]:
    """Lee el bloque ``---`` inicial con pares ``clave: valor``."""
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        raise SkillError(f"{source}: falta el bloque de metadatos '---'.")
    try:
        closing = next(
            index
            for index, line in enumerate(lines[1:], start=1)
            if line.strip() == "---"
        )
    except StopIteration as exc:
        raise SkillError(f"{source}: el bloque de metadatos no está cerrado.") from exc

    metadata: dict[str, str] = {}
    for line in lines[1:closing]:
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        if ":" not in line:
            raise SkillError(f"{source}: línea de metadatos inválida: {line!r}.")
        key, value = line.split(":", maxsplit=1)
        key = key.strip()
        value = value.strip().strip("\"'")
        if not key or not value:
            raise SkillError(f"{source}: metadato vacío en {line!r}.")
        metadata[key] = value

    for key in _REQUIRED_META:
        if key not in metadata:
            raise SkillError(f"{source}: falta el metadato obligatorio '{key}'.")
    return metadata


def discover_skills(package: str = "skills") -> list[Skill]:
    root = importlib.resources.files(package)
    skills: list[Skill] = []
    for entry in sorted(root.iterdir(), key=lambda item: item.name):
        if not entry.is_dir() or entry.name.startswith(("_", ".")):
            continue
        document = entry.joinpath("SKILL.md")
        if not document.is_file():
            continue

        source = f"{package}/{entry.name}/SKILL.md"
        metadata = parse_front_matter(document.read_text(encoding="utf-8"), source=source)
        name = metadata["name"]
        if not _NAME_PATTERN.fullmatch(name):
            raise SkillError(f"{source}: nombre de skill inválido: {name!r}.")
        if name != entry.name:
            raise SkillError(
                f"{source}: el nombre '{name}' no coincide con la carpeta "
                f"'{entry.name}'."
            )

        module = importlib.import_module(f"{package}.{entry.name}.handler")
        handler = getattr(module, "handle", None)
        if not callable(handler):
            raise SkillError(f"{source}: handler.py debe definir handle(context).")

        requires = tuple(
            item.strip()
            for item in metadata.get("requires", "").split(",")
            if item.strip()
        )
        skills.append(
            Skill(
                name=name,
                description=metadata["description"],
                handler=handler,
                requires=requires,
            )
        )
    return skills


def build_registry(package: str = "skills") -> SkillRegistry:
    return SkillRegistry(discover_skills(package))


def ensure_unique(skills: Iterable[Skill]) -> list[Skill]:
    """Utilidad para tests: falla si dos skills comparten nombre."""
    seen: set[str] = set()
    result: list[Skill] = []
    for skill in skills:
        if skill.name in seen:
            raise SkillError(f"Skill duplicada: {skill.name}.")
        seen.add(skill.name)
        result.append(skill)
    return result
