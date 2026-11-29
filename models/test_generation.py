
from typing import Literal

from pydantic import BaseModel, Field

from models.requirement_analysis import RequirementAnalysis


class TestGenerationRequest(BaseModel):
    """Input supplied to the Test Generation Agent."""

    approved_analysis: RequirementAnalysis

    # Output from FrameworkCapabilityDiscovery
    framework_capabilities: dict = Field(default_factory=dict)

    # Relevant framework source files, keyed by relative file path.
    # Example: framework/pages/base_page.py -> source code
    framework_source_context: dict[str, str] = Field(
        default_factory=dict
    )


class GeneratedTest(BaseModel):
    """A generated Playwright test associated with a scenario."""

    scenario_id: str
    test_name: str
    file_path: str
    code: str

    page_objects_used: list[str] = Field(default_factory=list)
    fixtures_used: list[str] = Field(default_factory=list)
    framework_methods_used: list[str] = Field(default_factory=list)


class MissingCapability(BaseModel):
    """A framework capability required but not currently available."""

    capability_name: str
    reason: str
    related_scenario_ids: list[str] = Field(default_factory=list)
    suggested_extension: str | None = None


class ScenarioGenerationOutcome(BaseModel):
    """Generation outcome for an approved test scenario."""

    scenario_id: str

    status: Literal[
        "generated",
        "blocked",
        "failed",
    ]

    reason: str | None = None


class TestGenerationResponse(BaseModel):
    """Structured output returned by the Test Generation Agent."""

    status: Literal[
        "completed",
        "partially_completed",
        "blocked",
    ]

    generated_tests: list[GeneratedTest] = Field(
        default_factory=list
    )

    missing_capabilities: list[MissingCapability] = Field(
        default_factory=list
    )

    scenario_outcomes: list[ScenarioGenerationOutcome] = Field(
        default_factory=list
    )

    generation_notes: list[str] = Field(default_factory=list)
