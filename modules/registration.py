"""UC-01. Гутов Руслан."""
import re
import sqlite3
from storage import new_password


def register(db, name, email, password, repeat, consent):
    name = " ".join(name.split())
    email = email.strip().casefold()
    if not consent:
        raise ValueError("Регистрация требует согласия на обработку данных.")
    if len(name.split()) < 2:
        raise ValueError("Укажите хотя бы фамилию и имя.")
    if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email):
        raise ValueError("Неверный формат адреса почты.")
    salt, hashed = new_password(password, repeat)
    try:
        with db:
            cursor = db.execute(
                "INSERT INTO users(name,email,salt,digest) VALUES(?,?,?,?)",
                (name, email, salt, hashed))
            return cursor.lastrowid
    except sqlite3.IntegrityError:
        raise ValueError("Этот адрес уже зарегистрирован.") from None
