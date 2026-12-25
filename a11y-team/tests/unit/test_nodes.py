"""Модульні тести детермінованих функцій."""
import pytest

from app.nodes import WCAG_22_AA, format_issues, render_report, show_tags
from tests.fixtures import APPROVE, GOOD, report


def test_wcag_list_is_complete():
    assert len(WCAG_22_AA) == 55


def test_good_report_has_no_issues():
    assert format_issues(GOOD) == []


def test_two_digit_criterion_is_valid():
    assert format_issues(report("1.4.10")) == []


@pytest.mark.parametrize("criterion", ["1.1", "WCAG 1.1.1", "", "1.1.1.1", "9.9.9", "4.1.1"])
def test_bad_criterion_is_found(criterion):
    assert len(format_issues(report(criterion))) == 1


def test_empty_fields_are_found():
    bad = report("1.1.1")
    bad["violations"][0]["fix"] = " "
    assert format_issues(bad) == ["Порушення 1: порожнє поле fix."]


def test_tags_stay_visible_in_markdown():
    assert show_tags("Заміни <div> на <button>Далі</button>.") == (
        "Заміни `<div>` на `<button>Далі</button>`.")


def test_render_report():
    text = render_report({"audit_report": GOOD, "verdict": APPROVE, "drafts": 1,
                          "stop_reason": "approved"})
    assert "### 1. Критерій 1.1.1 (serious)" in text
    assert "approved" in text and "Невиконані" not in text
