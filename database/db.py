"""
SQLite storage for the workbench.

init_db() is safe to run many times:
- tables use CREATE TABLE IF NOT EXISTS
- sample rows use INSERT OR IGNORE with fixed primary keys,
  so restarting the app never creates duplicate sample data.
"""

import os
import sqlite3
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
# KK_DB_PATH lets the demo recorder use its own database, so demo runs
# never add test cases to your normal database.
DEFAULT_DB_PATH = Path(os.environ.get("KK_DB_PATH", ROOT / "database" / "kaapi_kart.db"))
DATA_DIR = ROOT / "data"

SCHEMA = """
CREATE TABLE IF NOT EXISTS customers (
    customer_id TEXT PRIMARY KEY,
    name TEXT, mobile TEXT, email TEXT, date_of_birth TEXT,
    city TEXT, source TEXT, whatsapp_opt_in TEXT
);
CREATE TABLE IF NOT EXISTS transactions (
    bill_id TEXT PRIMARY KEY,
    mobile TEXT, bill_date TEXT, store TEXT, channel TEXT,
    amount REAL, type TEXT, original_bill_id TEXT
);
CREATE TABLE IF NOT EXISTS implementation_tasks (
    task_id TEXT PRIMARY KEY,
    week INTEGER, phase TEXT, task_name TEXT, description TEXT,
    owner TEXT, status TEXT, dependencies TEXT, notes TEXT
);
CREATE TABLE IF NOT EXISTS readiness_checks (
    check_id TEXT PRIMARY KEY,
    item TEXT, done INTEGER DEFAULT 0, evidence TEXT
);
CREATE TABLE IF NOT EXISTS support_cases (
    case_id INTEGER PRIMARY KEY AUTOINCREMENT,
    created_on TEXT, reported_by TEXT, customer_mobile TEXT, store TEXT,
    transaction_id TEXT, issue TEXT, owner TEXT, priority TEXT,
    status TEXT, expected_response TEXT, resolution_notes TEXT
);
CREATE TABLE IF NOT EXISTS scope_requests (
    request_id INTEGER PRIMARY KEY AUTOINCREMENT,
    created_on TEXT, requested_by TEXT, request TEXT,
    in_contract TEXT, status TEXT, next_step TEXT
);
"""


def get_connection(db_path=DEFAULT_DB_PATH):
    conn = sqlite3.connect(str(db_path), check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn


def init_db(conn, data_dir=DATA_DIR):
    """Create tables and load sample data once. Safe to call repeatedly."""
    conn.executescript(SCHEMA)

    customers = pd.read_csv(Path(data_dir) / "customers.csv", dtype=str, keep_default_na=False)
    conn.executemany(
        "INSERT OR IGNORE INTO customers VALUES (?,?,?,?,?,?,?,?)",
        customers[["customer_id", "name", "mobile", "email", "date_of_birth",
                   "city", "source", "whatsapp_opt_in"]].values.tolist(),
    )

    bills = pd.read_csv(Path(data_dir) / "transactions.csv", dtype=str, keep_default_na=False)
    conn.executemany(
        "INSERT OR IGNORE INTO transactions VALUES (?,?,?,?,?,?,?,?)",
        [[r["bill_id"], r["mobile"], r["bill_date"], r["store"], r["channel"],
          float(r["amount"]), r["type"], r["original_bill_id"]] for _, r in bills.iterrows()],
    )

    # Imported here to avoid a circular import
    from modules.implementation_tracker import DEFAULT_TASKS, READINESS_CHECKS
    conn.executemany(
        "INSERT OR IGNORE INTO implementation_tasks VALUES (?,?,?,?,?,?,?,?,?)",
        [[t["task_id"], t["week"], t["phase"], t["task_name"], t["description"],
          t["owner"], "Pending", t["dependencies"], ""] for t in DEFAULT_TASKS],
    )
    conn.executemany(
        "INSERT OR IGNORE INTO readiness_checks (check_id, item, done, evidence) VALUES (?,?,0,'')",
        READINESS_CHECKS,
    )
    conn.commit()


def read_table(conn, table):
    allowed = {"customers", "transactions", "implementation_tasks",
               "readiness_checks", "support_cases", "scope_requests"}
    if table not in allowed:
        raise ValueError(f"Unknown table: {table}")
    return pd.read_sql_query(f"SELECT * FROM {table}", conn)
