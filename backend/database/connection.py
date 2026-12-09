"""SQLite connection and initialization utilities."""

import sqlite3
from pathlib import Path
from contextlib import contextmanager


ROOT_DIR = Path(__file__).resolve().parents[2]

SCHEMA_PATH = Path(__file__).with_name("schema.sql")

DEFAULT_DATABASE = ROOT_DIR / "instance" / "unseen_ai.db"


def resolve_database_path(database_path=None):
    path = Path(database_path or DEFAULT_DATABASE)

    if not path.is_absolute():
        path = ROOT_DIR / path

    path.parent.mkdir(parents=True, exist_ok=True)

    return path


def get_connection(database_path=None):
    path = resolve_database_path(database_path)

    connection = sqlite3.connect(
        str(path),
        timeout=10
    )

    connection.row_factory = sqlite3.Row

    connection.execute("PRAGMA foreign_keys = ON")

    return connection


@contextmanager
def database_session(database_path=None):
    connection = get_connection(database_path)

    try:
        yield connection
        connection.commit()

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()


def initialize_database(database_path=None):
    schema = SCHEMA_PATH.read_text(
        encoding="utf-8-sig"
    )

    with database_session(database_path) as connection:
        connection.executescript(schema)

    return resolve_database_path(database_path)
