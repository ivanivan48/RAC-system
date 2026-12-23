"""Общие операции для трёх модулей учётных записей."""
import hashlib
import secrets
import sqlite3
from pathlib import Path


def connect(path=Path(__file__).resolve().parents[1] / "rac.sqlite3"):
    db = sqlite3.connect(path)
    db.row_factory = sqlite3.Row
    db.execute("""CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY, name TEXT NOT NULL, email TEXT UNIQUE NOT NULL,
        salt BLOB NOT NULL, digest BLOB NOT NULL, role TEXT DEFAULT 'Пользователь',
        reset_hash BLOB, expires REAL
    )""")
    return db


def find_user(db, email):
    return db.execute("SELECT * FROM users WHERE email = ?",
                      (email.strip().casefold(),)).fetchone()


def digest(password, salt):
    return hashlib.pbkdf2_hmac("sha256", password.encode(), salt, 600_000)


def new_password(password, repeat):
    if password != repeat:
        raise ValueError("Пароли не совпадают.")
    if len(password.strip()) < 8:
        raise ValueError("Пароль должен содержать минимум 8 символов.")
    salt = secrets.token_bytes(16)
    return salt, digest(password, salt)
