"""UC-02. Вход в систему и срок действия сеанса."""
import hmac
import time
from dataclasses import dataclass
from storage import digest, find_user


@dataclass
class Session:
    user_id: int
    name: str
    email: str
    role: str
    expires: float

    def active(self):
        return time.monotonic() < self.expires


def login(db, email, password):
    user = find_user(db, email)
    if not user or not hmac.compare_digest(user["digest"], digest(password, user["salt"])):
        raise ValueError("Неверная почта или пароль.")
    return Session(user["id"], user["name"], user["email"], user["role"],
                   time.monotonic() + 90 * 60)
