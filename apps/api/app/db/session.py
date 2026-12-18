from collections.abc import Iterator

from sqlalchemy.orm import Session

from app.db.engine import get_engine


def get_session() -> Iterator[Session]:
    """FastAPI dependency: one session per request.

    Use as `session: Session = Depends(get_session)`. Code that changes data must call
    `session.commit()` itself; on an error the session is closed and the work rolls back.
    """
    with Session(get_engine(), autoflush=False, expire_on_commit=False) as session:
        yield session
