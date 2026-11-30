from fastapi import APIRouter
from pydantic import BaseModel

from app.application.regulator_feed_service import RegulatorFeedService
from app.core.config import get_settings

router = APIRouter(tags=["regulatory monitoring"])


class RegulatorUpdatesResponse(BaseModel):
    updates: list[dict[str, str]]


@router.post("/regulators/poll", response_model=RegulatorUpdatesResponse)
def poll_regulator_feeds() -> RegulatorUpdatesResponse:
    updates = RegulatorFeedService(get_settings().regulator_feeds).poll()
    return RegulatorUpdatesResponse(updates=updates)
