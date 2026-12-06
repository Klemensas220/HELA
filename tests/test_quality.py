
import unittest
from datetime import date, timedelta
from pydantic import ValidationError

from backend.schemas import ExpenseCreate
from backend.analysis import analyze_expense, forecast_expenses, analyze_budget


class TestQuality(unittest.TestCase):

    def expense_data(self):
        return {
            "client_id": 1,
            "amount": 25.50,
            "category": "Maistas",
            "spent_on": date.today().isoformat()
        }

    def history(self):
        return [
            {"amount": 100, "category": "Maistas", "spent_on": "2026-09-10"},
            {"amount": 100, "category": "Maistas", "spent_on": "2026-10-10"},
            {"amount": 100, "category": "Maistas", "spent_on": "2026-11-10"}
        ]

    def test_future_date_rejected(self):
        data = self.expense_data()
        data["spent_on"] = (date.today() + timedelta(days=1)).isoformat()

        with self.assertRaises(ValidationError):
            ExpenseCreate(**data)

    def test_fractional_cent_rejected(self):
        data = self.expense_data()
        data["amount"] = 10.001

        with self.assertRaises(ValidationError):
            ExpenseCreate(**data)

    def test_empty_category_rejected(self):
        data = self.expense_data()
        data["category"] = "   "

        with self.assertRaises(ValidationError):
            ExpenseCreate(**data)

    def test_category_trimmed(self):
        data = self.expense_data()
        data["category"] = "  Maistas  "

        expense = ExpenseCreate(**data)
        self.assertEqual(expense.category, "Maistas")

    def test_money_precision(self):
        rows = [
            {"amount": 0.1, "category": "Maistas", "spent_on": "2026-11-01"},
            {"amount": 0.2, "category": "Maistas", "spent_on": "2026-11-02"}
        ]

        result = analyze_expense(rows)
        self.assertEqual(result["total"], 0.3)
        self.assertEqual(result["monthly"]["2026-11"], 0.3)

    def test_current_month_excluded(self):
        rows = self.history()
        rows.append({
            "amount": 10,
            "category": "Maistas",
            "spent_on": "2026-12-03"
        })

        result = forecast_expenses(rows, as_of=date(2026, 12, 5))
        self.assertEqual(result["forecast"], 100)
        self.assertEqual(result["forecast_month"], "2026-12")
        self.assertNotIn("2026-12", result["based_on_months"])

    def test_future_expenses_excluded(self):
        rows = self.history()
        rows.append({
            "amount": 50000,
            "category": "Maistas",
            "spent_on": "2027-01-10"
        })

        result = forecast_expenses(rows, as_of=date(2026, 12, 5))
        self.assertEqual(result["forecast"], 100)

    def test_stale_history_warning(self):
        result = forecast_expenses(
            self.history(), as_of=date(2027, 3, 5)
        )

        self.assertTrue(result["warning"])

    def test_budget_uses_completed_months(self):
        result = analyze_budget(
            self.history(), 80, as_of=date(2026, 12, 5)
        )

        self.assertEqual(result["forecast"], 100)
        self.assertEqual(result["overspending"], 20)
        self.assertEqual(result["status"], "over_budget")


if __name__ == "__main__":
    unittest.main()
