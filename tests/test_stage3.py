
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from fastapi.testclient import TestClient
from backend import database as db
from backend.main import app
from backend.analysis import forecast_expenses, detect_anomalies, analyze_budget


def history(values, category="Pramogos"):
    return [
        {"amount": v, "category": category,
         "spent_on": f"2026-{i:02d}-10"}
        for i, v in enumerate(values, 1)
    ]


class TestAnalysis(unittest.TestCase):

    def test_strategies(self):
        rows = history([100, 200, 300])

        for method, expected in [
            ("moving_average", 200),
            ("weighted_average", 230),
            ("linear_regression", 400)
        ]:
            with self.subTest(method=method):
                self.assertEqual(
                    forecast_expenses(rows, method)["forecast"], expected
                )

    def test_auto_backtest(self):
        result = forecast_expenses(
            history([100, 200, 300, 400, 500, 600]), "auto"
        )

        self.assertEqual(result["selected_method"], "linear_regression")
        self.assertEqual(result["forecast"], 700)
        self.assertEqual(result["mae"]["linear_regression"], 0)
        self.assertEqual(result["backtest_count"], 3)

    def test_gap(self):
        rows = history([100, 200, 300, 400])
        del rows[2]
        self.assertIsNone(forecast_expenses(rows)["forecast"])

    def test_budget_over_limit(self):
        result = analyze_budget(
            history([100, 200, 300]),
            250,
            "linear_regression"
        )

        self.assertEqual(result["forecast"], 400)
        self.assertEqual(result["forecast_month"], "2026-04")
        self.assertEqual(result["remaining"], -150)
        self.assertEqual(result["overspending"], 150)
        self.assertEqual(result["usage_percent"], 160)
        self.assertEqual(result["status"], "over_budget")

    def test_budget_within_limit(self):
        result = analyze_budget(history([100, 200, 300]), 250)

        self.assertEqual(result["remaining"], 50)
        self.assertEqual(result["overspending"], 0)
        self.assertEqual(result["usage_percent"], 80)
        self.assertEqual(result["status"], "within_budget")

    def test_budget_exact_limit(self):
        result = analyze_budget(history([100, 200, 300]), 200)

        self.assertEqual(result["remaining"], 0)
        self.assertEqual(result["overspending"], 0)
        self.assertEqual(result["status"], "at_limit")

    def test_budget_insufficient_data(self):
        result = analyze_budget(history([100, 200]), 250)

        self.assertEqual(result["status"], "insufficient_data")
        self.assertIsNone(result["forecast"])
        self.assertIsNone(result["remaining"])
        self.assertIsNone(result["overspending"])
        self.assertIsNone(result["usage_percent"])

    def test_anomalies_sensitivity(self):
        rows = history([100, 100, 150])

        self.assertEqual(len(detect_anomalies(rows, 1)), 1)
        self.assertEqual(len(detect_anomalies(rows, 3)), 0)
        self.assertEqual(
            len(detect_anomalies(history([100, 120, 500]))), 1
        )


