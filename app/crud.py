# app/crud.py
from __future__ import annotations

from contextlib import contextmanager
from typing import Iterable, List

from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from .database import SessionLocal
from .models import User, Post

__all__ = [
    # user
    "create_user",
    "get_user",
    "list_users",
    "update_user",
    "delete_user",
    # post
    "create_post",
    "get_post",
    "list_posts_by_user",
    "update_post",
    "delete_post",
]

# ------------------------------------------------------------
# Session / transaction helpers
# ------------------------------------------------------------

@contextmanager
def session_scope() -> Iterable[Session]:
    """
    Единый шаблон транзакции для write-операций:
    - открывает сессию
    - выполняет блок
    - commit при успехе, rollback при исключении
    - гарантированно закрывает сессию
    """
    session: Session = SessionLocal()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()

# ------------------------------------------------------------
# Users CRUD
# ------------------------------------------------------------

def create_user(name: str, email: str, age: int | None = None) -> int:
    """
    INSERT пользователя. Возвращает id.
    """
    with session_scope() as s:
        u = User(name=name, email=email, age=age)
        s.add(u)
        # flush, чтобы получить PK до коммита
        s.flush()
        return u.id

def get_user(user_id: int) -> User | None:
    """
    READ по первичному ключу (без явной транзакции/rollback).
    """
    with SessionLocal() as s:
        return s.get(User, user_id)

def list_users(limit: int = 100, offset: int = 0) -> List[User]:
    """
    READ список пользователей с пагинацией.
    """
    with SessionLocal() as s:
        stmt = (
            select(User)
            .order_by(User.id)
            .limit(limit)
            .offset(offset)
        )
        # scalars() — получить ORM-объекты из результата SELECT … FROM users
        return list(s.scalars(stmt))  # SA 2.x «select()+scalars()» паттерн. :contentReference[oaicite:1]{index=1}

def update_user(user_id: int, *, name: str | None = None,
                email: str | None = None, age: int | None = None) -> int:
    """
    UPDATE пользователя. Возвращает 1 если обновлён, иначе 0.
    """
    with session_scope() as s:
        u = s.get(User, user_id)
        if not u:
            return 0
        if name is not None:
            u.name = name
        if email is not None:
            u.email = email
        if age is not None:
            u.age = age
        return 1

def delete_user(user_id: int) -> int:
    """
    DELETE пользователя. Благодаря cascade="all, delete-orphan" на User.posts
    при удалении User будут удалены и его Post.
    Возвращает 1 если удалён, иначе 0.
    """
    with session_scope() as s:
        u = s.get(User, user_id)
        if not u:
            return 0
        s.delete(u)  # ORM-каскад удалит связанные Post. :contentReference[oaicite:2]{index=2}
        return 1

# ------------------------------------------------------------
# Posts CRUD
# ------------------------------------------------------------

def create_post(user_id: int, body: str, title: str | None = None) -> int:
    """
    INSERT поста. Возвращает id.
    """
    with session_scope() as s:
        # убедимся, что родитель существует (опционально)
        user = s.get(User, user_id)
        if not user:
            raise ValueError(f"User {user_id} not found")

        p = Post(user_id=user_id, body=body, title=title)
        s.add(p)
        s.flush()
        return p.id

def get_post(post_id: int) -> Post | None:
    """
    READ поста по PK.
    """
    with SessionLocal() as s:
        return s.get(Post, post_id)

def list_posts_by_user(user_id: int, limit: int = 100, offset: int = 0) -> List[Post]:
    """
    READ постов конкретного пользователя.
    """
    with SessionLocal() as s:
        stmt = (
            select(Post)
            .where(Post.user_id == user_id)
            .order_by(Post.id)
            .limit(limit)
            .offset(offset)
        )
        return list(s.scalars(stmt))  # возвращаем ORM-объекты Post. :contentReference[oaicite:3]{index=3}

def update_post(post_id: int, *, title: str | None = None, body: str | None = None) -> int:
    """
    UPDATE поста. Возвращает 1 если обновлён, иначе 0.
    """
    with session_scope() as s:
        p = s.get(Post, post_id)
        if not p:
            return 0
        if title is not None:
            p.title = title
        if body is not None:
            p.body = body
        return 1

def delete_post(post_id: int) -> int:
    """
    DELETE поста. Возвращает 1 если удалён, иначе 0.
    """
    with session_scope() as s:
        p = s.get(Post, post_id)
        if not p:
            return 0
        s.delete(p)
        return 1
