
import os
import argparse
import requests
from integrations.jira.issue_key_validator import validate_issue_key
from dotenv import load_dotenv
from requests.auth import HTTPBasicAuth


load_dotenv()


class JiraClient:

    def __init__(self):
        self.base_url = os.getenv("JIRA_BASE_URL")
        self.email = os.getenv("JIRA_EMAIL")
        self.api_token = os.getenv("JIRA_API_TOKEN")

        if not all([self.base_url, self.email, self.api_token]):
            raise ValueError(
                "Missing Jira configuration. Check JIRA_BASE_URL, "
                "JIRA_EMAIL and JIRA_API_TOKEN in .env"
            )

        self.base_url = self.base_url.rstrip("/")

    def get_issue(self, issue_key: str) -> dict:
        issue_key = validate_issue_key(issue_key)
        url = f"{self.base_url}/rest/api/3/issue/{issue_key}"

        response = requests.get(
            url,
            auth=HTTPBasicAuth(self.email, self.api_token),
            headers={"Accept": "application/json"},
            params={"expand": "names,schema"},
            timeout=20
        )

        response.raise_for_status()
        return response.json()


if __name__ == "__main__":

    parser = argparse.ArgumentParser(
        description="Fetch a Jira issue by its issue key."
    )

    parser.add_argument(
        "issue_key",
        help="Jira issue key, e.g. SCRUM-5"
    )

    args = parser.parse_args()

    client = JiraClient()
    issue = client.get_issue(args.issue_key)

    fields = issue.get("fields", {})

    print("\n--- JIRA ISSUE ---")
    print(f"Issue Key : {issue.get('key')}")
    print(f"Summary   : {fields.get('summary')}")
    print(f"Status    : {fields.get('status', {}).get('name')}")
