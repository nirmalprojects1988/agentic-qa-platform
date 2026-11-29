
from typing import Literal, TypedDict
from models.failure_analysis import FailureAnalysisResponse
from models.requirement import RequirementInput
from models.requirement_analysis import RequirementAnalysis
from models.test_generation import (
    TestGenerationResponse,
    GeneratedTest,
)
from models.failure_analysis import FailureAnalysisResponse

ApprovalStatus = Literal[
    "pending",
    "approved",
    "rejected",
    "changes_requested",
]

TestApprovalStatus = Literal[
    "pending",
    "approved",
    "rejected",
]


class QAWorkflowState(TypedDict):
    """Shared state for the Agentic QA Automation workflow."""

    issue_key: str
    criterion_index: int

    # Normalized Jira requirement
    requirement: RequirementInput | None

    # Requirement analysis
    analysis_output: RequirementAnalysis | None
    analysis_version: int

    # Requirement approval
    approval_status: ApprovalStatus
    approved_analysis: RequirementAnalysis | None
    approved_analysis_version: int | None
    reviewer_feedback: str | None

    # Test generation
    test_generation_output: TestGenerationResponse | None

    # Generated test approval
    test_approval_status: TestApprovalStatus
    approved_generated_tests: list[GeneratedTest]
    test_reviewer_feedback: str | None

    # Test execution
    test_execution_result: dict[str, int | str] | None
    failure_analysis_output: FailureAnalysisResponse | None
