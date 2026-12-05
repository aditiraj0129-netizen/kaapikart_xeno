"""Tests for support cases, scope requests, tracker and database setup."""
from datetime import date

import pytest

from database.db import get_connection, init_db, read_table
from modules.implementation_tracker import progress, set_check, update_task
from modules.support_manager import create_case, create_scope_request, overdue_cases, update_case


@pytest.fixture
def conn(tmp_path):
    c = get_connection(tmp_path / "test.db")
    init_db(c)
    yield c
    c.close()


def test_init_db_is_idempotent(conn):
    init_db(conn)
    init_db(conn)
    assert len(read_table(conn, "customers")) == 10
    assert len(read_table(conn, "transactions")) == 15
    assert len(read_table(conn, "implementation_tasks")) == 16
    assert len(read_table(conn, "readiness_checks")) == 8


def test_create_adyar_case_normalises_mobile(conn):
    cid = create_case(conn, "Suresh", "+91 90034 56789", "Adyar",
                      "Customer told she has zero points", "Implementation Intern",
                      "High", "", "2026-06-16", "2026-06-15")
    row = read_table(conn, "support_cases").iloc[0]
    assert cid == 1 and row["customer_mobile"] == "9003456789" and row["status"] == "Open"


def test_case_validation(conn):
    with pytest.raises(ValueError):
        create_case(conn, "Suresh", "98765", "Adyar", "x", "Owner")
    with pytest.raises(ValueError):
        create_case(conn, "Suresh", "", "Adyar", "", "Owner")
    with pytest.raises(ValueError):
        create_case(conn, "Suresh", "", "Adyar", "x", "Owner", expected_response="2026-01-01",
                    created_on="2026-06-15")


def test_resolve_requires_notes(conn):
    cid = create_case(conn, "Suresh", "", "Adyar", "zero points", "Owner", created_on="2026-06-15",
                      expected_response="2026-06-16")
    with pytest.raises(ValueError):
        update_case(conn, cid, status="Resolved")
    update_case(conn, cid, status="Resolved", resolution_notes="Bill reached Xeno late; points now visible")
    assert read_table(conn, "support_cases").iloc[0]["status"] == "Resolved"


def test_overdue_cases(conn):
    create_case(conn, "Suresh", "", "Adyar", "zero points", "Owner",
                created_on="2026-06-15", expected_response="2026-06-16")
    cases = read_table(conn, "support_cases")
    assert len(overdue_cases(cases, today=date(2026, 6, 20))) == 1
    assert len(overdue_cases(cases, today=date(2026, 6, 15))) == 0


def test_referral_logged_as_out_of_scope(conn):
    create_scope_request(conn, "Suresh", "Launch referral programme next week", in_contract=False)
    row = read_table(conn, "scope_requests").iloc[0]
    assert row["in_contract"] == "No"
    assert "account team" in row["next_step"] and "no commitment" in row["next_step"]
    assert read_table(conn, "support_cases").empty  # not mixed with support cases


def test_tracker_update_and_progress(conn):
    update_task(conn, "W1-1", "Completed", "Kick-off done")
    set_check(conn, "RC1", True, "Lookup tested")
    p = progress(read_table(conn, "implementation_tasks"), read_table(conn, "readiness_checks"))
    assert p["tasks_done"] == 1 and p["checks_done"] == 1 and not p["ready_for_go_live"]
    with pytest.raises(ValueError):
        update_task(conn, "W1-1", "Done")


def test_automated_verification_updates_tracker(conn):
    from pathlib import Path
    import pandas as pd
    from modules.data_cleaner import clean_customers, load_customers
    from modules.implementation_tracker import apply_verification, verify_all

    root = Path(__file__).resolve().parent.parent
    cleaning = clean_customers(load_customers(root / "data" / "customers.csv"), date(2026, 6, 15))
    tx = pd.read_csv(root / "data" / "transactions.csv", dtype=str, keep_default_na=False)
    results = verify_all(cleaning, tx, date(2026, 6, 15))

    for check in ["DATA", "RC1", "RC3", "RC4", "RC5", "RC6", "RC7"]:
        assert results[check][0] is True, check
    assert results["RC2"][0] is False          # T107 and T109 are real problems
    assert "T Nagar" in results["RC2"][1]

    apply_verification(conn, results, "15 Jun 2026")
    tasks = read_table(conn, "implementation_tasks").set_index("task_id")
    checks = read_table(conn, "readiness_checks").set_index("check_id")
    assert tasks.loc["W2-1", "status"] == "Completed"
    assert tasks.loc["W2-3", "status"] == "Completed"
    assert tasks.loc["W3-2", "status"] == "Completed"
    assert tasks.loc["W3-1", "status"] == "In Progress"   # blocked by store bill problems
    assert tasks.loc["W1-2", "status"] == "Pending"       # client task: never auto-completed
    assert checks.loc["RC8", "done"] == 0                 # client approval stays manual
    assert checks.loc["RC4", "evidence"].startswith("PASS")
