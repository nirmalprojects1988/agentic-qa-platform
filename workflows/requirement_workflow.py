
import re
import subprocess
import sys
from pathlib import Path

from langgraph.graph import StateGraph, START, END
from langgraph.types import interrupt
from langgraph.checkpoint.memory import MemorySaver

from workflows.state import QAWorkflowState
from integrations.requirements.requirement_service import RequirementService

from models.failure_analysis import FailureAnalysisRequest
from agents.failure_analysis_agent.failure_analysis_agent import (
    FailureAnalysisAgent,
)

from agents.requirement_agent.requirement_analysis_agent import (
    RequirementAnalysisAgent,
)

from framework.capability_discovery import FrameworkCapabilityDiscovery
from models.test_generation import TestGenerationRequest

from agents.test_generation_agent.test_generation_agent import (
    TestGenerationAgent,
)

from writers.test_file_writer import TestFileWriter


def fetch_requirement(state: QAWorkflowState):
    """Fetch and validate the complete Jira requirement."""

    requirement = RequirementService().get_requirement(
        state["issue_key"]
    )

    return {
        "requirement": requirement
    }


def analyze_requirement(state: QAWorkflowState):
    """Generate consolidated test scenario analysis."""

    requirement = state.get("requirement")

    if requirement is None:
        raise ValueError("Requirement is missing from workflow state.")

    agent = RequirementAnalysisAgent()
    analysis = agent.analyze(requirement)

    return {
        "analysis_output": analysis,
        "analysis_version": state.get("analysis_version", 0) + 1,
        "approval_status": "pending",
        "approved_analysis": None,
        "approved_analysis_version": None,
        "reviewer_feedback": None,
    }


def human_approval(state: QAWorkflowState):
    """Pause workflow and wait for requirement analysis approval."""

    analysis = state.get("analysis_output")

    if analysis is None:
        raise ValueError("Analysis output is missing.")

    decision = interrupt({
        "message": "Review the generated requirement analysis.",
        "issue_key": state["issue_key"],
        "analysis": analysis.model_dump(mode="json"),
        "allowed_decisions": ["approve", "reject"],
    })

    if not isinstance(decision, dict):
        raise ValueError("Approval response must be a dictionary.")

    action = decision.get("decision")

    if action == "approve":
        return {
            "approval_status": "approved",
            "approved_analysis": analysis,
            "approved_analysis_version": state["analysis_version"],
            "reviewer_feedback": None,
        }

    if action == "reject":
        return {
            "approval_status": "rejected",
            "approved_analysis": None,
            "approved_analysis_version": None,
            "reviewer_feedback": decision.get("feedback"),
        }

    raise ValueError(
        "Invalid decision. Choose 'approve' or 'reject'."
    )


def route_after_approval(state: QAWorkflowState):
    """Continue only when requirement analysis is approved."""

    if state["approval_status"] == "approved":
        return "handoff"

    return END


def handoff_approved_analysis(state: QAWorkflowState):
    """Validate approved analysis before downstream handoff."""

    if state["approval_status"] != "approved":
        raise ValueError("Cannot hand off an unapproved analysis.")

    if state["approved_analysis"] is None:
        raise ValueError("Approved analysis is missing.")

    if (
        state["approved_analysis_version"]
        != state["analysis_version"]
    ):
        raise ValueError(
            "Approved analysis version does not match latest analysis."
        )

    return {}


def collect_framework_source_context(
    capabilities: dict,
) -> dict[str, str]:
    """Collect discovered framework and existing UI test source code."""

    project_root = Path.cwd()
    source_paths = set()

    for page_object in capabilities.get("page_objects", []):
        source_paths.add(page_object["file_path"])

    for fixture in capabilities.get("fixtures", []):
        source_paths.add(fixture["file_path"])

    ui_test_directory = project_root / "tests" / "ui"

    if ui_test_directory.exists():
        for test_file in ui_test_directory.glob("*.py"):
            source_paths.add(
                str(test_file.relative_to(project_root))
            )

    source_context = {}

    for relative_path in sorted(source_paths):
        file_path = project_root / relative_path

        if not file_path.is_file():
            raise FileNotFoundError(
                f"Discovered source file does not exist: {relative_path}"
            )

        source_context[relative_path] = file_path.read_text(
            encoding="utf-8"
        )

    return source_context


def generate_tests(state: QAWorkflowState):
    """Generate executable tests from approved requirement analysis."""

    approved_analysis = state.get("approved_analysis")

    if approved_analysis is None:
        raise ValueError(
            "Cannot generate tests without approved requirement analysis."
        )

    if (
        state["approved_analysis_version"]
        != state["analysis_version"]
    ):
        raise ValueError(
            "Approved analysis version does not match latest analysis."
        )

    capabilities = FrameworkCapabilityDiscovery().discover()

    source_context = collect_framework_source_context(capabilities)

    request = TestGenerationRequest(
        approved_analysis=approved_analysis,
        framework_capabilities=capabilities,
        framework_source_context=source_context,
    )

    agent = TestGenerationAgent()
    response = agent.generate(request)

    return {
        "test_generation_output": response,
        "test_approval_status": "pending",
        "approved_generated_tests": [],
        "test_reviewer_feedback": None,
    }


