"""Проверка интеграции UC-01, UC-03 и UC-04 без реальной базы и Ollama."""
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
    def setUp(self):
        self.db = connect(":memory:")
        self.addCleanup(self.db.close)
        self.email = "demo@example.org"
        self.args = (self.db, "Иван Иванов", self.email, "demo1234", "demo1234")

    def test_registration(self):
        uid = register(*self.args, True)
        self.assertEqual(find_user(self.db, self.email)["id"], uid)

    def test_no_consent(self):
        self.assertRaises(ValueError, register, *self.args, False)
        self.assertIsNone(find_user(self.db, self.email))

    def test_duplicate_email(self):
        register(*self.args, True)
        self.assertRaises(ValueError, register, *self.args, True)

    def test_reset_after_registration(self):
        register(*self.args, True)
        code = issue_code(self.db, self.email)
        reset_password(self.db, self.email, code, "new12345", "new12345")
        row = find_user(self.db, self.email)
        self.assertEqual(row["digest"], digest("new12345", row["salt"]))
        self.assertRaises(ValueError, reset_password, self.db, self.email,
                          code, "other123", "other123")

    def test_expired_code(self):
        register(*self.args, True)
        code = issue_code(self.db, self.email)
        self.db.execute("UPDATE users SET expires=0")
        self.assertRaises(ValueError, reset_password, self.db, self.email,
                          code, "new12345", "new12345")
        row = find_user(self.db, self.email)
        self.assertEqual(row["digest"], digest("demo1234", row["salt"]))


class Equipment(unittest.TestCase):
    def test_shared_catalog(self):
        self.assertIs(selection.CATALOG, equipment_data.CATALOG)

    def test_tractor_ranking(self):
        items = selection.recommend_equipment("трактор", 70)
        self.assertEqual([x["equipment_id"] for x in items], [2, 1])

    def test_invalid_area(self):
        for area in ("abc", -1, 0, "nan"):
            with self.subTest(area=area):
                self.assertRaises(ValueError, selection.recommend_equipment, "трактор", area)

    def test_outside_range(self):
        self.assertEqual(selection.recommend_equipment("трактор", 201), [])


if __name__ == "__main__":
    unittest.main(verbosity=2)
