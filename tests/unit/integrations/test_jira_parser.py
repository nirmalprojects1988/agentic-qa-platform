
import pytest

from integrations.jira.jira_parser import parse_requirement


def create_jira_issue(description_content):
    """Build a controlled Jira issue with an ADF description."""

    return {
        "key": "SCRUM-TEST",
        "fields": {
            "summary": "Test shopping cart requirement",
            "description": {
                "type": "doc",
                "version": 1,
                "content": description_content
            }
        }
    }


def create_valid_adf():
    """Return a valid ADF description."""

    return [
        {
            "type": "heading",
            "content": [{"type": "text", "text": "User story"}]
        },
        {
            "type": "paragraph",
            "content": [
                {
                    "type": "text",
                    "text": "As a customer, I want to add a product to my cart."
                }
            ]
        },
        {
            "type": "heading",
            "content": [{"type": "text", "text": "Acceptance criteria"}]
        },
        {
            "type": "orderedList",
            "content": [
                {
                    "type": "listItem",
                    "content": [
                        {
                            "type": "paragraph",
                            "content": [
                                {"type": "text", "text": "Product appears in cart."}
                            ]
                        }
                    ]
                },
                {
                    "type": "listItem",
                    "content": [
                        {
                            "type": "paragraph",
                            "content": [
                                {"type": "text", "text": "Cart quantity is one."}
                            ]
                        }
                    ]
                }
            ]
        }
    ]


def test_parse_valid_jira_requirement():
    issue = create_jira_issue(create_valid_adf())

    requirement = parse_requirement(issue)

    assert requirement.issue_key == "SCRUM-TEST"
    assert requirement.summary == "Test shopping cart requirement"
    assert requirement.user_story == (
        "As a customer, I want to add a product to my cart."
    )
    assert len(requirement.acceptance_criteria) == 2
    assert requirement.acceptance_criteria[0] == "Product appears in cart."
    assert requirement.acceptance_criteria[1] == "Cart quantity is one."


def test_parse_requirement_with_missing_description():
    issue = {
        "key": "SCRUM-TEST",
        "fields": {
            "summary": "Test shopping cart requirement",
            "description": None
        }
    }

    with pytest.raises(ValueError, match="description is missing or invalid"):
        parse_requirement(issue)


def test_parse_requirement_with_missing_user_story():
    content = [
        {
            "type": "heading",
            "content": [
                {"type": "text", "text": "Acceptance criteria"}
            ]
        },
        {
            "type": "orderedList",
            "content": [
                {
                    "type": "listItem",
                    "content": [
                        {
                            "type": "paragraph",
                            "content": [
                                {"type": "text", "text": "Product appears in cart."}
                            ]
                        }
                    ]
                }
            ]
        }
    ]

    issue = create_jira_issue(content)

    with pytest.raises(ValueError, match="User story section is missing or empty"):
        parse_requirement(issue)


def test_parse_requirement_with_missing_acceptance_criteria():
    content = [
        {
            "type": "heading",
            "content": [{"type": "text", "text": "User story"}]
        },
        {
            "type": "paragraph",
            "content": [
                {"type": "text", "text": "As a customer, I want to add a product."}
            ]
        }
    ]

    issue = create_jira_issue(content)

    with pytest.raises(
        ValueError,
        match="Acceptance criteria section is missing or empty"
    ):
        parse_requirement(issue)


def test_parse_requirement_with_empty_acceptance_criteria():
    content = [
        {
            "type": "heading",
            "content": [{"type": "text", "text": "User story"}]
        },
        {
            "type": "paragraph",
            "content": [
                {"type": "text", "text": "As a customer, I want to add a product."}
            ]
        },
        {
            "type": "heading",
            "content": [{"type": "text", "text": "Acceptance criteria"}]
        },
        {
            "type": "orderedList",
            "content": []
        }
    ]

    issue = create_jira_issue(content)

    with pytest.raises(
        ValueError,
        match="Acceptance criteria section is missing or empty"
    ):
        parse_requirement(issue)
