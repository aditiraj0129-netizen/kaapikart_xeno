"""
Go-live implementation tracker (Task 1).

The 4-week plan and the go-live readiness checklist are stored in SQLite
so status changes made in the app are kept between sessions.
"""

STATUSES = ["Pending", "In Progress", "Completed"]

PHASES = {
    1: "Discovery and data collection",
    2: "Data cleaning and configuration",
    3: "Integration testing and UAT",
    4: "Go-live and monitoring",
}

DEFAULT_TASKS = [
    # Week 1
    {"task_id": "W1-1", "week": 1, "task_name": "Kick-off call",
     "description": "Confirm scope, timeline and contacts with Neha and Suresh",
     "owner": "Xeno", "dependencies": "Client contacts available"},
    {"task_id": "W1-2", "week": 1, "task_name": "Share store master and billing system details",
     "description": "12 store names/codes/cities; POS vendor contact and data-sharing method",
     "owner": "Kaapi Kart", "dependencies": "W1-1"},
    {"task_id": "W1-3", "week": 1, "task_name": "Send full customer export",
     "description": "~40,000 customers from stores and Shopify, with field definitions",
     "owner": "Kaapi Kart", "dependencies": "W1-1"},
    {"task_id": "W1-4", "week": 1, "task_name": "Start WhatsApp and SMS sender registration",
     "description": "Client submits business details; Xeno guides the process",
     "owner": "Kaapi Kart", "dependencies": "W1-1"},
    {"task_id": "W1-5", "week": 1, "task_name": "Confirm open loyalty rule questions",
     "description": "Rounding on Gold bills; returns vs Gold and birthday bonus",
     "owner": "Kaapi Kart", "dependencies": "W1-1"},
    # Week 2
    {"task_id": "W2-1", "week": 2, "task_name": "Clean and de-duplicate customer data",
     "description": "Run data cleaner; produce cleaned file and exception report",
     "owner": "Xeno", "dependencies": "W1-3"},
    {"task_id": "W2-2", "week": 2, "task_name": "Client decisions on flagged records",
     "description": "Resolve identity conflicts, invalid numbers, bad dates",
     "owner": "Kaapi Kart", "dependencies": "W2-1"},
    {"task_id": "W2-3", "week": 2, "task_name": "Configure loyalty rules",
     "description": "Points, Gold threshold, multiplier, birthday bonus, returns",
     "owner": "Xeno", "dependencies": "W1-5"},
    {"task_id": "W2-4", "week": 2, "task_name": "Connect store and website bill feeds",
     "description": "Store billing and Shopify data reach Xeno (method to be confirmed)",
     "owner": "Xeno", "dependencies": "W1-2"},
    # Week 3
    {"task_id": "W3-1", "week": 3, "task_name": "Test bills from every store and the website",
     "description": "At least one bill per store visible with correct points",
     "owner": "Kaapi Kart", "dependencies": "W2-4"},
    {"task_id": "W3-2", "week": 3, "task_name": "Loyalty UAT",
     "description": "Run test cases incl. returns, birthday bonus, Gold threshold",
     "owner": "Xeno", "dependencies": "W2-3"},
    {"task_id": "W3-3", "week": 3, "task_name": "Approve campaign templates",
     "description": "Win-back message and offer approved by Neha",
     "owner": "Kaapi Kart", "dependencies": "W1-4"},
    {"task_id": "W3-4", "week": 3, "task_name": "Train store staff",
     "description": "Customer lookup by mobile; handling points questions",
     "owner": "Kaapi Kart", "dependencies": "W3-2"},
    # Week 4
    {"task_id": "W4-1", "week": 4, "task_name": "Pilot in 2 stores",
     "description": "Suggested: 1 Bangalore + 1 Chennai store for 2-3 days",
     "owner": "Kaapi Kart", "dependencies": "W3-1, W3-2, W3-4"},
    {"task_id": "W4-2", "week": 4, "task_name": "Go / no-go decision",
     "description": "Review readiness checklist with Neha and Suresh",
     "owner": "Xeno", "dependencies": "W4-1"},
    {"task_id": "W4-3", "week": 4, "task_name": "Go-live and daily hypercare",
     "description": "Daily check: bills per store, points credited, delivery reports",
     "owner": "Xeno", "dependencies": "W4-2"},
]
for _task in DEFAULT_TASKS:
    _task["phase"] = PHASES[_task["week"]]

