
import os

from google import genai
from google.genai import types

from models.requirement import RequirementInput
from models.requirement_analysis import (
    RequirementAnalysisResponse,
    RequirementAnalysis,
    TestScenario,
)


class RequirementAnalysisAgent:

    def __init__(self):
        api_key = os.getenv("GEMINI_API_KEY")

        if not api_key:
            raise ValueError(
                "GEMINI_API_KEY is missing. Check your .env configuration."
            )

        self.client = genai.Client(
            api_key=api_key,
            http_options=types.HttpOptions(
                api_version="v1beta"
            )
        )

        self.model_name = os.getenv(
            "GEMINI_MODEL",
            "gemini-3-flash-preview"
        )

    def analyze(
        self,
        requirement: RequirementInput
    ) -> RequirementAnalysis:

        all_criteria = "\n".join(
            f"{index}. {criterion}"
            for index, criterion in enumerate(
                requirement.acceptance_criteria,
                start=1
            )
        )

        prompt = f"""
You are a software testing requirement analysis agent.

Your task is to analyse the COMPLETE Jira requirement and
generate appropriate test scenarios covering all acceptance
criteria.

Jira issue key: {requirement.issue_key}
Requirement summary: {requirement.summary}
User story: {requirement.user_story}

Acceptance criteria:
{all_criteria}

Responsibilities:

1. Analyse the user story and ALL acceptance criteria together.
2. Generate sufficient test scenarios to cover the stated
   requirements.
3. A scenario may cover one or more acceptance criteria.
4. Generate multiple scenarios for a criterion when necessary
   to verify materially different expected behaviours.
5. Avoid duplicate or redundant scenarios.
6. Provide a clear and concise title for each scenario.
7. Identify only the preconditions necessary to execute
   each scenario.
8. Describe expected outcomes using the complete requirement
   as the source of truth.
9. Identify genuine requirement ambiguities, missing information,
   and conflicts across the complete requirement.
10. For every scenario, identify the acceptance criteria
    that it covers.
11. Use the original 1-based acceptance criteria indexes.
12. An acceptance criterion may be covered by multiple scenarios.
13. Ensure every acceptance criterion is covered by at least
    one scenario.

Analysis rules:

- Consider every acceptance criterion when generating scenarios.
- Do not restrict analysis to individual criteria in isolation.
- Do not invent application behaviour, business rules, or
  expected outcomes.
- Do not assume that an unspecified feature is required.
- Do not generate scenarios for behaviour that is not supported
  by the stated requirement.
- Ensure the generated scenarios collectively cover all
  acceptance criteria.
- Every scenario must include covered_acceptance_criteria.
- Return covered_acceptance_criteria as a list of integers.
- Use only valid acceptance criteria indexes.
- Do not omit any acceptance criterion from scenario coverage.

Ambiguity rules:

- Report an ambiguity only when the requirement allows multiple
  materially different interpretations of expected behaviour.
- Do not treat implementation or UI design choices as ambiguities
  when they do not prevent verification of the expected outcome.
- Do not require the requirement to specify technical details
  that are not necessary to test the stated behaviour.

Missing information rules:

- Report missing information only when it is necessary to define
  or verify the expected outcome.
- Check all acceptance criteria before reporting information
  as missing.
- Do not report optional features as missing requirements.
- Do not assume that notifications, animations, messages, or
  other additional UI behaviour are required unless specified.
- Do not introduce hypothetical edge cases, race conditions,
  or additional business rules as missing information.
- If an edge case is not covered by the requirement, do not
  automatically classify it as a requirement gap.

Conflict rules:

- Report a conflict only when two or more stated requirements
  contradict each other.
- Do not interpret missing details as conflicts.

Important:

- Keep findings concise and directly supported by the requirements.
- If no genuine ambiguity, missing information, or conflict exists,
  return an empty list for that category.
- Do not manufacture findings just to populate a response.
- Return scenarios with title, preconditions, expected outcome,
  and covered_acceptance_criteria.
- Do not generate scenario IDs. They will be assigned by Python.

Return only the structured response matching the supplied schema.
"""

        response = self.client.models.generate_content(
            model=self.model_name,
            contents=prompt,
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
                response_schema=RequirementAnalysisResponse,
                temperature=0,
            ),
        )

        if not response.text:
            raise ValueError("Gemini returned an empty response.")

        # Validate Gemini's structured response using Pydantic.
        analysis_response = (
            RequirementAnalysisResponse.model_validate_json(
                response.text
            )
        )

        # Validate acceptance criteria coverage.
        criteria_count = len(requirement.acceptance_criteria)

        covered_criteria = set()

        for scenario in analysis_response.scenarios:

            scenario_criteria = (
                scenario.covered_acceptance_criteria
            )

            # Check for duplicate indexes within a scenario.
            if len(scenario_criteria) != len(set(scenario_criteria)):
                raise ValueError(
                    f"Scenario '{scenario.title}' contains duplicate "
                    "acceptance criteria indexes."
                )

            # Check that all indexes are valid.
            invalid_indexes = [
                index
                for index in scenario_criteria
                if index < 1 or index > criteria_count
            ]

            if invalid_indexes:
                raise ValueError(
                    f"Scenario '{scenario.title}' contains invalid "
                    f"acceptance criteria indexes: {invalid_indexes}"
                )

            covered_criteria.update(scenario_criteria)

        # Check whether any acceptance criteria remain uncovered.
        all_criteria = set(range(1, criteria_count + 1))

        uncovered_criteria = all_criteria - covered_criteria

        if uncovered_criteria:
            raise ValueError(
                "Some acceptance criteria are not covered by any "
                f"scenario: {sorted(uncovered_criteria)}"
            )

        # Generate scenario IDs and map Gemini's drafts
        # into the final TestScenario model.
        scenarios = [
            TestScenario(
                scenario_id=f"{requirement.issue_key}-TS-{index:03d}",
                title=scenario.title,
                preconditions=scenario.preconditions,
                expected_outcome=scenario.expected_outcome,
                covered_acceptance_criteria=(
                    scenario.covered_acceptance_criteria
                ),
            )
            for index, scenario in enumerate(
                analysis_response.scenarios,
                start=1
            )
        ]

        # Attach trusted Jira metadata using Python.
        return RequirementAnalysis(
            issue_key=requirement.issue_key,
            requirement_summary=requirement.summary,
            related_acceptance_criteria=requirement.acceptance_criteria,
            scenarios=scenarios,
            ambiguities=analysis_response.ambiguities,
            missing_information=analysis_response.missing_information,
            potential_conflicts=analysis_response.potential_conflicts,
        )
