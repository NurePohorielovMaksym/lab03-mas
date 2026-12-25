"""Сліпа ручна оцінка якості звітів за шкалою 0-2.

uv run python -m eval.blind
Для кожного екрана показує два звіти у випадковому порядку без назви системи.
Оцінки зберігаються одразу; якщо перервати, наступний запуск продовжить з того ж місця.
"""
import json
import random
from pathlib import Path

from app.nodes import render_report
from eval.run_experiment import HERE, RESULTS, SYSTEMS, get_report, write_csv

FILE = HERE / "blind_scores.json"
RUBRIC = """Шкала:
  2 - знайдено основні проблеми екрана, вигаданих немає, виправлення можна одразу застосувати
  1 - звіт корисний, але щось важливе пропущено, або є неточні чи зайві зауваження
  0 - пропущено більшість проблем, або багато хибного, або виправлення непридатні"""


def blind_report(system: str, result: dict) -> str:
    """Звіт без розділу «Рішення», який видав би систему."""
    text = render_report({"audit_report": get_report(system, result["state"])})
    return text.split("## Рішення")[0].strip()


def ask(prompt: str) -> int:
    while True:
        value = input(prompt).strip()
        if value in ("0", "1", "2"):
            return int(value)
        print("Введіть 0, 1 або 2.")


def rate(items: list[dict], results: Path = RESULTS, file: Path = FILE, ask=ask) -> dict:
    data = json.loads(file.read_text(encoding="utf-8")) if file.exists() else {}
    for item in items:
        entry = data.setdefault(item["id"], {
            "order": random.sample(SYSTEMS, len(SYSTEMS)), "scores": {}})
        if len(entry["scores"]) == len(SYSTEMS):
            continue
        print("\n" + "=" * 80 + f"\nЕКРАН {item['id']}\n" + "=" * 80)
        print((HERE / "screens" / item["file"]).read_text(encoding="utf-8"))
        for label, system in zip("АБ", entry["order"]):
            result = json.loads((results / f"{item['id']}_{system}.json").read_text("utf-8"))
            print("\n" + "-" * 80 + f"\n{item['id']}, ЗВІТ {label}\n" + "-" * 80)
            print(blind_report(system, result))
        print("\n" + RUBRIC)
        scores = {system: ask(f"{item['id']}, звіт {label}, оцінка 0-2: ")
                  for label, system in zip("АБ", entry["order"])}
        entry["scores"] = scores
        file.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    return data


def summary(rows: list[dict], data: dict) -> str:
    """Таблиця Markdown для звіту: кожен запуск і середні значення."""
    columns = ["violations", "format_issues", "principles", "known_found", "known_total",
               "quality", "drafts", "llm_calls", "tokens", "seconds"]
    rows = [{**r, "quality": data[r["id"]]["scores"][r["system"]]} for r in rows]
    lines = ["| id | system | " + " | ".join(columns) + " |",
             "|" + "---|" * (len(columns) + 2)]
    lines += [f"| {r['id']} | {r['system']} | " + " | ".join(str(r[c]) for c in columns) + " |"
              for r in rows]
    for system in SYSTEMS:
        own = [r for r in rows if r["system"] == system]
        means = [round(sum(r[c] for r in own) / len(own), 2) for c in columns]
        lines.append(f"| середнє | {system} | " + " | ".join(str(m) for m in means) + " |")
    return "\n".join(lines)


def main() -> None:
    items = json.loads((HERE / "requests.json").read_text(encoding="utf-8"))
    data = rate(items)
    text = summary(write_csv(items), data)
    (HERE / "summary.md").write_text(text + "\n", encoding="utf-8")
    print("\n" + text + "\n\nзбережено: eval/summary.md")


if __name__ == "__main__":
    main()