READINESS_CHECKS = [
    ("RC1", "Customer lookup works with normalised mobile numbers"),
    ("RC2", "Store transactions tested from every store"),
    ("RC3", "Shopify (website) transactions tested"),
    ("RC4", "Points credited correctly on test bills"),
    ("RC5", "Return / reversal tested"),
    ("RC6", "Birthday bonus tested"),
    ("RC7", "Gold multiplier tested"),
    ("RC8", "Client approval received"),
]


def update_task(conn, task_id, status, notes=None):
    if status not in STATUSES:
        raise ValueError(f"Status must be one of {STATUSES}")
    cur = conn.execute("SELECT 1 FROM implementation_tasks WHERE task_id = ?", (task_id,))
    if cur.fetchone() is None:
        raise ValueError(f"Unknown task: {task_id}")
    if notes is None:
        conn.execute("UPDATE implementation_tasks SET status = ? WHERE task_id = ?", (status, task_id))
    else:
        conn.execute("UPDATE implementation_tasks SET status = ?, notes = ? WHERE task_id = ?",
                     (status, notes, task_id))
    conn.commit()


def set_check(conn, check_id, done, evidence=""):
    conn.execute("UPDATE readiness_checks SET done = ?, evidence = ? WHERE check_id = ?",
                 (1 if done else 0, evidence, check_id))
    conn.commit()


def progress(tasks_df, checks_df):
    """Return simple progress numbers for the dashboard."""
    total = len(tasks_df)
    done = int((tasks_df["status"] == "Completed").sum())
    in_progress = int((tasks_df["status"] == "In Progress").sum())
    checks_done = int(checks_df["done"].sum())
    return {
        "tasks_total": total,
        "tasks_done": done,
        "tasks_in_progress": in_progress,
        "tasks_pct": round(100 * done / total) if total else 0,
        "checks_total": len(checks_df),
        "checks_done": checks_done,
        "ready_for_go_live": checks_done == len(checks_df) and len(checks_df) > 0,
    }


# ---------------------------------------------------------------------------
# Automated verification
# ---------------------------------------------------------------------------
# Some plan tasks are work Xeno does INSIDE this prototype. Instead of a
# person ticking them, the app re-runs the real logic and marks them
# Completed only if the result is correct. Client tasks (files, approvals)
# stay manual because software cannot prove a person approved something.

from datetime import date as _date  # noqa: E402

GOLDEN_BILLS = [  # Appendix B, Ananya Rao, 2026 (fixed UAT test case)
    ("B1", _date(2026, 1, 10), 1200, "Purchase", ""),
    ("B2", _date(2026, 2, 14), 2450, "Purchase", ""),
    ("B3", _date(2026, 3, 5), 1800, "Purchase", ""),
    ("B4", _date(2026, 3, 20), 960, "Purchase", ""),
    ("B5", _date(2026, 4, 2), 735, "Purchase", ""),
    ("B6", _date(2026, 4, 10), 960, "Return", "B4"),
]
EXPECTED_BALANCES = [120, 365, 645, 789, 898, 754]

# Which plan task is proven by which checks
AUTO_TASKS = {
    "W2-1": ["DATA"],
    "W2-3": ["RC4", "RC5", "RC6", "RC7"],
    "W3-1": ["RC2", "RC3"],
    "W3-2": ["RC1", "RC4", "RC5", "RC6", "RC7"],
}
MANUAL_CHECKS = {"RC8"}  # client approval can only be recorded by a person


def _golden_ledger():
    from modules.loyalty_engine import Bill, calculate_points
    bills = [Bill(b, d, a, t, o) for b, d, a, t, o in GOLDEN_BILLS]
    return calculate_points(bills, birth_month=3, year=2026)