def human_test_approval(state: QAWorkflowState):
    """Pause workflow and wait for generated test code approval."""

    generation_output = state.get("test_generation_output")

    if generation_output is None:
        raise ValueError("Test generation output is missing.")

    decision = interrupt({
        "message": "Review the generated Playwright test code.",
        "issue_key": state["issue_key"],
        "generation_result": generation_output.model_dump(mode="json"),
        "allowed_decisions": ["approve", "reject"],
    })

    if not isinstance(decision, dict):
        raise ValueError(
            "Test approval response must be a dictionary."
        )

    action = decision.get("decision")

    if action == "approve":
        if generation_output.status == "blocked":
            raise ValueError(
                "Cannot approve generated tests because generation is blocked."
            )

        if not generation_output.generated_tests:
            raise ValueError(
                "No generated tests are available for approval."
            )

        return {
            "test_approval_status": "approved",
            "approved_generated_tests": generation_output.generated_tests,
            "test_reviewer_feedback": None,
        }

    if action == "reject":
        return {
            "test_approval_status": "rejected",
            "approved_generated_tests": [],
            "test_reviewer_feedback": decision.get("feedback"),
        }

    raise ValueError(
        "Invalid decision. Choose 'approve' or 'reject'."
    )


def route_after_test_approval(state: QAWorkflowState):
    """Write tests only after human approval."""

    if state["test_approval_status"] == "approved":
        return "write_approved_tests"

    return END


def write_approved_tests(state: QAWorkflowState):
    """Write human-approved generated tests to their target files."""

    if state["test_approval_status"] != "approved":
        raise ValueError("Tests have not been approved.")

    approved_tests = state["approved_generated_tests"]

    written_files = TestFileWriter().write(approved_tests)

    if written_files:
        print("\n--- TEST FILE WRITING RESULT ---")

        for file_path in written_files:
            print(f"Written: {file_path}")
    else:
        print("\nNo new tests written. Existing tests were skipped.")

    return {}


def execute_approved_tests(state: QAWorkflowState):
    """Execute human-approved tests using pytest."""

    approved_tests = state["approved_generated_tests"]

    if not approved_tests:
        raise ValueError("No approved tests available for execution.")

    # Collect unique target file paths.
    test_paths = list(dict.fromkeys(
        test.file_path for test in approved_tests
    ))

    result = subprocess.run(
        [
            sys.executable,
            "-m",
            "pytest",
            *test_paths,
        ],
        cwd=Path.cwd(),
        capture_output=True,
        text=True,
    )

    output = result.stdout + "\n" + result.stderr

    passed_match = re.search(r"\b(\d+)\s+passed\b", output)
    failed_match = re.search(r"\b(\d+)\s+failed\b", output)

    execution_result = {
        "exit_code": result.returncode,
        "passed": int(passed_match.group(1)) if passed_match else 0,
        "failed": int(failed_match.group(1)) if failed_match else 0,
        "output": output,
    }

    print("\n--- TEST EXECUTION RESULT ---")
    print(output)

    return {
        "test_execution_result": execution_result
    }


def analyze_test_failures(state: QAWorkflowState):
    """Analyse failed pytest execution using the Failure Analysis Agent."""

    execution_result = state.get("test_execution_result")

    if execution_result is None:
        raise ValueError("Test execution result is missing.")

    if execution_result["exit_code"] == 0:
        raise ValueError(
            "Failure Analysis Agent should not run when tests pass."
        )

    approved_tests = state.get("approved_generated_tests", [])

    request = FailureAnalysisRequest(
        test_execution_result=execution_result,
        approved_generated_tests=[
            test.model_dump()
            for test in approved_tests
        ],
    )

    agent = FailureAnalysisAgent()
    analysis = agent.analyze(request)

    print("\n--- FAILURE ANALYSIS RESULT ---")
    print(analysis.model_dump_json(indent=2))

    return {
        "failure_analysis_output": analysis
    }


def route_after_test_execution(state: QAWorkflowState):
    """Invoke failure analysis only when pytest reports failure."""

    execution_result = state.get("test_execution_result")

    if execution_result is None:
        raise ValueError("Test execution result is missing.")

    if execution_result["exit_code"] == 0:
        return END

    return "failure_analysis"


def build_requirement_workflow():

    workflow = StateGraph(QAWorkflowState)

    workflow.add_node("fetch_requirement", fetch_requirement)
    workflow.add_node("analyze_requirement", analyze_requirement)
    workflow.add_node("human_approval", human_approval)
    workflow.add_node("handoff", handoff_approved_analysis)
    workflow.add_node("generate_tests", generate_tests)
    workflow.add_node("human_test_approval", human_test_approval)
    workflow.add_node("write_approved_tests", write_approved_tests)
    workflow.add_node("execute_approved_tests", execute_approved_tests)

    workflow.add_node(
        "failure_analysis",
        analyze_test_failures
    )

    workflow.add_edge(START, "fetch_requirement")
    workflow.add_edge("fetch_requirement", "analyze_requirement")
    workflow.add_edge("analyze_requirement", "human_approval")

    workflow.add_conditional_edges(
        "human_approval",
        route_after_approval,
        {
            "handoff": "handoff",
            END: END,
        }
    )

    workflow.add_edge("handoff", "generate_tests")
    workflow.add_edge("generate_tests", "human_test_approval")

    workflow.add_conditional_edges(
        "human_test_approval",
        route_after_test_approval,
        {
            "write_approved_tests": "write_approved_tests",
            END: END,
        }
    )

    workflow.add_edge(
        "write_approved_tests",
        "execute_approved_tests"
    )

    # Route based on the actual pytest exit code.
    workflow.add_conditional_edges(
        "execute_approved_tests",
        route_after_test_execution,
        {
            "failure_analysis": "failure_analysis",
            END: END,
        }
    )

    # End after the Failure Analysis Agent completes.
    workflow.add_edge("failure_analysis", END)

    checkpointer = MemorySaver()

    return workflow.compile(checkpointer=checkpointer)
