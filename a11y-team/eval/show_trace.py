"""Друкує маршрут збереженого запуску.

uv run python -m eval.show_trace eval/results/S3_team.json
"""
import json
import sys
from pathlib import Path


def main() -> None:
    for name in sys.argv[1:]:
        result = json.loads(Path(name).read_text(encoding="utf-8"))
        state = result["state"]
        print(f"\n{name}")
        for step in result["trace"]:
            print(f"{step['t']:>7}s  {step['node'] or step['author']:<28} {step['route'] or '-'}")
        print(f"виклики моделі: {result['llm_calls']}")
        print(f"чернеток: {state.get('drafts')}, причина зупинки: {state.get('stop_reason')}")
        print(f"останнє зауваження автору: {state.get('feedback') or 'не було'}")
        print(f"рішення критика: {state.get('verdict')}")


if __name__ == "__main__":
    main()
