"""Интеграционные проверки UC-01, UC-03 и UC-04 без рабочей БД и Ollama."""

import sys
import unittest
from pathlib import Path

modules = Path(__file__).resolve().parents[1] / "modules"
sys.path[:0] = [str(modules), str(modules / "equipment-recommendation")]

import equipment_data
import recommend_equipment as selection
from recovery import issue_code, reset_password
from registration import register
from storage import connect, digest, find_user


class Accounts(unittest.TestCase):
    """Проверки регистрации и восстановления пароля."""

    def setUp(self):
        self.db = connect(":memory:")
        self.addCleanup(self.db.close)
        self.email = "demo@example.org"
        self.password = "demo1234"
        self.args = (
            self.db,
            "Иван Иванов",
            self.email,
            self.password,
            self.password,
        )

    def register_user(self):
        return register(*self.args, True)

    def user(self):
        return find_user(self.db, self.email)

    # UC-01 — регистрация

    def test_registration(self):
        uid = self.register_user()
        self.assertEqual(self.user()["id"], uid)

    def test_no_consent(self):
        with self.assertRaises(ValueError):
            register(*self.args, False)
        self.assertIsNone(self.user())

    def test_duplicate_email(self):
        self.register_user()
        with self.assertRaises(ValueError):
            register(*self.args, True)

    def test_passwords_do_not_match_during_registration(self):
        args = (
            self.db, "Иван Иванов", self.email,
            "demo1234", "different",
        )
        with self.assertRaises(ValueError):
            register(*args, True)
        self.assertIsNone(self.user())

    # UC-03 — восстановление пароля

    def test_issue_code(self):
        self.register_user()
        code = issue_code(self.db, self.email)
        self.assertTrue(code)

    def test_issue_code_for_unknown_user(self):
        with self.assertRaises(ValueError):
            issue_code(self.db, "unknown@example.org")

    def test_reset_password(self):
        self.register_user()
        code = issue_code(self.db, self.email)

        reset_password(
            self.db, self.email, code, "new12345", "new12345"
        )

        row = self.user()
        self.assertEqual(row["digest"], digest("new12345", row["salt"]))

    def test_wrong_recovery_code(self):
        self.register_user()
        issue_code(self.db, self.email)
        old_digest = self.user()["digest"]

        with self.assertRaises(ValueError):
            reset_password(
                self.db, self.email, "wrong-code",
                "new12345", "new12345",
            )

        self.assertEqual(self.user()["digest"], old_digest)

    def test_expired_recovery_code(self):
        self.register_user()
        code = issue_code(self.db, self.email)

        # В текущей реализации проекта срок действия кода хранится
        # в поле expires таблицы users (как в исходном тестовом наборе).
        self.db.execute("UPDATE users SET expires = 0")
        self.db.commit()
        old_digest = self.user()["digest"]

        with self.assertRaises(ValueError):
            reset_password(
                self.db, self.email, code, "new12345", "new12345"
            )

        self.assertEqual(self.user()["digest"], old_digest)

    def test_password_confirmation_mismatch(self):
        self.register_user()
        code = issue_code(self.db, self.email)
        old_digest = self.user()["digest"]

        with self.assertRaises(ValueError):
            reset_password(
                self.db, self.email, code, "new12345", "different"
            )

        self.assertEqual(self.user()["digest"], old_digest)

    def test_short_new_password(self):
        self.register_user()
        code = issue_code(self.db, self.email)
        old_digest = self.user()["digest"]

        with self.assertRaises(ValueError):
            reset_password(
                self.db, self.email, code, "short", "short"
            )

        self.assertEqual(self.user()["digest"], old_digest)

    def test_recovery_code_cannot_be_reused(self):
        self.register_user()
        code = issue_code(self.db, self.email)

        reset_password(
            self.db, self.email, code, "new12345", "new12345"
        )

        with self.assertRaises(ValueError):
            reset_password(
                self.db, self.email, code, "other123", "other123"
            )

        row = self.user()
        self.assertEqual(row["digest"], digest("new12345", row["salt"]))


class Equipment(unittest.TestCase):
    """Регрессионные проверки каталога и подбора техники."""

    def test_shared_catalog(self):
        self.assertIs(selection.CATALOG, equipment_data.CATALOG)

    def test_tractor_ranking(self):
        items = selection.recommend_equipment("трактор", 70)
        self.assertEqual([x["equipment_id"] for x in items], [2, 1])

    def test_invalid_area(self):
        for area in ("abc", -1, 0, "nan"):
            with self.subTest(area=area):
                with self.assertRaises(ValueError):
                    selection.recommend_equipment("трактор", area)

    def test_outside_range(self):
        self.assertEqual(selection.recommend_equipment("трактор", 201), [])


if __name__ == "__main__":
    unittest.main(verbosity=2)
