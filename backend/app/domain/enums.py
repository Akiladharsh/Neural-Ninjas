from enum import StrEnum


class FindingStatus(StrEnum):
    PENDING_REVIEW = "pending_review"
    APPROVED = "approved"
    EDITED = "edited"
    REJECTED = "rejected"


class Severity(StrEnum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class ReviewAction(StrEnum):
    APPROVE = "approve"
    EDIT = "edit"
    REJECT = "reject"


class BankApplicability(StrEnum):
    ALL = "all"
    COMMERCIAL_BANK = "commercial_bank"
    COOPERATIVE_BANK = "cooperative_bank"
    SMALL_FINANCE_BANK = "small_finance_bank"
    PAYMENTS_BANK = "payments_bank"
    INSURER = "insurer"
