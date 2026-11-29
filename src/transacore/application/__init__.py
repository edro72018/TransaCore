"""Capa de aplicación de TransaCore.

Contiene casos de uso que combinan dominio y almacenamiento sin depender de la
interfaz web.
"""

from transacore.application.process_batch import (
    NormalizedBatch,
    ProcessingError,
    build_batch,
    persist_batch,
)

__all__ = ["NormalizedBatch", "ProcessingError", "build_batch", "persist_batch"]
