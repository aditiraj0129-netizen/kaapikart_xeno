"""Tests for the customer data cleaning engine (Task 2)."""
from datetime import date
from pathlib import Path

import pandas as pd
import pytest

from modules.data_cleaner import (
    AUTO_FIX, CLIENT_CONFIRMATION, DUPLICATE_CANDIDATE, EXCLUDED,
    STATUS_EXCLUDED, STATUS_MERGED, STATUS_READY, STATUS_REVIEW,
    clean_customers, detect_test_account, is_valid_email, load_customers,
    normalize_city, normalize_mobile, parse_dob,
)

DATA_FILE = Path(__file__).resolve().parent.parent / "data" / "customers.csv"
REFERENCE_DATE = date(2026, 12, 3)


@pytest.fixture(scope="module")
def result():
    return clean_customers(load_customers(DATA_FILE), REFERENCE_DATE)


def status_of(result, customer_id):
    rows = result.record_level
    return rows.loc[rows["customer_id"] == customer_id, "status"].iloc[0]


# ---------- field helpers ----------
@pytest.mark.parametrize("raw, expected", [
    ("9876543210", "9876543210"),
    ("+91 98450 11223", "9845011223"),
    ("919876543210", "9876543210"),
    ("09845011223", "9845011223"),
])
def test_normalize_mobile_valid_formats(raw, expected):
    assert normalize_mobile(raw) == (expected, None)


@pytest.mark.parametrize("raw", ["98765", "", "1234567890", "12345678901234"])
def test_normalize_mobile_rejects_invalid(raw):
    number, problem = normalize_mobile(raw)
    assert number is None and problem


def test_parse_dob_accepts_three_formats():
    assert parse_dob("14-03-1998", REFERENCE_DATE)[0] == date(1998, 3, 14)
    assert parse_dob("14/03/1998", REFERENCE_DATE)[0] == date(1998, 3, 14)
    assert parse_dob("1995-07-22", REFERENCE_DATE)[0] == date(1995, 7, 22)


def test_parse_dob_impossible_future_and_missing():
    assert parse_dob("31-02-1999", REFERENCE_DATE)[0] is None
    assert "future" in parse_dob("05-11-2027", REFERENCE_DATE)[1]
    assert parse_dob("", REFERENCE_DATE) == (None, "missing")


def test_email_validation():
    assert is_valid_email("ananya.rao@gmail.com")
    assert not is_valid_email("rahul.m@yahoo")
    assert not is_valid_email("")


def test_city_normalization_is_safe():
    assert normalize_city("Bengaluru") == ("Bangalore", True)
    assert normalize_city("chennai") == ("Chennai", True)
    assert normalize_city("Mysuru") == ("Mysuru", False)  # unknown: not guessed


def test_test_account_detection():
    assert detect_test_account("Test User", "9999999999", "test@kaapikart.in")
    assert detect_test_account("Ananya Rao", "9876543210", "ananya.rao@gmail.com") == []


# ---------- assignment rules on the real 10 records ----------
def test_c001_c003_merged_as_duplicate(result):
    assert status_of(result, "C001") == STATUS_READY
    assert status_of(result, "C003") == STATUS_MERGED
    dup = result.exceptions[result.exceptions["category"] == DUPLICATE_CANDIDATE]
    assert list(dup["customer_id"]) == ["C001, C003"]


def test_c002_c007_flagged_not_merged(result):
    assert status_of(result, "C002") == STATUS_REVIEW
    assert status_of(result, "C007") == STATUS_REVIEW
    assert "C002" not in set(result.cleaned["customer_id"])
    assert "C007" not in set(result.cleaned["customer_id"])


def test_c004_excluded_for_invalid_mobile_and_bad_dob(result):
    assert status_of(result, "C004") == STATUS_EXCLUDED
    c004 = result.exceptions[result.exceptions["customer_id"] == "C004"]
    assert set(c004["field"]) == {"mobile", "date_of_birth"}


def test_c005_missing_values_not_invented(result):
    row = result.cleaned[result.cleaned["customer_id"] == "C005"].iloc[0]
    assert row["email"] == "" and row["date_of_birth"] == ""
    assert row["city"] == "Chennai"


def test_c006_future_dob_blanked_and_flagged(result):
    row = result.cleaned[result.cleaned["customer_id"] == "C006"].iloc[0]
    assert row["date_of_birth"] == ""
    flagged = result.exceptions[(result.exceptions["customer_id"] == "C006")
                                & (result.exceptions["category"] == CLIENT_CONFIRMATION)]
    assert len(flagged) == 1


def test_c008_test_account_excluded(result):
    assert status_of(result, "C008") == STATUS_EXCLUDED


def test_c009_kept_with_consent_preserved(result):
    row = result.cleaned[result.cleaned["customer_id"] == "C009"].iloc[0]
    assert row["city"] == "Hyderabad"
    assert row["whatsapp_opt_in"] == "No"


def test_nothing_silently_dropped(result):
    # Every original record appears in the record-level output.
    assert sorted(result.record_level["customer_id"]) == sorted(result.original["customer_id"])


def test_unique_usable_count(result):
    s = result.summary
    assert s["ready_customers"] == 5
    assert s["pending_mobiles"] == 1
    assert s["unique_usable_mobiles"] == 6
    assert s["whatsapp_ready"] == 4


def test_auto_fixes_are_format_only(result):
    fixes = result.exceptions[result.exceptions["category"] == AUTO_FIX]
    assert set(fixes["field"]) <= {"mobile", "date_of_birth", "city"}


def test_missing_column_raises_clear_error():
    with pytest.raises(ValueError, match="missing columns"):
        clean_customers(pd.DataFrame({"customer_id": ["X1"]}), REFERENCE_DATE)
