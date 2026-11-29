from integrations.jira.jira_client import JiraClient
from integrations.jira.jira_parser import parse_requirement
from integrations.requirements.requirement_validator import RequirementValidator


class RequirementService:

    def __init__(self):
        self.jira_client = JiraClient()

    def get_requirement(self, issue_key: str):

        # Fetch actual Jira issue
        issue = self.jira_client.get_issue(issue_key)

        # Parse Jira response
        requirement = parse_requirement(issue)

        # Validate requirement
        validation = RequirementValidator.validate(requirement)

        if not validation.is_valid:
            raise ValueError(
                "Requirement validation failed: "
                + "; ".join(validation.errors)
            )

        return requirement