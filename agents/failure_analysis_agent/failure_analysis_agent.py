
import json
import os

from google import genai
from google.genai import types

from models.failure_analysis import (
    FailureAnalysisRequest,
    FailureAnalysisResponse,
)


class FailureAnalysisAgent:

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
        request: FailureAnalysisRequest
    ) -> FailureAnalysisResponse:

        execution_result = json.dumps(
            request.test_execution_result,
            indent=2
        )

        approved_tests = json.dumps(
            request.approved_generated_tests,
            indent=2
        )

        prompt = f"""
You are a senior QA automation engineer responsible for
analysing automated test execution failures.

Your responsibility is to diagnose failures using the
available execution evidence.

TEST EXECUTION RESULT:

{execution_result}


APPROVED TEST CODE:

{approved_tests}


DIAGNOSTIC RESPONSIBILITIES:

1. Identify the failed test and the failure location.
2. Examine the pytest traceback and assertion details.
3. Identify expected and actual values when available.
4. Determine the most likely category of failure.
5. Explain the evidence supporting your diagnosis.
6. Recommend what a human should investigate next.


FAILURE CATEGORIES:

1. test_issue:
   The test implementation may be incorrect.
   Examples: incorrect assertion, locator, test data,
   test logic, or synchronization.

2. framework_issue:
   The automation framework may be responsible.
   Examples: page object implementation, fixture,
   helper method, or framework configuration.

3. environment_issue:
   The execution environment may be responsible.
   Examples: browser, network, unavailable service,
   configuration, or dependency problems.

4. application_issue:
   The application may be behaving differently from
   the expected behaviour defined by the test.

5. undetermined:
   The available evidence is insufficient to identify
   the likely source of failure.


IMPORTANT DIAGNOSTIC RULES:

- Never assume every test failure is an application defect.
- Do not classify a failure as an application issue merely
  because an assertion failed.
- Distinguish observed facts from suspected causes.
- Base your diagnosis on the supplied execution output
  and approved test code.
- Do not invent missing evidence.
- If multiple causes are plausible, explain the uncertainty.
- If the evidence is insufficient, use undetermined.
- Do not claim a root cause has been confirmed unless
  the supplied evidence establishes it.


BOUNDARIES:

- Do not modify test code.
- Do not modify framework code.
- Do not execute tests.
- Do not generate replacement tests.
- Do not attempt automatic repairs.
- Recommend investigation steps for human review.

Return only a structured response matching the supplied schema.
"""

        response = self.client.models.generate_content(
            model=self.model_name,
            contents=prompt,
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
                response_schema=FailureAnalysisResponse,
                temperature=0,
            ),
        )

        if not response.text:
            raise ValueError(
                "Gemini returned an empty failure analysis response."
            )

        return FailureAnalysisResponse.model_validate_json(
            response.text
        )
