import pytest

from integrations.jira.issue_key_validator import (
    validate_issue_key,
    InvalidIssueKeyError
)


def test_valid_issue_key():
    assert validate_issue_key("SCRUM-5") == "SCRUM-5"


def test_lowercase_issue_key_is_normalized():
    assert validate_issue_key("scrum-5") == "SCRUM-5"


def test_issue_key_with_whitespace_is_normalized():
    assert validate_issue_key(" SCRUM-5 ") == "SCRUM-5"


@pytest.mark.parametrize(
    "issue_key",
    [
        "",
        "   ",
        "SCRUM_5",
        "SCRUM-ABC",
        "SCRUM-",
        "-5",
        "SCRUM 5",
        "SCRUM--5"
    ]
)
def test_invalid_issue_key(issue_key):
    with pytest.raises(InvalidIssueKeyError):
        validate_issue_key(issue_key)


def test_non_string_issue_key():
    with pytest.raises(InvalidIssueKeyError):
        validate_issue_key(123)