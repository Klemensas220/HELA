import sqlite3
import os
import math
from pathlib import Path
from contextlib import closing

DB_PATH = Path(os.environ.get("HELA_DB_PATH", str(Path(__file__).resolve().parent / "hela.db")))


def get_connection():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


def create_database():
    with closing(get_connection()) as connection:
        with connection:
            connection.execute("""
                CREATE TABLE IF NOT EXISTS clients (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL
                )
            """)
            connection.execute("""
                CREATE TABLE IF NOT EXISTS expenses (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    client_id INTEGER NOT NULL,
                    amount REAL NOT NULL CHECK (amount > 0),
                    category TEXT NOT NULL,
                    description TEXT,
                    spent_on TEXT NOT NULL,
                    FOREIGN KEY (client_id) REFERENCES clients(id)
                )
            """)
            connection.execute("""
                INSERT OR IGNORE INTO clients (id, name)
                VALUES (1, 'Šeima A'), (2, 'Šeima B')
            """)


def get_clients():
    with closing(get_connection()) as connection:
        return [dict(row) for row in connection.execute(
            "SELECT id, name FROM clients ORDER BY id"
        ).fetchall()]


def validate_client(connection, client_id):
    found = connection.execute("SELECT 1 FROM clients WHERE id = ?", (client_id,)).fetchone()
    if not found:
        raise ValueError("Klientas nerastas")


def add_expense(client_id, amount, category, description, spent_on):
    if not math.isfinite(amount) or amount <= 0:
        raise ValueError("Neigiama suma arba nulis")
    with closing(get_connection()) as connection:
        with connection:
            validate_client(connection, client_id)
            cursor = connection.execute("""
                INSERT INTO expenses (client_id, amount, category, description, spent_on)
                VALUES (?, ?, ?, ?, ?)
            """, (client_id, amount, category, description, spent_on))
            return cursor.lastrowid


def get_expenses(client_id):
    with closing(get_connection()) as connection:
        validate_client(connection, client_id)
        return [dict(row) for row in connection.execute("""
            SELECT id, client_id, amount, category, description, spent_on
            FROM expenses WHERE client_id = ?
            ORDER BY spent_on DESC, id DESC
        """, (client_id,)).fetchall()]


def update_expense(expense_id, client_id, amount, category, description, spent_on):
    if not math.isfinite(amount) or amount <= 0:
        raise ValueError("Suma turi būti didesnė už 0")
    with closing(get_connection()) as connection:
        with connection:
            validate_client(connection, client_id)
            cursor = connection.execute("""
                UPDATE expenses
                SET amount = ?, category = ?, description = ?, spent_on = ?
                WHERE id = ? AND client_id = ?
            """, (amount, category, description, spent_on, expense_id, client_id))
            return cursor.rowcount > 0


def delete_expense(expense_id, client_id):
    with closing(get_connection()) as connection:
        with connection:
            validate_client(connection, client_id)
            cursor = connection.execute(
                "DELETE FROM expenses WHERE id = ? AND client_id = ?",
                (expense_id, client_id)
            )
            return cursor.rowcount > 0


def create_saas_tables():
    """Naujos lentelės; esamų II etapo išlaidų neliečiame."""
    with closing(get_connection()) as connection:
        with connection:
            connection.execute("""CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT NOT NULL UNIQUE,
                password_hash TEXT NOT NULL,
                client_id INTEGER NOT NULL REFERENCES clients(id),
                role TEXT NOT NULL CHECK(role IN ('admin', 'member'))
            )""")
            connection.execute("""CREATE TABLE IF NOT EXISTS client_settings (
                client_id INTEGER PRIMARY KEY REFERENCES clients(id),
                budget REAL NOT NULL DEFAULT 800 CHECK(budget > 0),
                forecast_method TEXT NOT NULL DEFAULT 'moving_average',
                sensitivity REAL NOT NULL DEFAULT 3 CHECK(sensitivity BETWEEN 1 AND 6)
            )""")
            connection.execute("""INSERT OR IGNORE INTO client_settings(client_id)
                SELECT id FROM clients""")
            # Indeksas spartina filtravimą ir rikiavimą pagal klientą.
            connection.execute("""CREATE INDEX IF NOT EXISTS idx_expenses_client_date
                ON expenses(client_id, spent_on DESC, id DESC)""")


def seed_demo_users():
    from backend.security import hash_password
    password = os.environ.get("HELA_DEMO_PASSWORD", "")
    with closing(get_connection()) as connection:
        with connection:
            for username, client_id, role in [("admin_a", 1, "admin"), ("member_a", 1, "member"),
                                               ("admin_b", 2, "admin"), ("member_b", 2, "member")]:
                exists = connection.execute("SELECT 1 FROM users WHERE username=?", (username,)).fetchone()
                if not exists:
                    if len(password) < 12:
                        raise RuntimeError("Pirmam paleidimui nustatykite HELA_DEMO_PASSWORD (bent 12 simbolių)")
                    connection.execute("INSERT INTO users(username,password_hash,client_id,role) VALUES(?,?,?,?)",
                                       (username, hash_password(password), client_id, role))


def get_user_by_name(username):
    with closing(get_connection()) as connection:
        row = connection.execute("SELECT * FROM users WHERE username=?", (username,)).fetchone()
        return dict(row) if row else None


def get_user_by_id(user_id):
    with closing(get_connection()) as connection:
        row = connection.execute("SELECT id, username, client_id, role FROM users WHERE id=?", (user_id,)).fetchone()
        return dict(row) if row else None


def get_settings(client_id):
    with closing(get_connection()) as connection:
        row = connection.execute("SELECT * FROM client_settings WHERE client_id=?", (client_id,)).fetchone()
        return dict(row) if row else None


def update_settings(client_id, budget, method, sensitivity):
    with closing(get_connection()) as connection:
        with connection:
            connection.execute("""UPDATE client_settings SET budget=?, forecast_method=?, sensitivity=?
                WHERE client_id=?""", (budget, method, sensitivity, client_id))
    return get_settings(client_id)
