"""Clientes LLM intercambiables.

El proyecto funciona sin red con ``MockLLM``. ``OpenAICompatibleLLM`` permite
apuntar a cualquier API compatible con el formato de chat completions sin
añadir dependencias: solo usa ``urllib`` de la biblioteca estándar.
"""

from __future__ import annotations

import json
import os
import urllib.error
import urllib.request
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any, Protocol


class LLMError(RuntimeError):
    """No se pudo obtener una respuesta del modelo."""


class LLMClient(Protocol):
    def complete(self, prompt: str, *, system: str | None = None) -> str:
        """Devuelve la respuesta del modelo para el prompt indicado."""


@dataclass(frozen=True)
class MockLLM:
    """Cliente determinista que devuelve el borrador preparado por el agente.

    Sirve para probar el orquestador, la CLI y las skills sin red ni claves.
    El orquestador coloca su borrador entre los marcadores
    ``### Borrador de respuesta`` y ``### Petición``.
    """

    model: str = "mock-transacore"

    def complete(self, prompt: str, *, system: str | None = None) -> str:
        draft = _extract_draft(prompt)
        if not draft:
            return f"[{self.model}] No hay evidencia suficiente para responder."
        return draft


@dataclass(frozen=True)
class OpenAICompatibleLLM:
    """Cliente para APIs de chat compatibles con OpenAI (Ollama, vLLM, etc.)."""

    base_url: str
    model: str
    api_key: str = ""
    temperature: float = 0.2
    timeout: float = 30.0

    def complete(self, prompt: str, *, system: str | None = None) -> str:
        messages: list[dict[str, str]] = []
        if system:
            messages.append({"role": "system", "content": system})
        messages.append({"role": "user", "content": prompt})
        payload = {
            "model": self.model,
            "messages": messages,
            "temperature": self.temperature,
        }
        headers = {"Content-Type": "application/json"}
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"
        request = urllib.request.Request(
            self.base_url.rstrip("/") + "/chat/completions",
            data=json.dumps(payload).encode("utf-8"),
            headers=headers,
            method="POST",
        )
        try:
            with urllib.request.urlopen(request, timeout=self.timeout) as response:
                body = json.loads(response.read().decode("utf-8"))
        except (urllib.error.URLError, TimeoutError, ValueError, OSError) as exc:
            raise LLMError(f"No se pudo consultar el modelo: {exc}") from exc
        try:
            content = body["choices"][0]["message"]["content"]
        except (KeyError, IndexError, TypeError) as exc:
            raise LLMError("La respuesta del modelo no tiene el formato esperado.") from exc
        if not isinstance(content, str) or not content.strip():
            raise LLMError("El modelo devolvió una respuesta vacía.")
        return content.strip()


def build_llm(settings: Mapping[str, Any]) -> LLMClient:
    provider = settings.get("provider", "mock")
    if provider == "mock":
        return MockLLM(model=str(settings.get("model", "mock-transacore")))
    if provider == "openai-compatible":
        api_key_env = str(settings.get("api_key_env", "OPENAI_API_KEY"))
        api_key = os.environ.get(api_key_env, "")
        if not api_key:
            raise LLMError(
                f"Falta la variable de entorno {api_key_env} para el proveedor "
                "openai-compatible."
            )
        return OpenAICompatibleLLM(
            base_url=str(settings["base_url"]),
            model=str(settings["model"]),
            api_key=api_key,
            temperature=float(settings.get("temperature", 0.2)),
        )
    raise LLMError(f"Proveedor LLM no soportado: {provider!r}.")


def _extract_draft(prompt: str) -> str:
    marker = "### Borrador de respuesta"
    if marker not in prompt:
        return prompt.strip()
    remainder = prompt.split(marker, maxsplit=1)[1]
    request_marker = "### Petición"
    if request_marker in remainder:
        remainder = remainder.split(request_marker, maxsplit=1)[0]
    return remainder.strip()
