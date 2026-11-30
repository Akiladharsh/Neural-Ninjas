import json
from datetime import datetime, timedelta

from sqlalchemy import inspect
from sqlmodel import SQLModel, create_engine

from app.core.config import get_settings
from app.core.constants import SQLITE_CONNECT_TIMEOUT_SECONDS
from app.domain.models.audit import GENESIS_HASH, AuditEvent, compute_audit_hash

connect_args = {"check_same_thread": False, "timeout": SQLITE_CONNECT_TIMEOUT_SECONDS}
engine = create_engine(get_settings().database_url, connect_args=connect_args)


def create_db_and_tables() -> None:
    from app.infrastructure.persistence import tables  # noqa: F401

    SQLModel.metadata.create_all(engine)
    document_columns = {column["name"] for column in inspect(engine).get_columns("documenttable")}
    if "bank_applicability" not in document_columns:
        with engine.begin() as connection:
            connection.exec_driver_sql(
                'ALTER TABLE "documenttable" '
                "ADD COLUMN bank_applicability VARCHAR NOT NULL DEFAULT 'all'"
            )
    audit_columns = {column["name"] for column in inspect(engine).get_columns("auditeventtable")}
    added_audit_hash_columns = False
    with engine.begin() as connection:
        if "previous_hash" not in audit_columns:
            connection.exec_driver_sql(
                'ALTER TABLE "auditeventtable" ADD COLUMN previous_hash VARCHAR'
            )
            added_audit_hash_columns = True
        if "event_hash" not in audit_columns:
            connection.exec_driver_sql(
                'ALTER TABLE "auditeventtable" ADD COLUMN event_hash VARCHAR'
            )
            added_audit_hash_columns = True
        if added_audit_hash_columns:
            rows = connection.exec_driver_sql(
                'SELECT * FROM "auditeventtable" ORDER BY created_at, id'
            ).mappings()
            previous_hash = GENESIS_HASH
            previous_created_at: datetime | None = None
            for row in rows:
                created_at = datetime.fromisoformat(str(row["created_at"]))
                if previous_created_at is not None and created_at <= previous_created_at:
                    created_at = previous_created_at + timedelta(microseconds=1)
                event = AuditEvent(
                    id=str(row["id"]),
                    entity_id=str(row["entity_id"]),
                    actor=str(row["actor"]),
                    action=str(row["action"]),
                    comment=row["comment"],
                    before_payload=(
                        json.loads(row["before_payload"]) if row["before_payload"] else None
                    ),
                    after_payload=(
                        json.loads(row["after_payload"]) if row["after_payload"] else None
                    ),
                    created_at=created_at,
                    previous_hash=previous_hash,
                )
                event_hash = compute_audit_hash(event)
                connection.exec_driver_sql(
                    'UPDATE "auditeventtable" SET created_at = ?, previous_hash = ?, '
                    "event_hash = ? WHERE id = ?",
                    (created_at.isoformat(), previous_hash, event_hash, event.id),
                )
                previous_hash = event_hash
                previous_created_at = created_at
