
from integrations.jira.jira_client import JiraClient
from integrations.jira.jira_parser import parse_requirement


def test_parse_jira_requirement():

    client = JiraClient()

    issue = client.get_issue("SCRUM-5")

    requirement = parse_requirement(issue)

    print("\n--- NORMALIZED REQUIREMENT ---")
    print(requirement.model_dump_json(indent=2))

    assert requirement.issue_key == "SCRUM-5"
    assert requirement.summary == "Add a product to the shopping cart"
    assert requirement.user_story
    assert len(requirement.acceptance_criteria) == 5
