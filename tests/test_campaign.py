"""Tests for the win-back campaign builder (Task 3b)."""
from datetime import date
from pathlib import Path

import pandas as pd
import pytest

from modules.campaign_builder import DEFAULT_TEMPLATE, build_audience, last_purchase_by_mobile, render_message
from modules.data_cleaner import clean_customers, load_customers

ROOT = Path(__file__).resolve().parent.parent
REF = date(2026, 6, 15)


@pytest.fixture(scope="module")
def inputs():
    cleaned = clean_customers(load_customers(ROOT / "data" / "customers.csv"), REF)
    tx = pd.read_csv(ROOT / "data" / "transactions.csv", dtype=str, keep_default_na=False)
    return cleaned.record_level, tx


def reasons_for(excluded, cid):
    return excluded.loc[excluded["customer_id"] == cid, "exclusion_reasons"].iloc[0]


def test_cross_channel_last_purchase(inputs):
    _, tx = inputs
    # Ananya's last purchase is the WEBSITE bill B5, saved as 919876543210
    assert last_purchase_by_mobile(tx)["9876543210"] == date(2026, 4, 2)


def test_eligible_audience(inputs):
    eligible, _, _ = build_audience(*inputs, reference_date=REF)
    assert sorted(eligible["customer_id"]) == ["C001", "C010"]


def test_exclusion_reasons(inputs):
    _, excluded, _ = build_audience(*inputs, reference_date=REF)
    assert "Test account" in reasons_for(excluded, "C008")
    assert "Invalid mobile" in reasons_for(excluded, "C004")
    assert "Identity conflict" in reasons_for(excluded, "C002")
    assert "No WhatsApp opt-in" in reasons_for(excluded, "C009")
    assert "within 60 days" in reasons_for(excluded, "C005")
    assert "No purchase date" in reasons_for(excluded, "C006")


def test_merged_duplicate_not_counted_twice(inputs):
    eligible, excluded, _ = build_audience(*inputs, reference_date=REF)
    assert "C003" not in set(eligible["customer_id"]) | set(excluded["customer_id"])


def test_inactivity_period_is_configurable(inputs):
    eligible, _, _ = build_audience(*inputs, reference_date=REF, inactivity_days=80)
    assert list(eligible["customer_id"]) == ["C010"]  # Ananya: 74 days, Vikram: 82 days


def test_invalid_inactivity_period(inputs):
    with pytest.raises(ValueError):
        build_audience(*inputs, reference_date=REF, inactivity_days=0)


def test_message_under_300_characters():
    msg, length, ok = render_message(DEFAULT_TEMPLATE, "Ananya", "30 Jun", "Rs 50 off on Rs 300+")
    assert ok and length == len(msg) and length < 300
    assert "Ananya" in msg


def test_unknown_placeholder_raises():
    with pytest.raises(ValueError):
        render_message("Hi {nickname}", "A", "B", "C")
