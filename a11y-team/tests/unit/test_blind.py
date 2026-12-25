"""Сліпа оцінка: звіт не видає систему, оцінка потрапляє до правильної системи."""
import json

from eval.blind import blind_report, rate, summary
from eval.run_experiment import HERE, write_csv
from tests.fixtures import GOOD

ITEM = json.loads((HERE / "requests.json").read_text(encoding="utf-8"))[:1]
RESULT = {"llm_calls": {"x": 1}, "tokens": {}, "seconds": 1.0,
          "state": {"audit_report": GOOD, "solo": GOOD, "drafts": 2, "stop_reason": "approved"}}


def test_blind_report_hides_system():
    assert blind_report("team", RESULT) == blind_report("solo", RESULT)
    assert "Рішення" not in blind_report("team", RESULT)


def test_scores_go_to_the_right_system_and_are_kept(tmp_path):
    for system in ("team", "solo"):
        (tmp_path / f"S1_{system}.json").write_text(json.dumps(RESULT), encoding="utf-8")
    file, answers = tmp_path / "scores.json", iter([2, 0])
    data = rate(ITEM, tmp_path, file, ask=lambda _: next(answers))
    first, second = data["S1"]["order"]
    assert data["S1"]["scores"] == {first: 2, second: 0}
    assert rate(ITEM, tmp_path, file, ask=None) == data  # вдруге не питає
    table = summary(write_csv(ITEM, tmp_path, tmp_path / "r.csv"), data)
    assert table.count("середнє") == 2
