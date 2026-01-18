import os


def env(name: str, default: str | None = None) -> str | None:
    value = os.getenv(name)
    if value is None or value == "":
        return default
    return value


def db_driver() -> str:
    # supported: sqlite | postgres
    return (env("DB_DRIVER", "sqlite") or "sqlite").strip().lower()



def pg_dsn(readonly: bool = False) -> str:
    host = env("PGHOST_READ" if readonly else "PGHOST", "localhost")
    port = env("PGPORT_READ" if readonly else "PGPORT", "5432")
    db = env("PGDATABASE", env("POSTGRES_DB", "postgres"))
    user = env("PGUSER", env("POSTGRES_USER", "postgres"))
    password = env("PGPASSWORD", env("POSTGRES_PASSWORD", ""))

    if password:
        return f"postgresql://{user}:{password}@{host}:{port}/{db}"
    return f"postgresql://{user}@{host}:{port}/{db}"




dbDRIVER = db_driver()
print("Using DB_DRIVER:", dbDRIVER)