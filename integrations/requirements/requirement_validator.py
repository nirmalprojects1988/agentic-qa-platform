from pydantic import BaseModel, Field
from pydantic import BaseModel, Field

from models.requirement import RequirementInput


class RequirementValidationResult(BaseModel):
    is_valid: bool
    errors: list[str] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)


class RequirementValidator:

    @staticmethod
    def validate(
        requirement: RequirementInput
    ) -> RequirementValidationResult:

        errors = []

        # Validate Jira issue key
        if not requirement.issue_key.strip():
            errors.append("Jira issue key is missing.")

        # Validate summary
        if not requirement.summary.strip():
            errors.append("Requirement summary is missing.")

        # Validate user story
        if not requirement.user_story.strip():
            errors.append("User story is missing.")

        # Validate acceptance criteria
        if not requirement.acceptance_criteria:
            errors.append("Acceptance criteria are missing.")

        for index, criterion in enumerate(
            requirement.acceptance_criteria, start=1
        ):
            if not criterion.strip():
                errors.append(
                    f"Acceptance criterion {index} is empty."
                )

        return RequirementValidationResult(
            is_valid=len(errors) == 0,
            errors=errors
        )