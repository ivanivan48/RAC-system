"""UC-03. Кретов Иван. В учебной версии код показывается в консоли."""
import hashlib
import secrets
import time
from storage import find_user, new_password


def code_hash(code):
    return hashlib.sha256(code.strip().encode()).digest()


def issue_code(db, email):
    user = find_user(db, email)
    if not user:
        raise ValueError("Почта не зарегистрирована.")
    code = secrets.token_hex(5)
    with db:
        db.execute("UPDATE users SET reset_hash=?, expires=? WHERE id=?",
                   (code_hash(code), time.time() + 3 * 3600, user["id"]))
    return code


def reset_password(db, email, code, password, repeat):
    salt, hashed = new_password(password, repeat)
    with db:
        result = db.execute("""UPDATE users SET salt=?, digest=?, reset_hash=NULL, expires=NULL
            WHERE email=? AND reset_hash=? AND expires>?""",
            (salt, hashed, email.strip().casefold(), code_hash(code), time.time()))
        if result.rowcount != 1:
            raise ValueError("Код неверный, просрочен или уже использован.")
