"""Експеримент: команда агентів проти одного агента на тих самих екранах.

uv run python -m eval.run_experiment
Кожен запуск зберігається в eval/results/. Якщо закінчилась квота, повторіть команду
пізніше: готові запуски вдруге не виконуються. Підсумок: eval/results.csv
"""
import asyncio
import csv
import json
from pathlib import Path

from app.nodes import format_issues
from run_cli import run_once

HERE = Path(__file__).parent
RESULTS = HERE / "results"
SYSTEMS = ("team", "solo")


def get_report(system: str, state: dict) -> dict:
    return state.get("audit_report" if system == "team" else "solo") or {}


def found_defects(report: dict, defects: list[dict]) -> list[str]:
    """Які з навмисних помилок екрана знайдено: збігся критерій і елемент."""
    return [d["name"] for d in defects
            if any(v["criterion"] in d["criteria"] and d["element"] in v["element"]
                   for v in report.get("violations", []))]


def metrics(item: dict, system: str, result: dict) -> dict:
    """Детерміновані ознаки якості результату і вартість."""
    state = result["state"]
    report = get_report(system, state)
    violations = report.get("violations", [])
    return {
        "id": item["id"], "system": system,
        "violations": len(violations),
        "format_issues": len(format_issues(report)),
        "principles": len({v["criterion"][:1] for v in violations}),
        "known_found": len(found_defects(report, item["defects"])),
        "known_total": len(item["defects"]),
        "drafts": state.get("drafts", 1),
        "stop_reason": state.get("stop_reason", "single call"),
        "llm_calls": sum(result["llm_calls"].values()),
        "tokens": sum(result["tokens"].values()),
        "seconds": result["seconds"],
    }


async def experiment(agents: dict, items: list[dict], results: Path = RESULTS,
                     pause: float = 5.0) -> bool:
    """Виконує лише відсутні запуски. False, якщо довелося зупинитися через ліміт."""
    results.mkdir(parents=True, exist_ok=True)
    for item in items:
        for system in SYSTEMS:
            target = results / f"{item['id']}_{system}.json"
            if target.exists():
                print(f"{target.stem}: уже є")
                continue
            print(f"{target.stem}: запуск...", flush=True)
            html = (HERE / "screens" / item["file"]).read_text(encoding="utf-8")
            try:
                result = await run_once(agents[system], html)
            except Exception as error:
                if "RESOURCE_EXHAUSTED" not in str(error):
                    raise
                print(f"{target.stem}: ліміт API (429), запуск не збережено")
                return False
            target.write_text(json.dumps(result, ensure_ascii=False, indent=2, default=str),
                              encoding="utf-8")
            await asyncio.sleep(pause)
    return True


def write_csv(items: list[dict], results: Path = RESULTS, out: Path = HERE / "results.csv"):
    rows = []
    for item in items:
        for system in SYSTEMS:
            path = results / f"{item['id']}_{system}.json"
            if path.exists():
                rows.append(metrics(item, system, json.loads(path.read_text(encoding="utf-8"))))
    if rows:
        with open(out, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=rows[0].keys())
            writer.writeheader()
            writer.writerows(rows)
    return rows


def main() -> None:
    import logging

    from dotenv import load_dotenv
    load_dotenv()
    logging.disable(logging.CRITICAL)  # без довгих трасувань помилок у терміналі

    from google.adk.models import Gemini
    from google.genai import types

    from app.agent import MODEL, build_workflow
    from app.baseline import build_solo_agent

    model = Gemini(model=MODEL, retry_options=types.HttpRetryOptions(attempts=3))
    items = json.loads((HERE / "requests.json").read_text(encoding="utf-8"))
    print(f"модель: {MODEL}")
    done = asyncio.run(experiment(
        {"team": build_workflow(model), "solo": build_solo_agent(model)}, items))
    rows = write_csv(items)
    for r in rows:
        print(f"{r['id']} {r['system']:<5} знайдено {r['known_found']}/{r['known_total']}, "
              f"усього {r['violations']}, викликів {r['llm_calls']}, "
              f"токенів {r['tokens']}, {r['seconds']} с")
    print(f"готово {len(rows)} з {len(items) * 2}"
          + ("" if done else ". Повторіть цю саму команду, коли квота оновиться."))


if __name__ == "__main__":
    main()
