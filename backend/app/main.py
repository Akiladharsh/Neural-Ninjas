import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from uuid import uuid4

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from starlette.middleware.base import RequestResponseEndpoint
from starlette.responses import Response

from app.api.handlers import register_exception_handlers
from app.api.routers.audit import router as audit_router
from app.api.routers.dashboard import router as dashboard_router
from app.api.routers.findings import router as findings_router
from app.api.routers.health import router as health_router
from app.api.routers.ingest import router as ingest_router
from app.api.routers.obligations import router as obligations_router
from app.api.routers.pii import router as pii_router
from app.api.routers.qa import router as qa_router
from app.api.routers.regulators import router as regulators_router
from app.api.routers.review import router as review_router
from app.core.config import get_settings
from app.core.logging import configure_logging, request_id_context
from app.infrastructure.persistence.db import create_db_and_tables

configure_logging()
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    create_db_and_tables()
    if settings.llm_provider == "offline":
        logger.warning(
            "OFFLINE mode enabled: obligation extraction uses keyword heuristics, "
            "not a language model."
        )
    yield


settings = get_settings()
app = FastAPI(title=settings.app_name, version="0.1.0", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.include_router(health_router, prefix="/api/v1")
app.include_router(ingest_router, prefix="/api/v1")
app.include_router(obligations_router, prefix="/api/v1")
app.include_router(findings_router, prefix="/api/v1")
app.include_router(review_router, prefix="/api/v1")
app.include_router(audit_router, prefix="/api/v1")
app.include_router(dashboard_router, prefix="/api/v1")
app.include_router(qa_router, prefix="/api/v1")
app.include_router(pii_router, prefix="/api/v1")
app.include_router(regulators_router, prefix="/api/v1")
register_exception_handlers(app)


@app.middleware("http")
async def correlation_middleware(request: Request, call_next: RequestResponseEndpoint) -> Response:
    request_id = str(uuid4())
    token = request_id_context.set(request_id)
    try:
        response = await call_next(request)
        response.headers["X-Request-ID"] = request_id
        logger.info("%s %s %s", request.method, request.url.path, response.status_code)
        return response
    finally:
        request_id_context.reset(token)
