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
