
from pydantic import ValidationError

from models.requirement import RequirementInput


def extract_text(node: dict) -> str:
    """Recursively extract text from Jira ADF nodes."""

    if node.get("type") == "text":
        return node.get("text", "")

    return "".join(
        extract_text(child)
        for child in node.get("content", [])
    )


def parse_requirement(issue: dict) -> RequirementInput:
    """Convert a Jira issue response into normalized requirement data."""

    fields = issue.get("fields", {})
    description = fields.get("description")

    if not isinstance(description, dict):
        raise ValueError("Jira issue description is missing or invalid.")

    content = description.get("content", [])

    user_story = []
    acceptance_criteria = []

    current_section = None

    for node in content:

        if node.get("type") == "heading":
            heading = extract_text(node).strip().lower()

            if heading == "user story":
                current_section = "user_story"
            elif heading == "acceptance criteria":
                current_section = "acceptance_criteria"
            else:
                current_section = None

            continue

        if current_section == "user_story":
            if node.get("type") == "paragraph":
                text = extract_text(node).strip()
                if text:
                    user_story.append(text)

        elif current_section == "acceptance_criteria":
            if node.get("type") in ("orderedList", "bulletList"):
                for item in node.get("content", []):
                    if item.get("type") == "listItem":
                        text = extract_text(item).strip()
                        if text:
                            acceptance_criteria.append(text)

    if not user_story:
        raise ValueError("User story section is missing or empty.")

    if not acceptance_criteria:
        raise ValueError("Acceptance criteria section is missing or empty.")

    try:
        return RequirementInput(
            issue_key=issue.get("key", ""),
            summary=fields.get("summary", ""),
            user_story=" ".join(user_story),
            acceptance_criteria=acceptance_criteria
        )
    except ValidationError as exc:
        raise ValueError(
            f"Jira requirement data failed validation: {exc}"
        ) from exc
