from __future__ import annotations

import json
from collections.abc import Sequence
from datetime import UTC, datetime, timedelta

from sqlmodel import Session, col, select

from app.domain.enums import FindingStatus
from app.domain.models.audit import GENESIS_HASH, AuditEvent, compute_audit_hash
from app.domain.models.document import RegulatoryDocument
from app.domain.models.finding import Finding
from app.domain.models.obligation import Obligation
from app.infrastructure.persistence.db import engine
from app.infrastructure.persistence.tables import (
    AuditEventTable,
    DocumentTable,
    FindingTable,
    ObligationTable,
    PublishedPolicyTable,
)


class SqlDocumentRepository:
    def save(self, document: RegulatoryDocument) -> None:
        with Session(engine) as session:
            session.add(
                DocumentTable(
                    id=document.id,
                    filename=document.filename,
                    content_hash=document.content_hash,
                    uploaded_at=document.uploaded_at,
                    bank_applicability=document.bank_applicability,
                )
            )
            session.commit()

    def list(self) -> list[RegulatoryDocument]:
        with Session(engine) as session:
            rows = list(session.exec(select(DocumentTable)).all())
            rows.sort(key=lambda row: row.uploaded_at, reverse=True)
            return [
                RegulatoryDocument(
                    id=row.id,
                    filename=row.filename,
                    content_hash=row.content_hash,
                    uploaded_at=row.uploaded_at,
                    bank_applicability=row.bank_applicability,
                )
                for row in rows
            ]


class SqlObligationRepository:
    def list(self) -> list[Obligation]:
        with Session(engine) as session:
            rows = session.exec(select(ObligationTable)).all()
            return [Obligation.model_validate_json(row.data_json) for row in rows]

    def save_many(self, obligations: Sequence[Obligation]) -> None:
        with Session(engine) as session:
            for item in obligations:
                session.add(
                    ObligationTable(
                        id=item.id,
                        source_document_id=item.source_document_id,
                        data_json=item.model_dump_json(),
                        summary=item.summary,
                        action_required=item.action_required,
                        responsible_party=item.responsible_party,
                        deadline=item.deadline.isoformat() if item.deadline else None,
                        citation_json=item.citation.model_dump_json(),
                        confidence=item.confidence,
                    )
                )
            session.commit()


class SqlFindingRepository:
    def list(self, status: str | None = None, severity: str | None = None) -> list[Finding]:
        with Session(engine) as session:
            statement = select(FindingTable)
            if status:
                statement = statement.where(FindingTable.status == FindingStatus(status))
            if severity:
                statement = statement.where(FindingTable.severity == severity)
            rows = list(session.exec(statement).all())
            rows.sort(key=lambda row: row.created_at, reverse=True)
            return [Finding.model_validate_json(row.data_json) for row in rows]

    def get(self, finding_id: str) -> Finding | None:
        with Session(engine) as session:
            row = session.get(FindingTable, finding_id)
            return Finding.model_validate_json(row.data_json) if row else None

    def save(self, finding: Finding) -> None:
        with Session(engine) as session:
            row = session.get(FindingTable, finding.id)
            data_json = finding.model_dump_json()
            if row:
                row.obligation_id = finding.obligation.id
                row.data_json = data_json
                row.matched_policy = finding.matched_policy
                row.matched_control = finding.matched_control
                row.gap_summary = finding.gap_summary
                row.severity = finding.severity
                row.proposed_policy_text = finding.proposed_policy_text
                row.original_policy_text = finding.original_policy_text
                row.owner = finding.owner
                row.confidence = finding.confidence
                row.status = finding.status
                row.created_at = finding.created_at
            else:
                session.add(
                    FindingTable(
                        id=finding.id,
                        obligation_id=finding.obligation.id,
                        data_json=data_json,
                        matched_policy=finding.matched_policy,
                        matched_control=finding.matched_control,
                        gap_summary=finding.gap_summary,
                        severity=finding.severity,
                        proposed_policy_text=finding.proposed_policy_text,
                        original_policy_text=finding.original_policy_text,
                        owner=finding.owner,
                        confidence=finding.confidence,
                        status=finding.status,
                        created_at=finding.created_at,
                    )
                )
            session.commit()


class SqlAuditRepository:
    def append(self, event: AuditEvent) -> None:
        with Session(engine) as session:
            rows = list(
                session.exec(
                    select(AuditEventTable).order_by(
                        col(AuditEventTable.created_at), col(AuditEventTable.id)
                    )
                ).all()
            )
            if rows:
                latest = rows[-1]
                event.previous_hash = latest.event_hash
                latest_created_at = latest.created_at
                if latest_created_at.tzinfo is None:
                    latest_created_at = latest_created_at.replace(tzinfo=UTC)
                else:
                    latest_created_at = latest_created_at.astimezone(UTC)
                event.created_at = event.created_at.astimezone(UTC)
                if event.created_at <= latest_created_at:
                    event.created_at = latest_created_at + timedelta(microseconds=1)
            else:
                event.previous_hash = GENESIS_HASH
                event.created_at = event.created_at.astimezone(UTC)
            event.event_hash = compute_audit_hash(event)
            session.add(
                AuditEventTable(
                    id=event.id,
                    entity_id=event.entity_id,
                    actor=event.actor,
                    action=event.action,
                    comment=event.comment,
                    before_payload=(
                        json.dumps(event.before_payload) if event.before_payload else None
                    ),
                    after_payload=json.dumps(event.after_payload) if event.after_payload else None,
                    created_at=event.created_at,
                    previous_hash=event.previous_hash,
                    event_hash=event.event_hash,
                )
            )
            session.commit()

    def list(self, entity_id: str | None = None) -> list[AuditEvent]:
        with Session(engine) as session:
            statement = select(AuditEventTable)
            if entity_id:
                statement = statement.where(AuditEventTable.entity_id == entity_id)
            rows = list(session.exec(statement).all())
            rows.sort(key=lambda row: (row.created_at, row.id), reverse=True)
            return [
                AuditEvent(
                    id=row.id,
                    entity_id=row.entity_id,
                    actor=row.actor,
                    action=row.action,
                    comment=row.comment,
                    before_payload=json.loads(row.before_payload) if row.before_payload else None,
                    after_payload=json.loads(row.after_payload) if row.after_payload else None,
                    created_at=row.created_at,
                    previous_hash=row.previous_hash,
                    event_hash=row.event_hash,
                )
                for row in rows
            ]


class SqlPublishedPolicyRepository:
    def publish(self, finding: Finding) -> None:
        if not finding.proposed_policy_text:
            raise ValueError("An approved finding must contain a policy clause.")
        with Session(engine) as session:
            row = session.get(PublishedPolicyTable, finding.id)
            if row is None:
                row = PublishedPolicyTable(
                    finding_id=finding.id,
                    policy_section_id=finding.matched_policy,
                    clause_text=finding.proposed_policy_text,
                )
            else:
                row.policy_section_id = finding.matched_policy
                row.clause_text = finding.proposed_policy_text
                row.published_at = datetime.now(UTC)
            session.add(row)
            session.commit()

    def withdraw(self, finding_id: str) -> None:
        with Session(engine) as session:
            row = session.get(PublishedPolicyTable, finding_id)
            if row is not None:
                session.delete(row)
                session.commit()

    def list_approved(self) -> list[dict[str, str]]:
        with Session(engine) as session:
            rows = session.exec(select(PublishedPolicyTable)).all()
            return [
                {
                    "finding_id": row.finding_id,
                    "policy_section_id": row.policy_section_id or "Unmapped",
                    "clause_text": row.clause_text,
                }
                for row in rows
            ]
