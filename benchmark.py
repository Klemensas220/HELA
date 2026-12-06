
import os
import time
import tempfile
import statistics
import platform

from pathlib import Path
from datetime import date
from contextlib import closing
from unittest.mock import patch
from fastapi.testclient import TestClient

from backend import database as db
from backend.main import app


RECORDS = 5000
RUNS = 5
TARGET_MS = 1000


def seed_data():
    rows = []
    today = date.today()
    current_month = today.year * 12 + today.month - 1

    for i in range(RECORDS):
        year, month = divmod(current_month - 6 + i % 6, 12)

        rows.append((
            1, 10.0, "Maistas", "Benchmark",
            f"{year:04d}-{month + 1:02d}-10"
        ))

    # Kitos šeimos duomenys neturi patekti į analizę.
    for i in range(100):
        rows.append((2, 1000.0, "Kita", "Benchmark", "2025-01-10"))

    with closing(db.get_connection()) as connection:
        with connection:
            connection.executemany("""
                INSERT INTO expenses
                (client_id, amount, category, description, spent_on)
                VALUES (?, ?, ?, ?, ?)
            """, rows)


def benchmark(api):
    seed_data()

    response = api.post("/login", json={
        "username": "admin_a",
        "password": "benchmark-password-only"
    })
    response.raise_for_status()

    headers = {
        "Authorization": "Bearer " + response.json()["access_token"]
    }

    print("HELA PERFORMANCE BENCHMARK")
    print(f"OS: {platform.platform()}")
    print(f"Python: {platform.python_version()}")
    print(f"Records: {RECORDS}")
    print(f"Target: {TARGET_MS} ms")
    print("Mode: TestClient + SQLite, without network latency")

    times = []

    for i in range(RUNS):
        start = time.perf_counter()

        response = api.get("/analysis/1", headers=headers)
        response.raise_for_status()
        result = response.json()

        elapsed = (time.perf_counter() - start) * 1000
        times.append(elapsed)

        if result["total"] != RECORDS * 10:
            raise RuntimeError("Incorrect analysis result")

        print(f"Run {i + 1}: {elapsed:.2f} ms")

    response = api.get("/analysis/2", headers=headers)

    if response.status_code != 403:
        raise RuntimeError("Client isolation failed")

    print(f"Average: {statistics.mean(times):.2f} ms")
    print(f"Maximum: {max(times):.2f} ms")
    print("Analysis result: PASS")
    print("Client isolation: PASS")

    if max(times) >= TARGET_MS:
        raise RuntimeError("Performance target not achieved")

    print("PASS: All runs completed within 1000 ms")


def main():
    with tempfile.TemporaryDirectory() as temp:
        with patch.object(db, "DB_PATH", Path(temp) / "benchmark.db"):
            with patch.dict(os.environ, {
                "HELA_JWT_SECRET": "benchmark-secret-only-" * 4,
                "HELA_DEMO_PASSWORD": "benchmark-password-only"
            }):
                with TestClient(app) as api:
                    benchmark(api)


if __name__ == "__main__":
    main()
