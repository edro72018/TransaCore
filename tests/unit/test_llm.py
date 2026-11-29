import json
import urllib.error

import pytest

from agent import llm as llm_module
from agent.llm import (
    LLMError,
    MockLLM,
    OpenAICompatibleLLM,
    build_llm,
)


def test_mock_llm_returns_the_orchestrator_draft():
    prompt = (
        "### Skills\n- demo: prueba\n\n"
        "### Borrador de respuesta\n- demo: respuesta preparada\n\n"
        "### Petición\n¿Qué pasó?"
    )

    assert MockLLM().complete(prompt, system="sistema") == "- demo: respuesta preparada"


def test_build_llm_selects_mock_and_rejects_unknown_provider():
    client = build_llm({"provider": "mock", "model": "demo"})

    assert isinstance(client, MockLLM)
    assert client.model == "demo"

    with pytest.raises(LLMError, match="no soportado"):
        build_llm({"provider": "otro"})


def test_build_llm_requires_api_key_for_openai_compatible(monkeypatch):
    monkeypatch.delenv("TRANSA_TEST_KEY", raising=False)

    with pytest.raises(LLMError, match="TRANSA_TEST_KEY"):
        build_llm(
            {
                "provider": "openai-compatible",
                "model": "demo",
                "base_url": "http://localhost:11434/v1",
                "api_key_env": "TRANSA_TEST_KEY",
            }
        )

    monkeypatch.setenv("TRANSA_TEST_KEY", "secreto")
    client = build_llm(
        {
            "provider": "openai-compatible",
            "model": "demo",
            "base_url": "http://localhost:11434/v1",
            "api_key_env": "TRANSA_TEST_KEY",
        }
    )
    assert isinstance(client, OpenAICompatibleLLM)
    assert client.api_key == "secreto"


def test_openai_compatible_client_sends_chat_payload(monkeypatch):
    captured = {}

    class FakeResponse:
        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        def read(self):
            return json.dumps(
                {"choices": [{"message": {"content": " respuesta real "}}]}
            ).encode("utf-8")

    def fake_urlopen(request, timeout):
        captured["url"] = request.full_url
        captured["body"] = json.loads(request.data.decode("utf-8"))
        captured["headers"] = dict(request.header_items())
        captured["timeout"] = timeout
        return FakeResponse()

    monkeypatch.setattr(llm_module.urllib.request, "urlopen", fake_urlopen)
    client = OpenAICompatibleLLM(
        base_url="http://localhost:11434/v1/",
        model="demo",
        api_key="clave",
    )

    answer = client.complete("Hola", system="Sé breve")

    assert answer == "respuesta real"
    assert captured["url"] == "http://localhost:11434/v1/chat/completions"
    assert captured["body"]["messages"] == [
        {"role": "system", "content": "Sé breve"},
        {"role": "user", "content": "Hola"},
    ]
    assert captured["headers"]["Authorization"] == "Bearer clave"


def test_openai_compatible_client_wraps_transport_and_format_errors(monkeypatch):
    def failing_urlopen(request, timeout):
        raise urllib.error.URLError("sin red")

    monkeypatch.setattr(llm_module.urllib.request, "urlopen", failing_urlopen)
    client = OpenAICompatibleLLM(base_url="http://localhost/v1", model="demo")

    with pytest.raises(LLMError, match="sin red"):
        client.complete("Hola")

    class EmptyResponse:
        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        def read(self):
            return b"{}"

    monkeypatch.setattr(
        llm_module.urllib.request, "urlopen", lambda request, timeout: EmptyResponse()
    )

    with pytest.raises(LLMError, match="formato esperado"):
        client.complete("Hola")