def verify_all(cleaning, transactions, reference_date):
    """
    Run every automatic check. Returns {check_id: (passed, evidence)}.
    'DATA' is the data-cleaning check used by task W2-1.
    """
    from modules.data_cleaner import normalize_mobile
    from modules.health_monitor import lookup_customer, run_health_checks

    results = {}
    records = cleaning.record_level
    s = cleaning.summary

    # DATA: cleaning ran, nothing dropped, every issue has an action
    all_kept = sorted(records["customer_id"]) == sorted(cleaning.original["customer_id"])
    has_actions = cleaning.exceptions["proposed_action"].astype(bool).all()
    results["DATA"] = (all_kept and has_actions,
                       f"{s['records_received']} records checked, {len(cleaning.exceptions)} issues logged, "
                       f"{s['unique_usable_mobiles']} usable customers; no record dropped: {all_kept}")

    # RC1: same customer found whatever format the number is typed in
    formats = ["9876543210", "+91 98765 43210", "919876543210", "09876543210"]
    found = [lookup_customer(f, records, transactions, reference_date)["points"] for f in formats]
    ok = len(set(found)) == 1 and found[0] is not None
    results["RC1"] = (ok, f"Looked up Ananya in {len(formats)} formats; balances returned: {found}")

    # RC2 / RC3: every store and the website have bills that reach a real profile, none failing
    findings = run_health_checks(records, transactions, reference_date)
    broken = findings[findings["check"].str.contains("invalid mobile|no customer profile", regex=True)]
    tx = transactions.copy()
    tx["norm"] = tx["mobile"].apply(lambda m: normalize_mobile(m)[0])
    ready = set(records.loc[records["status"] == "Ready", "mobile"].dropna())
    matched = tx[(tx["type"] == "Purchase") & tx["norm"].isin(ready)]
    store_tx = tx[tx["channel"] == "Store"]
    stores = sorted(store_tx["store"].unique())
    stores_ok = sorted(matched.loc[matched["channel"] == "Store", "store"].unique())
    missing = [st for st in stores if st not in stores_ok]
    rc2_ok = not missing and broken.empty
    detail = f"Stores with a credited test bill: {', '.join(stores_ok) or 'none'}."
    if missing:
        detail += f" No credited bill yet: {', '.join(missing)}."
    if not broken.empty:
        detail += " Open problems: " + "; ".join(f"{r.check} ({r.affected})" for r in broken.itertuples())
    results["RC2"] = (rc2_ok, detail)
    web = matched[matched["channel"] == "Website"]
    results["RC3"] = (not web.empty, f"{len(web)} website bill(s) matched to a profile: "
                                     f"{', '.join(web['bill_id']) or 'none'}")

    # RC4-RC7: fixed UAT test case from Appendix B
    ledger, final, tier = _golden_ledger()
    by_bill = ledger.set_index("bill_id")
    balances = list(ledger["points_balance"])
    results["RC4"] = (balances == EXPECTED_BALANCES and tier == "Gold",
                      f"Ananya test case: balances {balances}, expected {EXPECTED_BALANCES}; tier {tier}")
    results["RC5"] = (by_bill.loc["B6", "points_change"] == -144,
                      f"Return B6 changed points by {by_bill.loc['B6', 'points_change']} (expected -144)")
    results["RC6"] = (int(ledger["birthday_bonus"].sum()) == 100 and by_bill.loc["B3", "birthday_bonus"] == 100,
                      f"Birthday bonus total {int(ledger['birthday_bonus'].sum())}, on B3 (first March bill)")
    results["RC7"] = (by_bill.loc["B3", "multiplier"] == "1x" and by_bill.loc["B4", "points_change"] == 144,
                      f"Threshold bill B3 at {by_bill.loc['B3', 'multiplier']}; B4 earned "
                      f"{by_bill.loc['B4', 'points_change']} (1.5x of 96)")
    # Plain True/False (pandas can return numpy booleans)
    return {k: (bool(ok), text) for k, (ok, text) in results.items()}


def apply_verification(conn, results, run_on):
    """
    Save automatic results: readiness checks get done/evidence, and each
    AUTO task becomes Completed (all its checks passed) or In Progress.
    Manual checks and manual tasks are never touched.
    """
    stamp = f"Auto-verified {run_on}"
    for check_id, (passed, evidence) in results.items():
        if check_id == "DATA" or check_id in MANUAL_CHECKS:
            continue
        set_check(conn, check_id, passed, f"{'PASS' if passed else 'FAIL'}: {evidence}")
    for task_id, needed in AUTO_TASKS.items():
        passed = all(results[c][0] for c in needed)
        failed = [c for c in needed if not results[c][0]]
        note = f"{stamp}: all checks passed ({', '.join(needed)})" if passed else \
               f"{stamp}: waiting on {', '.join(failed)}"
        update_task(conn, task_id, "Completed" if passed else "In Progress", note)
