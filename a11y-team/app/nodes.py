"""Детерміновані вузли графа: перевірки і маршрутизація без LLM."""
import re

from google.adk import Context, Event

MAX_DRAFTS = 3  # скільки разів можна переписати звіт
MAX_REQUEST_CHARS = 8000
HTML_TAG = re.compile(r"<[a-zA-Z][^>]*>")
CRITERION = re.compile(r"\d\.\d\.\d{1,2}")

# Усі 55 критеріїв WCAG 2.2 рівнів A і AA
WCAG_22_AA = set("""
1.1.1 1.2.1 1.2.2 1.2.3 1.2.4 1.2.5 1.3.1 1.3.2 1.3.3 1.3.4 1.3.5
1.4.1 1.4.2 1.4.3 1.4.4 1.4.5 1.4.10 1.4.11 1.4.12 1.4.13
2.1.1 2.1.2 2.1.4 2.2.1 2.2.2 2.3.1
2.4.1 2.4.2 2.4.3 2.4.4 2.4.5 2.4.6 2.4.7 2.4.11
2.5.1 2.5.2 2.5.3 2.5.4 2.5.7 2.5.8
3.1.1 3.1.2 3.2.1 3.2.2 3.2.3 3.2.4 3.2.6
3.3.1 3.3.2 3.3.3 3.3.4 3.3.7 3.3.8 4.1.2 4.1.3
""".split())


HTML_CODE = re.compile(r"<([a-zA-Z][\w-]*)[^<>]*>[^<>]*</\1>|</?[a-zA-Z][^<>]*>")


def show_tags(text: str) -> str:
    """Бере HTML-теги в тексті у `код`, інакше Markdown їх не покаже."""
    text = " ".join(str(text).replace("`", "").split())
    return HTML_CODE.sub(lambda m: f"`{m.group(0)}`", text)


def as_text(node_input) -> str:
    """Перше повідомлення графа надходить як types.Content, а не рядок."""
    if hasattr(node_input, "parts"):
        return "".join(p.text or "" for p in node_input.parts or [])
    return str(node_input or "")


def intake(ctx: Context, node_input) -> Event:
    """Перевіряє вхідний HTML і готує стан."""
    html = as_text(node_input).strip()
    ctx.state["drafts"] = 0
    ctx.state["feedback"] = ""
    ctx.state["format_issues"] = []
    if not HTML_TAG.search(html):
        return Event(route="reject", output="Потрібен HTML-код екрана, у тексті немає тегів.")
    if len(html) > MAX_REQUEST_CHARS:
        return Event(route="reject",
                     output=f"HTML довший за {MAX_REQUEST_CHARS} символів; скоротіть його.")
    ctx.state["request"] = html
    return Event(route="ok", output=html)


def format_issues(report: dict) -> list[str]:
    """Формальні вимоги до звіту, які перевіряє код, а не модель."""
    issues = []
    if not str(report.get("summary", "")).strip():
        issues.append("Порожній підсумок.")
    for i, v in enumerate(report.get("violations") or [], 1):
        criterion = str(v.get("criterion", ""))
        if not CRITERION.fullmatch(criterion):
            issues.append(f"Порушення {i}: номер '{criterion}' не у форматі X.Y.Z.")
        elif criterion not in WCAG_22_AA:
            issues.append(f"Порушення {i}: критерію {criterion} немає у WCAG 2.2 A/AA.")
        for field in ("element", "problem", "fix"):
            if not str(v.get(field, "")).strip():
                issues.append(f"Порушення {i}: порожнє поле {field}.")
    return issues


def check_wcag(ctx: Context, node_input) -> Event:
    """Перевірка звіту до критика: невалідний повертаємо авторові."""
    ctx.state["drafts"] = ctx.state.get("drafts", 0) + 1
    issues = format_issues(node_input or {})
    if issues and ctx.state["drafts"] < MAX_DRAFTS:
        ctx.state["feedback"] = "Виправ: " + " ".join(issues)
        return Event(route="fix", output=issues)
    ctx.state["format_issues"] = issues  # на останній спробі лише фіксуємо
    return Event(route="ok", output=node_input)


def gate(ctx: Context, node_input) -> Event:
    """Рішення критика + ліміт чернеток -> куди йти далі."""
    verdict = node_input or {}
    if verdict.get("decision") == "APPROVE":
        ctx.state["stop_reason"] = "approved"
        return Event(route="publish", output=verdict)
    if ctx.state.get("drafts", 0) >= MAX_DRAFTS:
        ctx.state["stop_reason"] = "max_drafts"
        return Event(route="publish", output=verdict)
    ctx.state["feedback"] = "; ".join(verdict.get("comments", []))
    return Event(route="revise", output=verdict)


def render_report(state: dict) -> str:
    """Збирає підсумковий Markdown зі стану сесії."""
    report = state.get("audit_report") or {}
    verdict = state.get("verdict") or {}
    violations = report.get("violations") or []
    lines = ["# Аудит доступності екрана (WCAG 2.2)", "", show_tags(report.get("summary", "")), "",
             f"## Порушення ({len(violations)})"]
    for i, v in enumerate(violations, 1):
        element = " ".join(v["element"].replace("`", "").split())
        lines += ["", f"### {i}. Критерій {v['criterion']} ({v['severity']})",
                  f"- **Елемент:** `{element}`",
                  f"- **Проблема:** {show_tags(v['problem'])}",
                  f"- **Виправлення:** {show_tags(v['fix'])}"]
    lines += ["", "## Рішення",
              f"{verdict.get('decision', '?')}, чернеток: {state.get('drafts', 0)} "
              f"(причина зупинки: {state.get('stop_reason', '?')})."]
    if verdict.get("decision") != "APPROVE" and verdict.get("comments"):
        lines += ["", "Невиконані зауваження:", *[f"- {show_tags(c)}" for c in verdict["comments"]]]
    if state.get("format_issues"):
        lines += ["", "Порушення формату:", *[f"- {i}" for i in state["format_issues"]]]
    return "\n".join(lines)


def publish(ctx: Context, node_input) -> Event:
    report = render_report(ctx.state.to_dict())
    ctx.state["report"] = report
    return Event(message=report, output=report)


def reject(ctx: Context, node_input) -> Event:
    return Event(message=f"Запит відхилено: {node_input}", output=None)
