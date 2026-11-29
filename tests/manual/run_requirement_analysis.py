
import argparse
from dotenv import load_dotenv

from integrations.requirements.requirement_service import RequirementService
from agents.requirement_agent.requirement_analysis_agent import (
    RequirementAnalysisAgent,
)

load_dotenv()


def main():

    parser = argparse.ArgumentParser(
        description="Run requirement analysis for a Jira issue."
    )

    parser.add_argument(
        "issue_key",
        help="Jira issue key, for example PROJ-123"
    )

    args = parser.parse_args()

    # Fetch the complete Jira requirement.
    requirement = RequirementService().get_requirement(args.issue_key)

    # Invoke the Requirement Analysis Agent.
    agent = RequirementAnalysisAgent()
    result = agent.analyze(requirement)

    print("\n--- REQUIREMENT ANALYSIS RESULT ---")
    print(result.model_dump_json(indent=2))


if __name__ == "__main__":
    main()
