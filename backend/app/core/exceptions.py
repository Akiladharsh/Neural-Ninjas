class DomainError(Exception):
    """Base exception for expected application/domain failures."""


class ResourceNotFoundError(DomainError):
    pass


class InvalidTransitionError(DomainError):
    pass


class DocumentParseError(DomainError):
    pass


class InvalidReviewPayloadError(DomainError):
    pass


class LLMConfigurationError(DomainError):
    pass


class RegulatorFeedError(DomainError):
    pass


class LLMServiceError(DomainError):
    def __init__(self, message: str, *, status_code: int = 503) -> None:
        super().__init__(message)
        self.status_code = status_code
