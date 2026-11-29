
import json
import os

from google import genai
from google.genai import types

from models.test_generation import (
    TestGenerationRequest,
    TestGenerationResponse,
)


class TestGenerationAgent:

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

    def generate(
        self,
        request: TestGenerationRequest
    ) -> TestGenerationResponse:

        approved_analysis = request.approved_analysis

        scenarios = [
            scenario.model_dump()
            for scenario in approved_analysis.scenarios
        ]

        framework_capabilities = json.dumps(
            request.framework_capabilities,
            indent=2
        )

        framework_source_context = json.dumps(
            request.framework_source_context,
            indent=2
        )

        approved_scenario_ids = {
            scenario.scenario_id
            for scenario in approved_analysis.scenarios
        }

        prompt = f"""
You are a senior QA automation engineer responsible for
generating Playwright Python tests.

Your task is to convert the supplied HUMAN-APPROVED test
scenarios into executable Playwright Python test scripts.

Approved Jira requirement:

Issue key: {approved_analysis.issue_key}

Requirement summary:
{approved_analysis.requirement_summary}

Related acceptance criteria:
{json.dumps(approved_analysis.related_acceptance_criteria, indent=2)}

Approved test scenarios:
{json.dumps(scenarios, indent=2)}

Existing framework capability inventory:
{framework_capabilities}

Existing framework source code:
{framework_source_context}


RESPONSIBILITIES:

1. Analyse every approved test scenario.
2. Identify appropriate existing page objects, methods,
   and pytest fixtures.
3. Generate Playwright Python test scripts using the
   existing framework.
4. Reuse existing framework methods wherever applicable.
5. Include necessary imports in generated scripts.
6. Follow existing pytest conventions.
7. Map every generated test to its original scenario_id.
8. Report framework functionality that is genuinely missing.
9. Report an explicit generation outcome for EVERY approved
   scenario.


FRAMEWORK REUSE RULES:

- Treat the supplied framework inventory and source code as
  the source of truth.
- Do not invent page objects, methods, fixtures, or utilities.
- Do not assume that a method exists just because its name
  sounds appropriate.
- Verify method usage against the supplied source code.
- Respect actual method parameters and return types.
- Account for inherited methods when selecting page objects.
- Reuse the existing app_page fixture when appropriate.
- Do not create unnecessary duplicate page objects.
- Do not modify existing framework classes.


TEST GENERATION RULES:

- Generate valid Python code compatible with pytest and
  Playwright sync API.
- Use the existing framework architecture.
- Follow existing test naming conventions where possible.
- Use assertions that verify the scenario's expected outcome.
- Do not invent application behaviour or expected results.
- Do not introduce unsupported selectors or locators.
- Do not use arbitrary sleep statements as synchronization.
- Do not generate tests for behaviour outside the approved
  scenarios.
- Include scenario IDs in the generated test mapping.
- Prefer readable, maintainable test code.


SCENARIO OUTCOME RULES:

Every approved scenario MUST have exactly one entry in
scenario_outcomes.

Use these statuses:

1. generated:
   - A usable test script has been generated for the scenario.
   - At least one generated test must reference its scenario_id.

2. blocked:
   - The scenario cannot be implemented because a required
     framework capability is unavailable.
   - Explain the reason.
   - Report the corresponding missing capability.
   - Associate the scenario_id with that missing capability.

3. failed:
   - Test generation was attempted but a usable test could
     not be produced.
   - Explain the reason.
   - Do not classify a generation failure as a missing
     framework capability unless that is genuinely the cause.

Additional rules:

- Every scenario_id must come from the approved scenarios.
- Do not omit any approved scenario from scenario_outcomes.
- Do not report the same scenario more than once.
- Do not mark a scenario as generated if no test was produced.
- Do not generate tests for scenarios marked blocked or failed.
- A scenario may have multiple generated tests if necessary.
- Do not manufacture successful outcomes just to complete
  the response.


OVERALL RESPONSE STATUS:

- completed:
  All approved scenarios have generated tests.

- partially_completed:
  Some scenarios have generated tests, while others are
  blocked or failed.

- blocked:
  No approved scenario has a generated test.


MISSING CAPABILITY RULES:

- If an approved scenario requires framework functionality
  that is unavailable, report it.
- Do not silently create a missing framework method.
- Do not pretend an unavailable capability exists.
- Suggest an extension only when there is a clear reason.
- Associate missing capabilities with the relevant scenario IDs.


IMPORTANT BOUNDARIES:

- Do not write generated code to the filesystem.
- Do not execute generated tests.
- Do not modify framework source code.
- Do not change approved requirement scenarios.
- Return generated code as text only.
- Every generated test must reference a valid approved
  scenario_id.
- Every approved scenario must have exactly one outcome.
- Return only the structured response matching the supplied schema.
"""

        response = self.client.models.generate_content(
            model=self.model_name,
            contents=prompt,
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
                response_schema=TestGenerationResponse,
                temperature=0,
            ),
        )

        if not response.text:
            raise ValueError(
                "Gemini returned an empty test generation response."
            )

        generation_response = (
            TestGenerationResponse.model_validate_json(
                response.text
            )
        )

        self._validate_generation_response(
            generation_response,
            approved_scenario_ids
        )

        return generation_response

    @staticmethod
    def _validate_generation_response(
        response: TestGenerationResponse,
        approved_scenario_ids: set[str]
    ) -> None:

        # 1. Validate scenario outcomes.
        outcome_ids = [
            outcome.scenario_id
            for outcome in response.scenario_outcomes
        ]

        unknown_outcome_ids = (
            set(outcome_ids) - approved_scenario_ids
        )

        if unknown_outcome_ids:
            raise ValueError(
                "Gemini returned outcomes for unknown scenario IDs: "
                f"{sorted(unknown_outcome_ids)}"
            )

        duplicate_outcome_ids = {
            scenario_id
            for scenario_id in outcome_ids
            if outcome_ids.count(scenario_id) > 1
        }

        if duplicate_outcome_ids:
            raise ValueError(
                "Gemini returned multiple outcomes for scenarios: "
                f"{sorted(duplicate_outcome_ids)}"
            )

        missing_outcome_ids = (
            approved_scenario_ids - set(outcome_ids)
        )

        if missing_outcome_ids:
            raise ValueError(
                "Gemini did not return outcomes for all approved "
                "scenarios. Missing: "
                f"{sorted(missing_outcome_ids)}"
            )

        outcomes_by_id = {
            outcome.scenario_id: outcome
            for outcome in response.scenario_outcomes
        }

        # 2. Validate generated tests.
        generated_test_ids = {
            test.scenario_id
            for test in response.generated_tests
        }

        unknown_test_ids = (
            generated_test_ids - approved_scenario_ids
        )

        if unknown_test_ids:
            raise ValueError(
                "Gemini generated tests for unknown scenario IDs: "
                f"{sorted(unknown_test_ids)}"
            )

        for test in response.generated_tests:

            outcome = outcomes_by_id[test.scenario_id]

            if outcome.status != "generated":
                raise ValueError(
                    f"Scenario {test.scenario_id} has generated "
                    f"test code but its outcome is '{outcome.status}'."
                )

            if not test.code.strip():
                raise ValueError(
                    f"Generated test for scenario "
                    f"{test.scenario_id} contains empty code."
                )

        # 3. Every generated scenario must have test code.
        for scenario_id, outcome in outcomes_by_id.items():

            if outcome.status == "generated":
                if scenario_id not in generated_test_ids:
                    raise ValueError(
                        f"Scenario {scenario_id} is marked generated "
                        "but no test code was returned."
                    )

            elif outcome.status in ("blocked", "failed"):

                if scenario_id in generated_test_ids:
                    raise ValueError(
                        f"Scenario {scenario_id} is marked "
                        f"'{outcome.status}' but generated test code "
                        "was also returned."
                    )

                if not outcome.reason or not outcome.reason.strip():
                    raise ValueError(
                        f"Scenario {scenario_id} is marked "
                        f"'{outcome.status}' without an explanation."
                    )

        # 4. Validate missing capability references.
        blocked_scenario_ids = {
            scenario_id
            for scenario_id, outcome in outcomes_by_id.items()
            if outcome.status == "blocked"
        }

        capability_scenario_ids = set()

        for capability in response.missing_capabilities:

            unknown_ids = (
                set(capability.related_scenario_ids)
                - approved_scenario_ids
            )

            if unknown_ids:
                raise ValueError(
                    "Missing capability references unknown scenario "
                    f"IDs: {sorted(unknown_ids)}"
                )

            capability_scenario_ids.update(
                capability.related_scenario_ids
            )

        blocked_without_capability = (
            blocked_scenario_ids - capability_scenario_ids
        )

        if blocked_without_capability:
            raise ValueError(
                "Blocked scenarios have no associated missing "
                "capability: "
                f"{sorted(blocked_without_capability)}"
            )

        # 5. Validate overall response status.
        generated_count = len(generated_test_ids)

        if generated_count == len(approved_scenario_ids):
            expected_status = "completed"

        elif generated_count > 0:
            expected_status = "partially_completed"

        else:
            expected_status = "blocked"

        if response.status != expected_status:
            raise ValueError(
                "Inconsistent overall generation status. "
                f"Expected '{expected_status}', "
                f"received '{response.status}'."
            )
