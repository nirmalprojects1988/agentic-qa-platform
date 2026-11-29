
from pydantic import BaseModel, Field


class ScenarioDraft(BaseModel):
    """Scenario content returned by Gemini."""

    title: str
    preconditions: list[str] = Field(default_factory=list)
    expected_outcome: str
    covered_acceptance_criteria: list[int] = Field(min_length=1)


class TestScenario(BaseModel):
    """Final test scenario enriched with a system-generated ID."""

    scenario_id: str
    title: str
    preconditions: list[str] = Field(default_factory=list)
    expected_outcome: str
    covered_acceptance_criteria: list[int] = Field(min_length=1)


class RequirementAnalysisResponse(BaseModel):
    """Structured response returned by Gemini."""

    scenarios: list[ScenarioDraft] = Field(min_length=1)
    ambiguities: list[str] = Field(default_factory=list)
    missing_information: list[str] = Field(default_factory=list)
    potential_conflicts: list[str] = Field(default_factory=list)


class RequirementAnalysis(BaseModel):
    """Consolidated analysis of the complete Jira requirement."""

    issue_key: str
    requirement_summary: str
    related_acceptance_criteria: list[str]
    scenarios: list[TestScenario]
    ambiguities: list[str] = Field(default_factory=list)
    missing_information: list[str] = Field(default_factory=list)
    potential_conflicts: list[str] = Field(default_factory=list)
