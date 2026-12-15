"""Проверки общего меню, авторизации и каталога без записи на диск."""
import sys
import unittest
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "projects/src"))
import app


class MenuTests(unittest.TestCase):
    def setUp(self):
        self.db = app.connect(":memory:")
        self.addCleanup(self.db.close)
        self.email = "demo@example.org"
        self.pwd = "Test1234"
        self.uid = app.register(self.db, "Иван Иванов", self.email,
                                self.pwd, self.pwd, True)

    def console(self, answers, passwords=(), llm=False):
        with patch("builtins.input", side_effect=answers), patch.object(
                app, "password", side_effect=passwords), redirect_stdout(StringIO()) as out:
            app.run(self.db, llm)
        return out.getvalue()

    def test_login(self):
        session = app.login(self.db, self.email.upper(), self.pwd)
        self.assertEqual(session.user_id, self.uid)
        self.assertTrue(session.active())

    def test_invalid_password(self):
        self.assertRaises(ValueError, app.login, self.db, self.email, "wrong")

    def test_expired_session(self):
        session = app.login(self.db, self.email, self.pwd)
        session.expires -= 5401
        self.assertFalse(session.active())

    def test_guest_access(self):
        text = self.console(["4", "7", "0"])
        self.assertIn("Выберите пункт", text)
        self.assertIn("уникальную почту", text)
        self.assertNotIn("Кабинет №", text)

    def test_catalog_filter(self):
        self.assertEqual(len(app.filter_catalog("Трактор")), 2)
        self.assertRaises(ValueError, app.filter_catalog, "самолёт")

    def test_card_outside_filter(self):
        text = self.console(["2", self.email, "5", "сеялка", "2", "0"], [self.pwd])
        self.assertIn("Выберите ID", text)

    def test_sorted_prices(self):
        text = self.console(["2", self.email, "11", "", "0"], [self.pwd])
        items = sorted(app.filter_catalog(), key=lambda row: row["price_rub"])
        order = [text.index(row["name"]) for row in items]
        self.assertEqual(order, sorted(order))

    def test_recovery_and_login(self):
        new = "NewPass123"
        with patch("recovery.secrets.token_hex", return_value="ab12345678"):
            text = self.console(["3", self.email, "wrong", "9", self.email, "ab12345678",
                                 "2", self.email, "2", self.email, "0"],
                                [new, new, new, new, self.pwd, new])
        for message in ("Код неверный", "Пароль изменён", "Неверная почта", "Кабинет №"):
            self.assertIn(message, text)

    def test_full_menu(self):
        email = "other@example.org"
        text = self.console(["1", "Иван Петров", email, "да", "2", email, "8", "10",
                             "4", "трактор", "70", "2", "5", "сеялка", "4", "6", "0"],
                            [self.pwd] * 3)
        for message in ("Создан личный кабинет", "полных минут", "1–75 га",
                        "150 л. с.", "ширина захвата 4 м"):
            self.assertIn(message, text)
        self.assertIn("1. Регистрация", text.rsplit("Гостевой доступ", 1)[-1])

    def test_model_failure_returns_to_menu(self):
        with patch.object(app, "classify_equipment",
                          side_effect=app.ModelUnavailableError("Нет ответа")):
            text = self.console(["2", self.email, "4", "пример", "70",
                                 "4", "трактор", "70", "2", "0"], [self.pwd], True)
        self.assertIn("Нет ответа", text)
        self.assertIn("150 л. с.", text)


if __name__ == "__main__":
    unittest.main(verbosity=2)
