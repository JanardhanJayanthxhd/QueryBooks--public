from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from src.core.constants import CONNECTION

engine = create_engine(
    url=CONNECTION,
    pool_size=20,
    max_overflow=10,
    pool_pre_ping=True,
    future=True,
    echo=False,
)
session_local = sessionmaker(
    autoflush=False,
    autocommit=False,
    bind=engine,
    future=True,
    expire_on_commit=False,
)


def get_db():
    """Dependency provider yielding a configured SQLAlchemy session.

    Constructs a request-specific transactional block and ensures it is safely
    closed upon completion. This function is typically injected through FastAPI's Depends()
    logic for route operations.

    Yields:
        Session: The localized database session instance.

    Raises:
        Exception: Re-raises any error occurring during the transaction scope.
    """
    db = session_local()
    try:
        yield db
    except Exception:
        raise
    finally:
        db.close()
