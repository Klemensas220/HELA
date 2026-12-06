import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from backend import database
from backend.analysis import forecast_expenses


class TestHela(unittest.TestCase):
    def test_normal_forecast(self):
        expenses = [
            {"amount": 100, "spent_on": "2026-01-10"},
            {"amount": 120, "spent_on": "2026-02-10"},
            {"amount": 500, "spent_on": "2026-03-10"}
        ]
        result = forecast_expenses(expenses)
        self.assertEqual(result["forecast"], 240.0)
        self.assertEqual(result["based_on_months"], ["2026-01", "2026-02", "2026-03"])

    def test_forecast_not_enough_months(self):
        result = forecast_expenses([
            {"amount": 100, "spent_on": "2026-01-10"},
            {"amount": 200, "spent_on": "2026-02-10"}
        ])
        self.assertIsNone(result["forecast"])
        self.assertEqual(result["message"], "Prognozei reikia bent 3 mėnesių duomenų")

    def test_negative_expenses(self):
        with self.assertRaisesRegex(ValueError, "Neigiama suma"):
            database.add_expense(1, -50, "Maistas", "Testinis pirkinys", "2026-11-10")

    def test_client_data_isolation(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            with patch.object(database, "DB_PATH", Path(temp_dir) / "test_hela.db"):
                database.create_database()
                first_id = database.add_expense(1, 50, "Maistas", "A", "2026-11-10")
                second_id = database.add_expense(2, 100, "Transportas", "B", "2026-11-10")
                a = database.get_expenses(1)
                b = database.get_expenses(2)
                self.assertEqual(len(a), 1)
                self.assertEqual(len(b), 1)
                self.assertEqual(a[0]["client_id"], 1)
                self.assertEqual(b[0]["client_id"], 2)
                self.assertEqual(a[0]["amount"], 50)
                self.assertEqual(b[0]["amount"], 100)
                self.assertFalse(database.update_expense(second_id, 1, 999, "Kita", "X", "2026-11-10"))
                self.assertFalse(database.delete_expense(second_id, 1))
                self.assertEqual(database.get_expenses(2)[0]["amount"], 100)
                self.assertEqual(database.get_expenses(1)[0]["id"], first_id)


if __name__ == "__main__":
    unittest.main()
