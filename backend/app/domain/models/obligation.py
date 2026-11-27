from datetime import date

from pydantic import BaseModel, Field


class Citation(BaseModel):
    document_name: str
    clause_reference: str
    source_text: str
    page_number: int | None = None


class Obligation(BaseModel):
    id: str
    source_document_id: str
    summary: str
    action_required: str
    responsible_party: str
    deadline: date | None = None
    citation: Citation
    confidence: float = Field(ge=0, le=1)
