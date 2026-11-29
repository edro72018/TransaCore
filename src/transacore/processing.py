"""Punto de entrada histórico del procesamiento.

Se conserva ``process_json`` para no romper la web ni los tests existentes.
La implementación vive en ``transacore.application.process_batch``.
"""

from __future__ import annotations

from transacore.application.process_batch import (
    NormalizedBatch,
    ProcessingError,
    build_batch,
    persist_batch,
)
from transacore.config import NormalizationConfig
from transacore.storage import Storage

__all__ = [
    "NormalizedBatch",
    "ProcessingError",
    "build_batch",
    "persist_batch",
    "process_json",
]


def process_json(
    contents: str | bytes,
    file_name: str,
    config: NormalizationConfig,
    storage: Storage,
) -> int:
    """Normaliza un archivo JSON y guarda la corrida resultante."""
    return persist_batch(build_batch(contents, file_name, config), storage)
