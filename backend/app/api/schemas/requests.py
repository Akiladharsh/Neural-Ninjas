from pydantic import BaseModel, Field, field_validator, model_validator

from app.domain.enums import ReviewAction


class QARequest(BaseModel):
    question: str = Field(min_length=3, max_length=1000)

    @field_validator("question")
    @classmethod
    def require_nonblank_question(cls, value: str) -> str:
        normalized = value.strip()
        if not normalized:
            raise ValueError("question cannot be blank.")
        return normalized


class RegulatoryQARequest(QARequest):
    document_id: str | None = None


class PIIScanRequest(BaseModel):
    records: list[dict[str, str | int | float | bool | None]]


class ReviewRequest(BaseModel):
    action: ReviewAction
    edited_payload: dict[str, str] | None = None
    comment: str = Field(min_length=1, max_length=2000)
    actor: str = Field(min_length=1, max_length=200)

    @field_validator("comment", "actor")
    @classmethod
    def require_nonblank_text(cls, value: str) -> str:
        normalized = value.strip()
        if not normalized:
            raise ValueError("Value cannot be blank.")
        return normalized

    @model_validator(mode="after")
    def require_edit_payload(self) -> "ReviewRequest":
        if self.action == ReviewAction.EDIT and not self.edited_payload:
            raise ValueError("edited_payload is required for edit action.")
        if self.action != ReviewAction.EDIT and self.edited_payload:
            raise ValueError("edited_payload is only accepted for edit action.")
        return self
