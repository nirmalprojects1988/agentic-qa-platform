import re


class InvalidIssueKeyError(ValueError):
    """Raised when a Jira issue key has an invalid format."""


ISSUE_KEY_PATTERN = re.compile(r"^[A-Z][A-Z0-9]*-\d+$")


def validate_issue_key(issue_key: str) -> str:
    """
    Normalize and validate a Jira issue key.

    Returns the normalized key if valid.
    Raises InvalidIssueKeyError otherwise.
    """

    if not isinstance(issue_key, str):
        raise InvalidIssueKeyError(
            "Jira issue key must be a string."
        )

    normalized_key = issue_key.strip().upper()

    if not normalized_key:
        raise InvalidIssueKeyError(
            "Jira issue key cannot be empty."
        )

    if not ISSUE_KEY_PATTERN.fullmatch(normalized_key):
        raise InvalidIssueKeyError(
            f"Invalid Jira issue key '{issue_key}'. "
            "Expected format: PROJECT-123, for example SCRUM-5."
        )

    return normalized_key