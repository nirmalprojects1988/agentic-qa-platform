import os
import pytest

from integrations.requirements.requirement_service import RequirementService


def test_fetch_and_validate_real_jira_requirement():

    issue_key = os.getenv("JIRA_TEST_ISSUE_KEY")

    if not issue_key:
        pytest.skip("Set JIRA_TEST_ISSUE_KEY to run this integration test.")

    service = RequirementService()
    requirement = service.get_requirement(issue_key)

    assert requirement.issue_key == issue_key.strip().upper()
    assert requirement.summary
    assert requirement.user_story
    assert len(requirement.acceptance_criteria) > 0