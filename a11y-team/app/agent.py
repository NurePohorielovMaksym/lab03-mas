"""Мультиагентна система «Аудит доступності екрана» на графі ADK 2.x."""
import os

from dotenv import load_dotenv

from google.adk import Workflow
from google.adk.apps import App
from google.adk.models import Gemini
from google.adk.models.base_llm import BaseLlm
from google.adk.workflow import JoinNode
from google.genai import types

from .agents import build_agents
from .nodes import check_wcag, gate, intake, publish, reject

load_dotenv()  # .env треба прочитати до вибору моделі
MODEL = os.getenv("GEMINI_MODEL", "gemini-3.8-flash")


def build_workflow(model: BaseLlm | str) -> Workflow:
    a = build_agents(model)
    audits = JoinNode(name="audits")  # чекає на всіх трьох аудиторів
    return Workflow(
        name="a11y_team",
        max_concurrency=2,  # не більше двох агентів одночасно
        edges=[
            ("START", intake),
            (intake, {"ok": (a["perceivable"], a["operable"], a["understandable"]),
                      "reject": reject}),
            (a["perceivable"], audits),
            (a["operable"], audits),
            (a["understandable"], audits),
            (audits, a["report_writer"], check_wcag),
            (check_wcag, {"ok": a["critic"], "fix": a["report_writer"]}),
            (a["critic"], gate),
            (gate, {"revise": a["report_writer"], "publish": publish}),
        ],
    )


root_agent = build_workflow(
    Gemini(model=MODEL, retry_options=types.HttpRetryOptions(attempts=3)))
app = App(root_agent=root_agent, name="app")
