from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from app.core.exceptions import (
    DomainError,
    InvalidTransitionError,
    LLMConfigurationError,
    LLMServiceError,
    RegulatorFeedError,
    ResourceNotFoundError,
)


def register_exception_handlers(app: FastAPI) -> None:
    @app.exception_handler(ResourceNotFoundError)
    async def not_found_handler(_: Request, error: ResourceNotFoundError) -> JSONResponse:
        return JSONResponse(status_code=404, content={"detail": str(error)})

    @app.exception_handler(InvalidTransitionError)
    async def conflict_handler(_: Request, error: InvalidTransitionError) -> JSONResponse:
        return JSONResponse(status_code=409, content={"detail": str(error)})

    @app.exception_handler(DomainError)
    async def domain_error_handler(_: Request, error: DomainError) -> JSONResponse:
        return JSONResponse(status_code=422, content={"detail": str(error)})

    @app.exception_handler(LLMConfigurationError)
    async def llm_config_handler(_: Request, error: LLMConfigurationError) -> JSONResponse:
        return JSONResponse(status_code=503, content={"detail": str(error)})

    @app.exception_handler(RegulatorFeedError)
    async def regulator_feed_handler(_: Request, error: RegulatorFeedError) -> JSONResponse:
        return JSONResponse(status_code=503, content={"detail": str(error)})

    @app.exception_handler(LLMServiceError)
    async def llm_service_handler(_: Request, error: LLMServiceError) -> JSONResponse:
        return JSONResponse(status_code=error.status_code, content={"detail": str(error)})
