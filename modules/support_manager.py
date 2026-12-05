"""
Post-go-live support case management (Task 4).

Support cases (like the Adyar zero-points complaint) and out-of-scope
requests (like the referral programme) are kept in SEPARATE tables,
so a scope request is never mistaken for a bug or a promised feature.
"""

from datetime import date, datetime

from modules.data_cleaner import normalize_mobile

PRIORITIES = ["Low", "Medium", "High", "Critical"]
CASE_STATUSES = ["Open", "Investigating", "Waiting for client", "Resolved", "Closed"]


def _parse_day(value):
    if isinstance(value, date):
        return value
    return datetime.strptime(str(value), "%Y-%m-%d").date()


def create_case(conn, reported_by, customer_mobile, store, issue, owner,
                priority="High", transaction_id="", expected_response=None, created_on=None):
    """Validate inputs and save a new support case. Returns the new case id."""
    if not issue or not issue.strip():
        raise ValueError("Issue description is required")
    if priority not in PRIORITIES:
        raise ValueError(f"Priority must be one of {PRIORITIES}")
    if not owner or not owner.strip():
        raise ValueError("Every case needs an owner")

    created = _parse_day(created_on) if created_on else date.today()

    mobile = ""
    if customer_mobile and str(customer_mobile).strip():
        mobile, problem = normalize_mobile(customer_mobile)
        if problem:
            raise ValueError(f"Customer mobile is not valid: {problem}")

    expected = _parse_day(expected_response) if expected_response else created
    if expected < created:
        raise ValueError("Expected response date cannot be before the case date")

    cur = conn.execute(
        """INSERT INTO support_cases (created_on, reported_by, customer_mobile, store,
           transaction_id, issue, owner, priority, status, expected_response, resolution_notes)
           VALUES (?,?,?,?,?,?,?,?,?,?,?)""",
        (created.isoformat(), reported_by, mobile, store, transaction_id, issue.strip(),
         owner.strip(), priority, "Open", expected.isoformat(), ""),
    )
    conn.commit()
    return cur.lastrowid


def update_case(conn, case_id, status=None, resolution_notes=None, owner=None,
                priority=None, expected_response=None):
    """Update one case. Resolving/closing a case requires resolution notes."""
    row = conn.execute("SELECT * FROM support_cases WHERE case_id = ?", (case_id,)).fetchone()
    if row is None:
        raise ValueError(f"Case {case_id} does not exist")

    if status is not None and status not in CASE_STATUSES:
        raise ValueError(f"Status must be one of {CASE_STATUSES}")
    if priority is not None and priority not in PRIORITIES:
        raise ValueError(f"Priority must be one of {PRIORITIES}")

    notes = resolution_notes if resolution_notes is not None else row["resolution_notes"]
    if status in ("Resolved", "Closed") and not (notes or "").strip():
        raise ValueError("Add resolution notes before resolving or closing a case")

    new_expected = row["expected_response"]
    if expected_response is not None:
        exp = _parse_day(expected_response)
        if exp < _parse_day(row["created_on"]):
            raise ValueError("Expected response date cannot be before the case date")
        new_expected = exp.isoformat()

    conn.execute(
        """UPDATE support_cases SET status = ?, resolution_notes = ?, owner = ?,
           priority = ?, expected_response = ? WHERE case_id = ?""",
        (status or row["status"], notes, owner or row["owner"],
         priority or row["priority"], new_expected, case_id),
    )
    conn.commit()


def create_scope_request(conn, requested_by, request, in_contract=False, created_on=None):
    """
    Log a request that may be outside the contract.
    Out-of-contract requests are routed to the account team; they are
    never marked as available or promised.
    """
    if not request or not request.strip():
        raise ValueError("Request description is required")
    created = _parse_day(created_on) if created_on else date.today()
    next_step = ("Plan within current scope" if in_contract
                 else "Not in current contract. Route to Xeno account team for a scope discussion; no commitment made.")
    cur = conn.execute(
        """INSERT INTO scope_requests (created_on, requested_by, request, in_contract, status, next_step)
           VALUES (?,?,?,?,?,?)""",
        (created.isoformat(), requested_by, request.strip(),
         "Yes" if in_contract else "No", "Logged", next_step),
    )
    conn.commit()
    return cur.lastrowid


def overdue_cases(cases_df, today=None):
    """Open cases whose expected response date has passed."""
    if cases_df.empty:
        return cases_df
    today = today or date.today()
    open_mask = ~cases_df["status"].isin(["Resolved", "Closed"])
    late_mask = cases_df["expected_response"] < today.isoformat()
    return cases_df[open_mask & late_mask]
