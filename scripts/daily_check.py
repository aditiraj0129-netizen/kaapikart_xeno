"""
Daily loyalty health check (run every morning, by hand or on a schedule).

What it does:
1. Cleans the customer data and runs the points health checks on all bills.
2. Re-runs the automated go-live verification.
3. If anything is Critical or a check fails, writes an email to Suresh
   (cc Neha) explaining the problem, the customer impact and the next step.
4. Exits with code 1 when there are Critical problems, so a scheduler or CI
   job can see that something needs attention.

Examples (run from the project folder):
    python scripts/daily_check.py
    python scripts/daily_check.py --reference-date 2026-06-15 --go-live-date 2026-06-12
    python scripts/daily_check.py --always          # also email when all clear
    python scripts/daily_check.py --send            # really send (needs SMTP settings)
"""

import argparse
import sys
from datetime import date, datetime
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from modules.alerting import (  # noqa: E402
    build_client_alert, build_internal_alert, save_to_outbox, send_via_smtp,
)
from modules.data_cleaner import clean_customers, load_customers  # noqa: E402
from modules.health_monitor import build_ops_alert, run_health_checks  # noqa: E402
from modules.implementation_tracker import verify_all  # noqa: E402


def parse_day(text):
    return datetime.strptime(text, "%Y-%m-%d").date()


def deliver(msg, send):
    path = save_to_outbox(msg)
    shown = path.relative_to(ROOT) if path.is_relative_to(ROOT) else path
    print(f"  Saved: {shown}")
    if send:
        try:
            send_via_smtp(msg)
            print(f"  Sent to {msg['To']}")
        except Exception as err:  # keep the saved copy even if sending fails
            print(f"  Not sent: {err}")


def main(argv=None):
    parser = argparse.ArgumentParser(description="Kaapi Kart daily loyalty health check")
    parser.add_argument("--reference-date", type=parse_day, default=date(2026, 6, 15),
                        help="'Today' for the check, YYYY-MM-DD (default 2026-06-15 for repeatable demos)")
    parser.add_argument("--go-live-date", type=parse_day, default=date(2026, 6, 12))
    parser.add_argument("--always", action="store_true", help="Email Suresh even when all clear")
    parser.add_argument("--send", action="store_true", help="Send by SMTP as well as saving to outbox/")
    args = parser.parse_args(argv)

    print(f"Daily loyalty check for {args.reference_date:%d %b %Y}")
    try:
        cleaning = clean_customers(load_customers(ROOT / "data" / "customers.csv"), args.reference_date)
        bills = pd.read_csv(ROOT / "data" / "transactions.csv", dtype=str, keep_default_na=False)
        findings = run_health_checks(cleaning.record_level, bills, args.reference_date, args.go_live_date)
        results = verify_all(cleaning, bills, args.reference_date)
    except Exception as err:
        # Our own check broke: tell the Xeno team, not the client.
        print(f"  Check crashed: {err}")
        deliver(build_internal_alert("Daily loyalty check crashed", repr(err)), args.send)
        return 2

    counts = findings["severity"].value_counts().to_dict() if not findings.empty else {}
    failed = [(cid, ev) for cid, (ok, ev) in results.items() if not ok]
    print(f"  Findings: {counts or 'none'}")
    print(f"  Automated checks: {len(results) - len(failed)}/{len(results)} passed")
    for cid, ev in failed:
        print(f"    FAIL {cid}: {ev}")

    needs_email = counts.get("Critical", 0) > 0 or counts.get("Warning", 0) > 0 or failed
    if needs_email or args.always:
        body = build_ops_alert(findings, args.reference_date)
        deliver(build_client_alert(findings, failed, args.reference_date, body), args.send)
    else:
        print("  All clear, no email needed.")

    return 1 if counts.get("Critical", 0) else 0


if __name__ == "__main__":
    sys.exit(main())
