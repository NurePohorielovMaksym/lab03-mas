"""Контракти даних між агентами: кожен агент повертає JSON за схемою."""
from typing import Literal

from pydantic import BaseModel, Field


class Violation(BaseModel):
    criterion: str = Field(
        description="WCAG 2.2 success criterion number only, format X.Y.Z, e.g. 1.4.10")
    element: str = Field(description="The HTML element with the problem, quoted from the input")
    problem: str = Field(description="What is wrong and which users it affects")
    fix: str = Field(description="Concrete change that removes the violation")
    severity: Literal["critical", "serious", "moderate", "minor"]


class AuditResult(BaseModel):
    violations: list[Violation] = Field(
        description="Violations found in the HTML; empty list if there are none")


class AuditReport(BaseModel):
    summary: str = Field(description="2-3 sentences on the overall accessibility of the screen")
    violations: list[Violation] = Field(
        description="Merged list without duplicates, most severe first")


class Verdict(BaseModel):
    decision: Literal["APPROVE", "REVISE"]
    comments: list[str] = Field(description="Specific changes the report writer must make")