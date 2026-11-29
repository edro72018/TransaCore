"""CLI del agente: analiza una corrida ya guardada en TransaCore."""

from __future__ import annotations

import argparse
import json
import sqlite3
import sys
from pathlib import Path
from typing import Any, Sequence

from agent.loader import AgentConfigError, load_agents
from agent.llm import LLMError, build_llm
from agent.orchestrator import OrchestrationError, Orchestrator
from agent.registry import SkillNotFoundError
from agent.skill import SkillError
from skills import build_registry
from transacore.storage import Storage


DEFAULT_AGENTS = "config/agents.json"
DEFAULT_CONFIG = "config/normalization.json"
DEFAULT_DATABASE = "instance/transacore.sqlite3"
DEFAULT_REQUEST = "Analiza la corrida y dime qué pasó y qué debería revisar."


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="python -m agent",
        description="Consulta una corrida de TransaCore con un agente configurado.",
    )
    parser.add_argument("-a", "--agente", help="Nombre del agente (por defecto, el configurado).")
    parser.add_argument("--run", type=int, help="ID de la corrida; si se omite, usa la última.")
    parser.add_argument("--texto", help="Petición libre para el agente.")
    parser.add_argument("--db", default=DEFAULT_DATABASE, help="Ruta de la base SQLite.")
    parser.add_argument("--config", default=DEFAULT_CONFIG, help="Ruta de normalization.json.")
    parser.add_argument(
        "--config-agentes", default=DEFAULT_AGENTS, help="Ruta de agents.json."
    )
    parser.add_argument(
        "--json", action="store_true", help="Imprime la respuesta como JSON."
    )
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        catalog = load_agents(args.config_agentes)
        agent = catalog.get(args.agente)
        registry = build_registry()
        llm = build_llm(catalog.llm)

        storage = Storage(args.db)
        storage.initialize()
        run = _select_run(storage, args.run)
        if run is None:
            message = (
                f"No existe la corrida #{args.run}."
                if args.run is not None
                else "No hay corridas guardadas. Carga un archivo desde la web primero."
            )
            print(message, file=sys.stderr)
            return 2
        run_id = int(run["id"])
        config = json.loads(Path(args.config).read_text(encoding="utf-8"))
        metrics = storage.get_metrics(run_id)
        rejections = storage.list_rejections(run_id)

        context: dict[str, Any] = {
            "run": run,
            "metrics": {
                "status_counts": metrics.status_counts,
                "currency_totals": {
                    currency: str(total)
                    for currency, total in metrics.currency_totals.items()
                },
            },
            "rejections": rejections,
            "config": config,
        }
        orchestrator = Orchestrator(agent, registry, llm)
        response = orchestrator.run(args.texto or DEFAULT_REQUEST, context)
    except (
        AgentConfigError,
        LLMError,
        OrchestrationError,
        SkillNotFoundError,
        SkillError,
        sqlite3.Error,
        OSError,
        json.JSONDecodeError,
    ) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2

    if args.json:
        _print_json(response, agent.tone, catalog.llm)
    else:
        _print_human(response, agent.tone, catalog.llm)
    return 0


def _select_run(storage: Storage, run_id: int | None) -> dict[str, Any] | None:
    if run_id is not None:
        return storage.get_run(run_id)
    runs = storage.list_runs()
    return runs[0] if runs else None


def _print_human(response: Any, tone: str, llm_settings: Any) -> None:
    print(f"Agente: {response.agent} ({tone})")
    print(f"LLM: {llm_settings.get('provider')} / {llm_settings.get('model')}")
    if response.skills_used:
        print(f"Skills ejecutadas: {', '.join(response.skills_used)}")
    if response.skipped:
        print(
            "Skills omitidas: "
            + "; ".join(f"{item.name} ({item.reason})" for item in response.skipped)
        )
    print("-" * 60)
    print(response.answer)


def _print_json(response: Any, tone: str, llm_settings: Any) -> None:
    payload = {
        "agent": response.agent,
        "tone": tone,
        "llm": dict(llm_settings),
        "request": response.request,
        "answer": response.answer,
        "skills_used": list(response.skills_used),
        "skills_skipped": [
            {"name": item.name, "reason": item.reason} for item in response.skipped
        ],
        "evidence": [
            {"name": item.name, "text": item.text, "data": item.data}
            for item in response.executions
        ],
    }
    json.dump(payload, sys.stdout, ensure_ascii=False, indent=2)
    print()


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
