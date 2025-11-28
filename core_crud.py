from typing import Optional, Dict, Any, List
from contextlib import contextmanager

from sqlalchemy import (
    create_engine, MetaData, Table, Column,
    Integer, String, DateTime, func, select, insert, update, delete, text
)
from sqlalchemy.engine import Engine, Connection
from sqlalchemy.exc import SQLAlchemyError

# --- Настройки подключения ---
DB_URL = "postgresql+psycopg://postgres:postgres@localhost:5432/appdb"

engine: Engine = create_engine(DB_URL, echo=False, future=True)
metadata = MetaData()

# --- Определение таблицы (Core) ---
users = Table(
    "users",
    metadata,
    Column("id", Integer, primary_key=True, autoincrement=True),
    Column("name", String(length=100), nullable=False),
    Column("email", String(length=255), unique=True, nullable=False),
    Column("age", Integer, nullable=True),
    Column("created_at", DateTime(timezone=True), server_default=func.now()),
)

def create_schema() -> None:
    """Создать таблицы, если их ещё нет."""
    metadata.create_all(engine)

@contextmanager
def _connect() -> Connection:
    """Удобный менеджер для Connection (Core-стиль)."""
    with engine.connect() as conn:
        yield conn

# ----------------- CRUD -----------------

def create_user(data: Dict[str, Any]) -> int:
    """
    CREATE: вставка пользователя. Возвращает id.
    Транзакция с явным rollback при исключении.
    """
    with _connect() as conn:
        trans = conn.begin()
        try:
            stmt = (
                insert(users)
                .values(**data)
                .returning(users.c.id)
            )
            new_id = conn.execute(stmt).scalar_one()
            trans.commit()
            return new_id
        except SQLAlchemyError as e:
            trans.rollback()
            # Логируйте e, re-raise — на ваше усмотрение
            raise

def get_user(user_id: int) -> Optional[Dict[str, Any]]:
    """
    READ ONE: чтение без транзакции (по заданию — без rollback).
    """
    with _connect() as conn:
        stmt = select(users).where(users.c.id == user_id)
        row = conn.execute(stmt).mappings().first()
        return dict(row) if row else None

def list_users(limit: int = 100, offset: int = 0) -> List[Dict[str, Any]]:
    """
    READ MANY: постранично.
    """
    with _connect() as conn:
        stmt = (
            select(users)
            .order_by(users.c.id)
            .limit(limit)
            .offset(offset)
        )
        rows = conn.execute(stmt).mappings().all()
        return [dict(r) for r in rows]

def update_user(user_id: int, fields: Dict[str, Any]) -> int:
    """
    UPDATE: вернуть число обновлённых строк.
    Транзакция с явным rollback при исключении.
    """
    if not fields:
        return 0
    with _connect() as conn:
        trans = conn.begin()
        try:
            stmt = (
                update(users)
                .where(users.c.id == user_id)
                .values(**fields)
            )
            result = conn.execute(stmt)
            trans.commit()
            return result.rowcount or 0
        except SQLAlchemyError:
            trans.rollback()
            raise

def delete_user(user_id: int) -> int:
    """
    DELETE: вернуть число удалённых строк.
    Транзакция с явным rollback при исключении.
    """
    with _connect() as conn:
        trans = conn.begin()
        try:
            stmt = delete(users).where(users.c.id == user_id)
            result = conn.execute(stmt)
            trans.commit()
            return result.rowcount or 0
        except SQLAlchemyError:
            trans.rollback()
            raise

# --- Пример запуска ---
if __name__ == "__main__":
    create_schema()

    # Create
    uid = create_user({"name": "Alice", "email": "alice@example.com", "age": 30})
    print("created id:", uid)

    # Read
    print("get_user:", get_user(uid))
    print("list_users:", list_users(limit=5))

    # Update
    print("updated rows:", update_user(uid, {"age": 31}))

    # Delete
    print("deleted rows:", delete_user(uid))

