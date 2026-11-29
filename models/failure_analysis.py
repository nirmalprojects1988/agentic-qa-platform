
from typing import Literal

from pydantic import BaseModel, Field


FailureCategory = Literal[
    "test_issue",
    "framework_issue",
    "environment_issue",
    "application_issue",
    "undetermined",
]


class FailureAnalysisRequest(BaseModel):
    """Input supplied to the Failure Analysis Agent."""

    test_execution_result: dict[str, int | str]

    # Human-approved generated tests that were executed.
    approved_generated_tests: list[dict]


class FailureAnalysisResponse(BaseModel):
    """Structured diagnosis returned by the Failure Analysis Agent."""

    summary: str

    failure_category: FailureCategory

    evidence: list[str] = Field(default_factory=list)

    likely_cause: str

    recommended_investigation: list[str] = Field(
        default_factory=list
    )