class TestSaas(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        temp = cls.enterClassContext(tempfile.TemporaryDirectory())

        cls.enterClassContext(
            patch.object(db, "DB_PATH", Path(temp) / "test.db")
        )

        cls.enterClassContext(patch.dict(os.environ, {
            "HELA_JWT_SECRET": "test-secret-only-" * 4,
            "HELA_DEMO_PASSWORD": "test-password-only"
        }))

        cls.api = cls.enterClassContext(TestClient(app))

        for client_id in [1, 2]:
            for row in history([100, 200, 300]):
                db.add_expense(
                    client_id,
                    row["amount"],
                    row["category"],
                    "",
                    row["spent_on"]
                )

        cls.a = cls.login("admin_a")
        cls.b = cls.login("admin_b")
        cls.member = cls.login("member_a")

    @classmethod
    def login(cls, name):
        response = cls.api.post("/login", json={
            "username": name,
            "password": "test-password-only"
        })

        assert response.status_code == 200, response.text

        return {
            "Authorization":
                "Bearer " + response.json()["access_token"]
        }

    def test_unauthorized(self):
        self.assertEqual(
            self.api.get("/expenses/1").status_code,
            401
        )

        self.assertEqual(
            self.api.get(
                "/expenses/1",
                headers={"Authorization": "Bearer invalid"}
            ).status_code,
            401
        )

        self.assertEqual(
            self.api.post("/login", json={
                "username": "admin_a",
                "password": "wrong"
            }).status_code,
            401
        )

    def test_cross_tenant(self):
        for path in [
            "/expenses/2",
            "/analysis/2",
            "/anomalies/2",
            "/forecast/2",
            "/settings/2",
            "/budget/2"
        ]:
            self.assertEqual(
                self.api.get(path, headers=self.a).status_code,
                403
            )

        other = self.api.get(
            "/expenses/2",
            headers=self.b
        ).json()[0]

        url = f'/expenses/{other["id"]}'

        payload = {
            "client_id": 2,
            "amount": 5,
            "category": "Maistas",
            "spent_on": "2026-03-10T00:00:00"
        }

        self.assertEqual(
            self.api.post(
                "/expense",
                headers=self.a,
                json=payload
            ).status_code,
            403
        )

        self.assertEqual(
            self.api.put(
                url,
                headers=self.a,
                json=payload
            ).status_code,
            403
        )

        payload["client_id"] = 1

        self.assertEqual(
            self.api.put(
                url,
                headers=self.a,
                json=payload
            ).status_code,
            404
        )

        self.assertEqual(
            self.api.delete(
                url + "?client_id=1",
                headers=self.a
            ).status_code,
            404
        )

        self.assertEqual(
            self.api.delete(
                url + "?client_id=2",
                headers=self.a
            ).status_code,
            403
        )

        self.assertEqual(
            self.api.get(
                "/expenses/2",
                headers=self.b
            ).json()[0],
            other
        )

    def test_role_and_crud(self):
        payload = {
            "client_id": 1,
            "amount": 25,
            "category": "Maistas",
            "spent_on": "2026-03-10T00:00:00"
        }

        r = self.api.post(
            "/expense",
            headers=self.member,
            json=payload
        )

        self.assertEqual(r.status_code, 200)

        expense_id = r.json()["expense_id"]
        url = f"/expenses/{expense_id}"

        try:
            payload["amount"] = 30

            self.assertEqual(
                self.api.put(
                    url,
                    headers=self.member,
                    json=payload
                ).status_code,
                200
            )

            self.assertEqual(
                self.api.delete(
                    url + "?client_id=1",
                    headers=self.member
                ).status_code,
                403
            )

            self.assertEqual(
                self.api.delete(
                    url + "?client_id=1",
                    headers=self.a
                ).status_code,
                200
            )

        finally:
            db.delete_expense(expense_id, 1)

        payload["amount"] = -50

        self.assertEqual(
            self.api.post(
                "/expense",
                headers=self.a,
                json=payload
            ).status_code,
            422
        )

    def test_budget_api(self):
        original = db.get_settings(1)

        other_before = self.api.get(
            "/budget/2",
            headers=self.b
        ).json()

        new = {
            "budget": 250,
            "forecast_method": "linear_regression",
            "sensitivity": 3
        }

        self.assertEqual(
            self.api.get("/budget/1").status_code,
            401
        )

        self.assertEqual(
            self.api.get(
                "/budget/2",
                headers=self.a
            ).status_code,
            403
        )

        self.assertEqual(
            self.api.put(
                "/settings/1",
                headers=self.member,
                json=new
            ).status_code,
            403
        )

        self.assertEqual(
            self.api.put(
                "/settings/2",
                headers=self.a,
                json=new
            ).status_code,
            403
        )

        try:
            self.assertEqual(
                self.api.put(
                    "/settings/1",
                    headers=self.a,
                    json=new
                ).status_code,
                200
            )

            response = self.api.get(
                "/budget/1",
                headers=self.a
            )

            self.assertEqual(response.status_code, 200)

            result = response.json()

            self.assertEqual(result["budget"], 250)
            self.assertEqual(result["forecast"], 400)
            self.assertEqual(result["overspending"], 150)
            self.assertEqual(result["status"], "over_budget")

            self.assertEqual(
                self.api.get(
                    "/budget/1",
                    headers=self.member
                ).json(),
                result
            )

            self.assertEqual(
                self.api.get(
                    "/budget/2",
                    headers=self.b
                ).json(),
                other_before
            )

        finally:
            db.update_settings(
                1,
                original["budget"],
                original["forecast_method"],
                original["sensitivity"]
            )

    def test_budget_validation(self):
        for amount in [0, -10, 0.001, 250.001]:
            with self.subTest(amount=amount):
                self.assertEqual(
                    self.api.put(
                        "/settings/1",
                        headers=self.a,
                        json={
                            "budget": amount,
                            "forecast_method": "moving_average",
                            "sensitivity": 3
                        }
                    ).status_code,
                    422
                )

    def test_settings_isolated(self):
        new = {
            "budget": 800,
            "forecast_method": "linear_regression",
            "sensitivity": 2
        }

        self.assertEqual(
            self.api.put(
                "/settings/1",
                headers=self.member,
                json=new
            ).status_code,
            403
        )

        self.assertEqual(
            self.api.put(
                "/settings/2",
                headers=self.a,
                json=new
            ).status_code,
            403
        )

        try:
            self.assertEqual(
                self.api.put(
                    "/settings/1",
                    headers=self.a,
                    json=new
                ).status_code,
                200
            )

            self.assertEqual(
                self.api.get(
                    "/forecast/1",
                    headers=self.a
                ).json()["forecast"],
                400
            )

            self.assertEqual(
                self.api.get(
                    "/forecast/2",
                    headers=self.b
                ).json()["forecast"],
                200
            )

            self.assertEqual(db.get_settings(1)["sensitivity"], 2)
            self.assertEqual(db.get_settings(2)["sensitivity"], 3)

        finally:
            db.update_settings(1, 800, "moving_average", 3)


if __name__ == "__main__":
    unittest.main()
