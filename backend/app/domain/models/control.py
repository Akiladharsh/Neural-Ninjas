from pydantic import BaseModel


class Control(BaseModel):
    id: str
    name: str
    description: str
    owner: str
    policy_section_id: str | None = None
