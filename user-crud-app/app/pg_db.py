from contextlib import contextmanager

import psycopg
from psycopg.rows import dict_row

from .config import pg_dsn


def init_pg() -> None:
    with psycopg.connect(pg_dsn(readonly=False)) as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                CREATE TABLE IF NOT EXISTS users (
                    id BIGSERIAL PRIMARY KEY,
                    name TEXT NOT NULL,
                    email TEXT NOT NULL UNIQUE,
                    avatar_url TEXT,
                    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
                    updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
                );
                """
            )
        conn.commit()


@contextmanager
def get_pg_conn(readonly: bool = False):
    # NOTE: Postgres doesn't enforce read-only with this flag; it's for choosing host.
    conn = psycopg.connect(pg_dsn(readonly=readonly), row_factory=dict_row)
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()
