"""Database connection and session management."""

from pathlib import Path

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from stockagent.data.models import Base


def get_database_url(db_path: str | Path | None = None) -> str:
    """Get database URL, defaulting to SQLite in data directory."""
    if db_path is None:
        # Default to project data directory
        project_root = Path(__file__).parent.parent.parent.parent
        data_dir = project_root / "data"
        data_dir.mkdir(exist_ok=True)
        db_path = data_dir / "stocks.db"
    return f"sqlite:///{db_path}"


def create_db_engine(db_url: str | None = None, echo: bool = False):
    """Create SQLAlchemy engine."""
    if db_url is None:
        db_url = get_database_url()
    return create_engine(db_url, echo=echo)


def init_database(engine=None, db_url: str | None = None):
    """Initialize database tables."""
    if engine is None:
        engine = create_db_engine(db_url)
    Base.metadata.create_all(engine)
    return engine


def get_session_factory(engine=None, db_url: str | None = None):
    """Get session factory for creating database sessions."""
    if engine is None:
        engine = create_db_engine(db_url)
    return sessionmaker(bind=engine)


class DatabaseSession:
    """Context manager for database sessions."""

    def __init__(self, session_factory=None, db_url: str | None = None):
        if session_factory is None:
            session_factory = get_session_factory(db_url=db_url)
        self.session_factory = session_factory
        self.session = None

    def __enter__(self):
        self.session = self.session_factory()
        return self.session

    def __exit__(self, exc_type, exc_val, exc_tb):
        if exc_type is not None:
            self.session.rollback()
        else:
            self.session.commit()
        self.session.close()
        return False
