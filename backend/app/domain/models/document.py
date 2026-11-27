from datetime import UTC, datetime

from pydantic import BaseModel, Field


class RegulatoryDocument(BaseModel):
    id: str
    filename: str
    content_hash: str
    uploaded_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
