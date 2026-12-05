"""Tests for the points health monitor (prevention of zero-points complaints)."""
from datetime import date
from pathlib import Path

import pandas as pd
import pytest

from modules.data_cleaner import clean_customers, load_customers
from modules.health_monitor import CRITICAL, build_ops_alert, lookup_customer, run_health_checks

ROOT = Path(__file__).resolve().parent.parent
REF = date(2026, 6, 15)
GO_LIVE = date(2026, 6, 12)


@pytest.fixture(scope="module")
def inputs():
    records = clean_customers(load_customers(ROOT / "data" / "customers.csv"), REF).record_level
    tx = pd.read_csv(ROOT / "data" / "transactions.csv", dtype=str, keep_default_na=False)
    return records, tx


@pytest.fixture(scope="module")
def findings(inputs):
    return run_health_checks(*inputs, reference_date=REF, go_live_date=GO_LIVE)


def finding(findings, text):
    rows = findings[findings["check"].str.contains(text)]
    assert not rows.empty, f"no finding containing {text!r}"
    return rows.iloc[0]


def test_unknown_number_bill_is_critical(findings):
    row = finding(findings, "no customer profile")
    assert row["severity"] == CRITICAL and "T109" in row["affected"]


def test_invalid_mobile_bill_is_critical(findings):
    assert "T107" in finding(findings, "invalid mobile")["affected"]


def test_identity_hold_bill_flagged(findings):
    assert "T101" in finding(findings, "identity confirmation")["affected"]


def test_critical_items_sorted_first(findings):
    assert findings.iloc[0]["severity"] == CRITICAL


def test_test_account_bills_not_reported_as_unknown(findings):
    assert "T108" not in finding(findings, "no customer profile")["affected"]


def test_orphan_and_double_returns_detected(inputs):
    records, tx = inputs
    extra = pd.DataFrame([
        {"bill_id": "R1", "mobile": "9876543210", "bill_date": "2026-04-11", "store": "Indiranagar",
         "channel": "Store", "amount": "100", "type": "Return", "original_bill_id": "NOPE"},
        {"bill_id": "R2", "mobile": "9876543210", "bill_date": "2026-04-12", "store": "Indiranagar",
         "channel": "Store", "amount": "960", "type": "Return", "original_bill_id": "B4"},
    ])
    f = run_health_checks(records, pd.concat([tx, extra]), REF)
    assert "R1" in finding(f, "without a matching")["affected"]
    assert "R2" in finding(f, "returned more than once")["affected"]


def test_lookup_ananya_any_format(inputs):
    result = lookup_customer("+91 98765 43210", *inputs, reference_date=REF)
    assert result["points"] == 754 and result["tier"] == "Gold"


def test_lookup_unknown_number_explains_not_zero(inputs):
    result = lookup_customer("9445566778", *inputs, reference_date=REF)
    assert result["found"] is False and result["points"] is None
    assert any("Do NOT tell" in line for line in result["explanation"])


def test_lookup_identity_hold(inputs):
    assert "on hold" in lookup_customer("09845011223", *inputs, reference_date=REF)["headline"]


def test_lookup_invalid_input(inputs):
    assert lookup_customer("98765", *inputs, reference_date=REF)["headline"] == "Invalid mobile number"


def test_ops_alert_lists_critical_items(findings):
    text = build_ops_alert(findings, REF)
    assert text.startswith("Hi Suresh") and "Critical" in text and "T109" in text
    assert "zero points" in text  # tells staff to avoid that phrase


def test_ops_alert_when_all_clear():
    empty = pd.DataFrame(columns=["check", "severity", "affected", "customer_impact", "action", "notify"])
    assert "no issues found" in build_ops_alert(empty, REF)
