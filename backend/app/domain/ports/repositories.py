from __future__ import annotations

from collections.abc import Sequence
from typing import Protocol

from app.domain.models.audit import AuditEvent
from app.domain.models.finding import Finding
from app.domain.models.obligation import Obligation


class ObligationRepository(Protocol):
    def list(self) -> Sequence[Obligation]: ...

    def save_many(self, obligations: Sequence[Obligation]) -> None: ...


class FindingRepository(Protocol):
    def list(self, status: str | None = None, severity: str | None = None) -> list[Finding]: ...

    def get(self, finding_id: str) -> Finding | None: ...

    def save(self, finding: Finding) -> None: ...


class AuditRepository(Protocol):
    def append(self, event: AuditEvent) -> None: ...

    def list(self, entity_id: str | None = None) -> list[AuditEvent]: ...


class PublishedPolicyRepository(Protocol):
    def publish(self, finding: Finding) -> None: ...

    def withdraw(self, finding_id: str) -> None: ...

    def list_approved(self) -> list[dict[str, str]]: ...
