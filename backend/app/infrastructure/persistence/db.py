from sqlmodel import SQLModel, create_engine

from app.core.config import get_settings
from app.core.constants import SQLITE_CONNECT_TIMEOUT_SECONDS

connect_args = {"check_same_thread": False, "timeout": SQLITE_CONNECT_TIMEOUT_SECONDS}
engine = create_engine(get_settings().database_url, connect_args=connect_args)


def create_db_and_tables() -> None:
    from app.infrastructure.persistence import tables  # noqa: F401

    SQLModel.metadata.create_all(engine)
