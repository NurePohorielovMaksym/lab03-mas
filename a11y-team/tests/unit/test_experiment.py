"""Експеримент: збереження, продовження після обриву, підрахунок знайдених помилок."""
import asyncio
import json

from app.agent import build_workflow
from app.baseline import build_solo_agent
from eval.run_experiment import HERE, experiment, found_defects, write_csv
from tests.fixtures import APPROVE, GOOD, script
from tests.scripted import ScriptedLlm

ITEMS = json.loads((HERE / "requests.json").read_text(encoding="utf-8"))


def make_agents():
    model = ScriptedLlm(model="scripted", script={
        **script([GOOD], [APPROVE]), "whole accessibility team": [GOOD]})
    return {"team": build_workflow(model), "solo": build_solo_agent(model)}, model


def test_finished_runs_are_not_repeated(tmp_path):
    agents, model = make_agents()
    assert asyncio.run(experiment(agents, ITEMS[:1], tmp_path, pause=0))
    assert len(model.calls) == 6  # 5 у команди + 1 у одного агента
    assert asyncio.run(experiment(agents, ITEMS[:1], tmp_path, pause=0))
    assert len(model.calls) == 6
    rows = write_csv(ITEMS[:1], tmp_path, tmp_path / "r.csv")
    assert [r["llm_calls"] for r in rows] == [5, 1]


def test_quota_error_stops_without_saving(tmp_path):
    class NoQuota(ScriptedLlm):
        async def generate_content_async(self, llm_request, stream=False):
            raise RuntimeError("429 RESOURCE_EXHAUSTED")
            yield

    agents = {"team": build_workflow(NoQuota(model="scripted"))}
    assert asyncio.run(experiment(agents, ITEMS[:1], tmp_path, pause=0)) is False
    assert list(tmp_path.iterdir()) == []


def test_defect_needs_criterion_and_element():
    defects = [{"name": "alt", "criteria": ["1.1.1"], "element": "<img"}]
    assert found_defects(GOOD, defects) == ["alt"]
    assert found_defects({"violations": [{"criterion": "1.1.1", "element": "<svg>"}]}, defects) == []


def test_screens_exist_and_contain_defect_elements():
    for item in ITEMS:
        html = (HERE / "screens" / item["file"]).read_text(encoding="utf-8")
        assert all(d["element"] in html for d in item["defects"])
