"""Проверки меню, восстановления пароля и повторной авторизации."""

import sys
import unittest
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "projects/src"))
import app


class MenuRecoveryTests(unittest.TestCase):
    def setUp(self):
        self.db = app.connect(":memory:")
        self.addCleanup(self.db.close)
        self.email = "demo@example.org"
        self.old_password = "Test1234"
        self.new_password = "NewPass123"
        self.uid = app.register(
            self.db,
            "Иван Иванов",
            self.email,
            self.old_password,
            self.old_password,
            True,
        )

    def console(self, answers, passwords=(), llm=False):
        with patch("builtins.input", side_effect=answers), patch.object(
            app, "password", side_effect=passwords
        ), redirect_stdout(StringIO()) as out:
            app.run(self.db, llm)
        return out.getvalue()

    def test_recovery_success_then_login_with_new_password(self):
        # Код детерминирован для теста; пользователь вводит его в меню.
        with patch("recovery.secrets.token_hex", return_value="ab12345678"):
            text = self.console(
                [
                    "3", self.email,             # запрос восстановления
                    "ab12345678",                # код
                    "2", self.email,             # вход с новым паролем
                    "0",
                ],
                [
                    self.new_password,           # новый пароль
                    self.new_password,           # подтверждение
                    self.new_password,           # пароль при входе
                ],
            )

        self.assertIn("Пароль изменён", text)
        self.assertIn("Кабинет №", text)
        session = app.login(self.db, self.email, self.new_password)
        self.assertEqual(session.user_id, self.uid)
        self.assertTrue(session.active())

    def test_wrong_recovery_code_does_not_change_password(self):
        with patch("recovery.secrets.token_hex", return_value="ab12345678"):
            text = self.console(
                ["3", self.email, "wrong", "0"],
                [],
            )

        self.assertIn("Код неверный", text)
        session = app.login(self.db, self.email, self.old_password)
        self.assertEqual(session.user_id, self.uid)

    def test_recovery_unknown_email(self):
        text = self.console(["3", "unknown@example.org", "0"], [])
        self.assertIn("Неверная почта", text)

    def test_old_password_stops_working_after_recovery(self):
        with patch("recovery.secrets.token_hex", return_value="ab12345678"):
            self.console(
                ["3", self.email, "ab12345678", "0"],
                [self.new_password, self.new_password],
            )

        with self.assertRaises(ValueError):
            app.login(self.db, self.email, self.old_password)

    def test_recovery_code_cannot_be_used_twice(self):
        with patch("recovery.secrets.token_hex", return_value="ab12345678"):
            first = self.console(
                ["3", self.email, "ab12345678", "0"],
                [self.new_password, self.new_password],
            )

            # Повторный ввод того же кода должен завершиться отказом.
            second = self.console(
                ["3", self.email, "ab12345678", "0"],
                ["OtherPass123", "OtherPass123"],
            )

        self.assertIn("Пароль изменён", first)
        self.assertNotIn("Пароль изменён", second)
        session = app.login(self.db, self.email, self.new_password)
        self.assertEqual(session.user_id, self.uid)

    def test_login_rejects_wrong_password(self):
        with self.assertRaises(ValueError):
            app.login(self.db, self.email, "incorrect")


if __name__ == "__main__":
    unittest.main(verbosity=2)
