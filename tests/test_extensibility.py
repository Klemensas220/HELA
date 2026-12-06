
import os
import tempfile
import unittest

from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient

from backend import database as db

from backend.forecast import (
    STRATEGIES,
    available_methods,
    backtest
)

from backend.analysis import forecast_expenses

from backend.main import app


class TestExtensibility(unittest.TestCase):

    def test_existing_strategies(self):

        methods = [
            ("moving_average", 200),
            ("weighted_average", 230),
            ("linear_regression", 400)
        ]

        for name, expected in methods:

            with self.subTest(method=name):

                result = STRATEGIES[name].predict(
                    [100, 200, 300]
                )

                self.assertAlmostEqual(
                    result,
                    expected
                )


    def test_median(self):

        result = STRATEGIES["median"].predict(
            [400, 450, 1500]
        )

        self.assertEqual(result, 450)

        result = STRATEGIES["median"].predict(
            [1500, 400, 450]
        )

        self.assertEqual(result, 450)


    def test_registration_and_backtest(self):

        ids = [
            method["id"]
            for method in available_methods()
        ]

        self.assertIn("median", ids)

        self.assertIn("auto", ids)

        self.assertEqual(
            len(ids),
            len(set(ids))
        )

        scores = backtest(
            [100, 200, 300, 400, 500, 600]
        )

        self.assertIn("median", scores)

        self.assertEqual(
            scores["linear_regression"],
            0
        )

        self.assertEqual(
            scores["median"],
            200
        )


    def test_analysis(self):

        rows = [
            {
                "amount": amount,
                "spent_on": f"2026-{i:02d}-10",
                "category": "Maistas"
            }
            for i, amount in enumerate(
                [400, 450, 1500],
                1
            )
        ]

        result = forecast_expenses(
            rows,
            "median"
        )

        self.assertEqual(
            result["forecast"],
            450
        )

        self.assertEqual(
            result["selected_method"],
            "median"
        )

        self.assertEqual(
            result["forecast_month"],
            "2026-04"
        )


    def test_api(self):

        with tempfile.TemporaryDirectory() as temp, \
             patch.object(
                 db,
                 "DB_PATH",
                 Path(temp) / "test.db"
             ), \
             patch.dict(os.environ, {
                 "HELA_JWT_SECRET":
                     "test-secret-only-" * 4,
                 "HELA_DEMO_PASSWORD":
                     "test-password-only"
             }), \
             TestClient(app) as api:

            def login(name):

                response = api.post(
                    "/login",
                    json={
                        "username": name,
                        "password": "test-password-only"
                    }
                )

                self.assertEqual(
                    response.status_code,
                    200
                )

                return {
                    "Authorization":
                        "Bearer "
                        + response.json()["access_token"]
                }

            a = login("admin_a")

            b = login("admin_b")

            member = login("member_a")

            for client_id in (1, 2):

                for i, amount in enumerate(
                    [400, 450, 1500],
                    1
                ):

                    db.add_expense(
                        client_id,
                        amount,
                        "Maistas",
                        "",
                        f"2026-{i:02d}-10"
                    )

            self.assertEqual(
                api.get(
                    "/forecast-methods"
                ).status_code,
                401
            )

            response = api.get(
                "/forecast-methods",
                headers=member
            )

            self.assertEqual(
                response.status_code,
                200
            )

            self.assertIn(
                "median",
                [
                    method["id"]
                    for method in response.json()
                ]
            )

            before = api.get(
                "/forecast/2",
                headers=b
            ).json()

            settings = {
                "budget": 400,
                "forecast_method": "median",
                "sensitivity": 3
            }

            self.assertEqual(
                api.put(
                    "/settings/1",
                    headers=member,
                    json=settings
                ).status_code,
                403
            )

            self.assertEqual(
                api.put(
                    "/settings/2",
                    headers=a,
                    json=settings
                ).status_code,
                403
            )

            self.assertEqual(
                api.put(
                    "/settings/1",
                    headers=a,
                    json=settings
                ).status_code,
                200
            )

            result = api.get(
                "/forecast/1",
                headers=a
            )

            self.assertEqual(
                result.status_code,
                200
            )

            self.assertEqual(
                result.json()["forecast"],
                450
            )

            budget = api.get(
                "/budget/1",
                headers=a
            )

            self.assertEqual(
                budget.status_code,
                200
            )

            self.assertEqual(
                budget.json()["overspending"],
                50
            )

            self.assertEqual(
                api.get(
                    "/forecast/2",
                    headers=b
                ).json(),
                before
            )

            settings["forecast_method"] = "unknown"

            self.assertEqual(
                api.put(
                    "/settings/1",
                    headers=a,
                    json=settings
                ).status_code,
                422
            )


if __name__ == "__main__":
    unittest.main()
