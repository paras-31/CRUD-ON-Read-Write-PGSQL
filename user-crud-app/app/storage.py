from __future__ import annotations

from typing import Optional

import psycopg

from .config import db_driver
from .db import get_conn as get_sqlite_conn
from .db import init_db as init_sqlite
from .models import User
from .pg_db import get_pg_conn, init_pg


def init_storage() -> None:
    driver = db_driver()
    if driver == "postgres":
        init_pg()
    else:
        init_sqlite()


def list_users() -> list[User]:
    driver = db_driver()
    if driver == "postgres":
        with get_pg_conn(readonly=True) as conn:
            rows = conn.execute(
                "SELECT id, name, email, avatar_url FROM users ORDER BY id DESC"
            ).fetchall()
            return [User(**r) for r in rows]

    with get_sqlite_conn() as conn:
        rows = conn.execute(
            "SELECT id, name, email, avatar_url FROM users ORDER BY id DESC"
        ).fetchall()
        return [User(id=r["id"], name=r["name"], email=r["email"], avatar_url=r["avatar_url"]) for r in rows]


def get_user(user_id: int) -> Optional[User]:
    driver = db_driver()
    if driver == "postgres":
        with get_pg_conn(readonly=True) as conn:
            row = conn.execute(
                "SELECT id, name, email, avatar_url FROM users WHERE id = %s",
                (user_id,),
            ).fetchone()
            return User(**row) if row else None

    with get_sqlite_conn() as conn:
        row = conn.execute(
            "SELECT id, name, email, avatar_url FROM users WHERE id = ?",
            (user_id,),
        ).fetchone()
        return (
            User(id=row["id"], name=row["name"], email=row["email"], avatar_url=row["avatar_url"])
            if row
            else None
        )


def create_user(name: str, email: str, avatar_url: Optional[str]) -> User:
    driver = db_driver()
    name = name.strip()
    email = email.strip()

    if driver == "postgres":
        with get_pg_conn(readonly=False) as conn:
            try:
                row = conn.execute(
                    """
                    INSERT INTO users (name, email, avatar_url, updated_at)
                    VALUES (%s, %s, %s, now())
                    RETURNING id, name, email, avatar_url
                    """,
                    (name, email, avatar_url),
                ).fetchone()
            except psycopg.errors.UniqueViolation as e:
                raise ValueError("Email already exists") from e
            return User(**row)

    with get_sqlite_conn() as conn:
        try:
            cur = conn.execute(
                """
                INSERT INTO users (name, email, avatar_url, updated_at)
                VALUES (?, ?, ?, datetime('now'))
                """,
                (name, email, avatar_url),
            )
        except Exception as e:
            msg = str(e).lower()
            if "unique" in msg and "email" in msg:
                raise ValueError("Email already exists") from e
            raise

        user_id = int(cur.lastrowid)
        row = conn.execute(
            "SELECT id, name, email, avatar_url FROM users WHERE id = ?",
            (user_id,),
        ).fetchone()
        return User(id=row["id"], name=row["name"], email=row["email"], avatar_url=row["avatar_url"])


def update_user(user_id: int, name: Optional[str], email: Optional[str], avatar_url: Optional[str]) -> Optional[User]:
    driver = db_driver()

    if driver == "postgres":
        with get_pg_conn(readonly=False) as conn:
            existing = conn.execute(
                "SELECT id, name, email, avatar_url FROM users WHERE id = %s",
                (user_id,),
            ).fetchone()
            if not existing:
                return None

            new_name = name.strip() if name is not None else existing["name"]
            new_email = email.strip() if email is not None else existing["email"]
            new_avatar = avatar_url if avatar_url is not None else existing["avatar_url"]

            try:
                row = conn.execute(
                    """
                    UPDATE users
                    SET name = %s, email = %s, avatar_url = %s, updated_at = now()
                    WHERE id = %s
                    RETURNING id, name, email, avatar_url
                    """,
                    (new_name, new_email, new_avatar, user_id),
                ).fetchone()
            except psycopg.errors.UniqueViolation as e:
                raise ValueError("Email already exists") from e

            return User(**row)

    with get_sqlite_conn() as conn:
        row = conn.execute(
            "SELECT id, name, email, avatar_url FROM users WHERE id = ?",
            (user_id,),
        ).fetchone()
        if row is None:
            return None

        new_name = name.strip() if name is not None else row["name"]
        new_email = email.strip() if email is not None else row["email"]
        new_avatar = avatar_url if avatar_url is not None else row["avatar_url"]

        try:
            conn.execute(
                """
                UPDATE users
                SET name = ?, email = ?, avatar_url = ?, updated_at = datetime('now')
                WHERE id = ?
                """,
                (new_name, new_email, new_avatar, user_id),
            )
        except Exception as e:
            msg = str(e).lower()
            if "unique" in msg and "email" in msg:
                raise ValueError("Email already exists") from e
            raise

        updated = conn.execute(
            "SELECT id, name, email, avatar_url FROM users WHERE id = ?",
            (user_id,),
        ).fetchone()
        return User(id=updated["id"], name=updated["name"], email=updated["email"], avatar_url=updated["avatar_url"])


def delete_user(user_id: int) -> bool:
    driver = db_driver()

    if driver == "postgres":
        with get_pg_conn(readonly=False) as conn:
            res = conn.execute("DELETE FROM users WHERE id = %s", (user_id,))
            return res.rowcount > 0

    with get_sqlite_conn() as conn:
        row = conn.execute("SELECT id FROM users WHERE id = ?", (user_id,)).fetchone()
        if row is None:
            return False
        conn.execute("DELETE FROM users WHERE id = ?", (user_id,))
        return True
