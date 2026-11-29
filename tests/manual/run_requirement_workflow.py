
import argparse

from dotenv import load_dotenv
from langgraph.types import Command

from workflows.requirement_workflow import build_requirement_workflow

load_dotenv()


def request_approval(
    app,
    config: dict,
    stage: str,
    output,
):
    """Display workflow output and resume after human approval."""

    print(f"\n--- {stage} APPROVAL REQUIRED ---")

    if hasattr(output, "model_dump_json"):
        print(output.model_dump_json(indent=2))
    else:
        print(output)

    decision = input(
        "\nEnter your decision (approve/reject): "
    ).strip().lower()

    feedback = None

    if decision == "reject":
        feedback = input(
            "Enter rejection feedback: "
        ).strip()

    if decision not in ("approve", "reject"):
        raise ValueError(
            "Invalid decision. Choose 'approve' or 'reject'."
        )

    return app.invoke(
        Command(
            resume={
                "decision": decision,
                "feedback": feedback,
            }
        ),
        config=config,
    )


def main():

    parser = argparse.ArgumentParser(
        description="Run the Agentic QA requirement workflow."
    )

    parser.add_argument(
        "issue_key",
        help="Jira issue key, for example SCRUM-5"
    )

    args = parser.parse_args()

    app = build_requirement_workflow()

    config = {
        "configurable": {
            "thread_id": args.issue_key
        }
    }

    initial_state = {
        "issue_key": args.issue_key,
        "criterion_index": 0,
        "requirement": None,

        "analysis_output": None,
        "analysis_version": 0,

        "approval_status": "pending",
        "approved_analysis": None,
        "approved_analysis_version": None,
        "reviewer_feedback": None,

        "test_generation_output": None,

        "test_approval_status": "pending",
        "approved_generated_tests": [],
        "test_reviewer_feedback": None,
    }

    # Start workflow. It pauses at requirement approval.
    app.invoke(initial_state, config=config)

    snapshot = app.get_state(config)

    analysis = snapshot.values.get("analysis_output")

    if analysis is None:
        raise ValueError(
            "Workflow paused without requirement analysis output."
        )

    # First human approval: requirement analysis.
    result = request_approval(
        app,
        config,
        "REQUIREMENT ANALYSIS",
        analysis,
    )

    print("\n--- REQUIREMENT APPROVAL RESULT ---")
    print("Status:", result.get("approval_status"))

    if result.get("approval_status") != "approved":
        print("Requirement analysis was not approved.")
        print("Feedback:", result.get("reviewer_feedback"))
        return

    print("\nRequirement analysis approved.")

    # After first approval, the graph generates tests and pauses
    # at the second human approval.
    snapshot = app.get_state(config)

    if "human_test_approval" not in snapshot.next:
        print("\nWorkflow did not reach test approval.")
        print("Next nodes:", snapshot.next)
        return

    generation_output = snapshot.values.get(
        "test_generation_output"
    )

    if generation_output is None:
        raise ValueError(
            "Workflow paused without test generation output."
        )

    # Second human approval: generated executable test code.
    result = request_approval(
        app,
        config,
        "GENERATED TEST CODE",
        generation_output,
    )

    print("\n--- TEST GENERATION APPROVAL RESULT ---")
    print("Status:", result.get("test_approval_status"))

    if result.get("test_approval_status") == "approved":
        print(
            "Generated tests approved:",
            len(result.get("approved_generated_tests", []))
        )
        print(
            "Approved test code is available in workflow state."
        )

    else:
        print("Generated tests were rejected.")
        print(
            "Feedback:",
            result.get("test_reviewer_feedback")
        )


if __name__ == "__main__":
    main()
