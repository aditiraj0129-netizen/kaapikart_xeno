"""Tests for the loyalty engine (Task 3a)."""
from datetime import date
from pathlib import Path

import pandas as pd
import pytest

from modules.loyalty_engine import (
    Bill, base_points, bills_from_dataframe, calculate_points, gold_points,
)

DATA = Path(__file__).resolve().parent.parent / "data" / "transactions.csv"


def ananya_bills():
    df = pd.read_csv(DATA, dtype=str, keep_default_na=False)
    return bills_from_dataframe(df[df["bill_id"].str.startswith("B")])


def test_normal_points():
    assert base_points(1200) == 120


def test_rounding_down():
    assert base_points(735) == 73
    assert base_points(9) == 0


def test_gold_multiplier_rounds_down():
    assert gold_points(96) == 144
    assert gold_points(73) == 109


def test_threshold_crossing_bill_earns_normal_points():
    ledger, _, _ = calculate_points(ananya_bills(), birth_month=3)
    b3 = ledger[ledger["bill_id"] == "B3"].iloc[0]
    assert b3["annual_spend"] == 5450
    assert b3["multiplier"] == "1x"
    assert b3["tier"] == "Gold"


def test_bills_after_threshold_get_multiplier():
    ledger, _, _ = calculate_points(ananya_bills(), birth_month=3)
    b4 = ledger[ledger["bill_id"] == "B4"].iloc[0]
    assert b4["multiplier"] == "1.5x" and b4["points_change"] == 144


def test_birthday_bonus_once_on_first_bill_in_month():
    ledger, _, _ = calculate_points(ananya_bills(), birth_month=3)
    bonuses = ledger.set_index("bill_id")["birthday_bonus"]
    assert bonuses["B3"] == 100 and bonuses["B4"] == 0
    assert bonuses.sum() == 100


def test_return_reverses_points_earned_on_original():
    ledger, _, tier = calculate_points(ananya_bills(), birth_month=3)
    b6 = ledger[ledger["bill_id"] == "B6"].iloc[0]
    assert b6["points_change"] == -144
    assert b6["annual_spend"] == 6185
    assert tier == "Gold"  # Gold stays until 31 December


def test_running_balance_and_final_balance():
    ledger, final, tier = calculate_points(ananya_bills(), birth_month=3)
    assert list(ledger["points_balance"]) == [120, 365, 645, 789, 898, 754]
    assert final == 754 and tier == "Gold"


def test_no_dob_means_no_bonus():
    _, final, _ = calculate_points(ananya_bills(), birth_month=None)
    assert final == 654


def test_optional_birthday_reversal_setting():
    bills = [Bill("X1", date(2026, 3, 1), 500), Bill("X2", date(2026, 3, 9), 500, "Return", "X1")]
    _, kept, _ = calculate_points(bills, birth_month=3)
    _, reversed_, _ = calculate_points(bills, birth_month=3, reverse_birthday_bonus_on_return=True)
    assert kept == 100 and reversed_ == 0


def test_return_of_unknown_bill_raises():
    with pytest.raises(ValueError):
        calculate_points([Bill("R1", date(2026, 1, 5), 100, "Return", "NOPE")])


def test_empty_bill_list():
    ledger, final, tier = calculate_points([])
    assert ledger.empty and final == 0 and tier == "Regular"
