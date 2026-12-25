"""Тести оркестрації графа на підмінній моделі."""
import asyncio

from app.agent import build_workflow
from app.nodes import MAX_DRAFTS
from run_cli import run_once
from tests.fixtures import (APPROVE, CRITIC, GOOD, OPERABLE, PERCEIVABLE, REQUEST, REVISE,
                            UNDERSTANDABLE, WRITER, report, script)
from tests.scripted import ScriptedLlm


def run(replies: dict, request: str = REQUEST):
    model = ScriptedLlm(model="scripted", script=replies)
    return asyncio.run(run_once(build_workflow(model), request)), model


def test_approved_on_first_round():
    result, model = run(script([GOOD], [APPROVE]))
    state = result["state"]
    assert state["stop_reason"] == "approved" and state["drafts"] == 1
    assert "## Порушення (3)" in state["report"]
    assert sorted(model.calls) == sorted([PERCEIVABLE, OPERABLE, UNDERSTANDABLE, WRITER, CRITIC])


def test_writer_starts_after_all_auditors():
    _, model = run(script([GOOD], [APPROVE]))
    assert set(model.calls[:3]) == {PERCEIVABLE, OPERABLE, UNDERSTANDABLE}
    writer_prompt = model.instructions[model.calls.index(WRITER)]
    assert all(c in writer_prompt for c in ("1.1.1", "2.1.1", "3.1.1"))


def test_revise_loop_then_approve():
    result, model = run(script([GOOD, GOOD], [REVISE, APPROVE]))
    assert result["state"]["drafts"] == 2
    assert result["state"]["stop_reason"] == "approved"
    assert model.calls.count(WRITER) == 2
    assert model.calls.count(OPERABLE) == 1  # аудитори вдруге не запускаються
    assert REVISE["comments"][0] in model.instructions[-2]  # зауваження дійшло до автора


def test_loop_is_bounded():
    result, model = run(script([GOOD], [REVISE]))
    assert result["state"]["stop_reason"] == "max_drafts"
    assert model.calls.count(CRITIC) == MAX_DRAFTS
    assert "Невиконані зауваження" in result["state"]["report"]


def test_bad_criterion_goes_back_without_critic():
    result, model = run(script([report("1.1"), GOOD], [APPROVE]))
    assert model.calls[3:] == [WRITER, WRITER, CRITIC]
    assert result["state"]["stop_reason"] == "approved"
    assert result["state"]["format_issues"] == []


def test_always_bad_criterion_is_bounded_and_reported():
    result, model = run(script([report("9.9.9")], [APPROVE]))
    assert model.calls.count(WRITER) == MAX_DRAFTS
    assert "Порушення формату" in result["state"]["report"]


def test_request_without_html_is_rejected_without_llm():
    result, model = run({}, "логін")
    assert model.calls == []
    assert any("Запит відхилено" in step["text"] for step in result["trace"])
