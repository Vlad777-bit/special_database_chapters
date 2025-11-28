from contextlib import contextmanager
from typing import Iterable
from sqlalchemy import select
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy import create_engine
from models import Base, User, Post

DB_URL = "postgresql+psycopg2://postgres:postgres@localhost:5432/appdb"
engine = create_engine(DB_URL, echo=False, future=True)
SessionLocal = sessionmaker(bind=engine, expire_on_commit=False, future=True)

@contextmanager
def session_scope() -> Iterable[Session]:
    """Единый шаблон транзакций: commit/rollback/close."""
    session = SessionLocal()
    try:
        yield session
        session.commit()          # коммит
    except Exception:
        session.rollback()        # откат при ошибке
        raise
    finally:
        session.close()
