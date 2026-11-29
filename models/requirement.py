
from pydantic import BaseModel, Field


class RequirementInput(BaseModel):
    issue_key: str
    summary: str
    user_story: str
    acceptance_criteria: list[str] = Field(min_length=1)
