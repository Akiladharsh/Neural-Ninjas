from pydantic import BaseModel, Field, model_validator

from app.domain.enums import ReviewAction


class ReviewRequest(BaseModel):
    action: ReviewAction
    edited_payload: dict[str, str] | None = None
    comment: str = Field(min_length=1, max_length=2000)
    actor: str = Field(min_length=1, max_length=200)

    @model_validator(mode="after")
    def require_edit_payload(self) -> "ReviewRequest":
        if self.action == ReviewAction.EDIT and not self.edited_payload:
            raise ValueError("edited_payload is required for edit action.")
        if self.action != ReviewAction.EDIT and self.edited_payload:
            raise ValueError("edited_payload is only accepted for edit action.")
        return self
