import hashlib
import hmac
import os
import re
import sqlite3
from contextlib import closing
from pathlib import Path
from typing import Dict, Optional, Union


DATABASE_PATH = Path(__file__).resolve().parent / "data" / "research_summarizer.db"
PASSWORD_ITERATIONS = 310_000
DatabasePath = Optional[Union[str, Path]]


def _database_path(path: DatabasePath = None) -> Path:
    database = Path(path) if path is not None else DATABASE_PATH
    database.parent.mkdir(parents=True, exist_ok=True)
    return database


def _connect(path: DatabasePath = None) -> sqlite3.Connection:
    connection = sqlite3.connect(str(_database_path(path)))
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


def initialize_database(path: DatabasePath = None) -> None:
    with closing(_connect(path)) as connection, connection:
        connection.executescript(
            """
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                display_name TEXT NOT NULL,
                email TEXT NOT NULL UNIQUE,
                password_hash TEXT NOT NULL,
                password_salt TEXT NOT NULL,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            );
            CREATE TABLE IF NOT EXISTS summaries (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                filename TEXT NOT NULL,
                word_count INTEGER NOT NULL,
                summary TEXT NOT NULL,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            );
            """
        )


def _hash_password(password: str, salt: bytes) -> str:
    digest = hashlib.pbkdf2_hmac(
        "sha256", password.encode("utf-8"), salt, PASSWORD_ITERATIONS
    )
    return digest.hex()


def register_user(
    display_name: str,
    email: str,
    password: str,
    path: DatabasePath = None,
) -> Dict[str, Union[int, str]]:
    name = display_name.strip()
    normalized_email = email.strip().casefold()
    if not name:
        raise ValueError("Enter your name.")
    if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", normalized_email):
        raise ValueError("Enter a valid email address.")
    if len(password) < 8:
        raise ValueError("Use a password with at least 8 characters.")

    initialize_database(path)
    salt = os.urandom(16)
    try:
        with closing(_connect(path)) as connection, connection:
            cursor = connection.execute(
                """
                INSERT INTO users (display_name, email, password_hash, password_salt)
                VALUES (?, ?, ?, ?)
                """,
                (name, normalized_email, _hash_password(password, salt), salt.hex()),
            )
            user_id = cursor.lastrowid
    except sqlite3.IntegrityError as error:
        raise ValueError("An account with that email already exists.") from error

    return {"id": user_id, "display_name": name, "email": normalized_email}


def authenticate_user(
    email: str, password: str, path: DatabasePath = None
) -> Optional[Dict[str, Union[int, str]]]:
    initialize_database(path)
    with closing(_connect(path)) as connection:
        user = connection.execute(
            """
            SELECT id, display_name, email, password_hash, password_salt
            FROM users WHERE email = ?
            """,
            (email.strip().casefold(),),
        ).fetchone()

    if user is None:
        return None

    candidate_hash = _hash_password(password, bytes.fromhex(user["password_salt"]))
    if not hmac.compare_digest(candidate_hash, user["password_hash"]):
        return None
    return {
        "id": user["id"],
        "display_name": user["display_name"],
        "email": user["email"],
    }


def save_summary(
    user_id: int,
    filename: str,
    word_count: int,
    summary: str,
    path: DatabasePath = None,
) -> int:
    initialize_database(path)
    with closing(_connect(path)) as connection, connection:
        cursor = connection.execute(
            """
            INSERT INTO summaries (user_id, filename, word_count, summary)
            VALUES (?, ?, ?, ?)
            """,
            (user_id, Path(filename).name, word_count, summary),
        )
        return int(cursor.lastrowid)


def get_user_summaries(
    user_id: int, path: DatabasePath = None
) -> list:
    initialize_database(path)
    with closing(_connect(path)) as connection:
        rows = connection.execute(
            """
            SELECT id, filename, word_count, summary, created_at
            FROM summaries
            WHERE user_id = ?
            ORDER BY id DESC
            """,
            (user_id,),
        ).fetchall()
    return [dict(row) for row in rows]
