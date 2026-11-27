from pydantic import BaseModel


class PolicySection(BaseModel):
    id: str
    title: str
    text: str
