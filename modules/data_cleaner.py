"""
Customer data cleaning engine for Kaapi Kart (Task 2).

What this module does, in simple words:
1. Reads the raw customer records.
2. Checks each field (mobile, email, date of birth, city, test account).
3. Makes only SAFE automatic fixes (format changes that do not change meaning).
4. Groups records by normalised mobile number, because Xeno identifies a
   customer by mobile number.
5. Sorts every problem into one of four categories:
     AUTO_FIX             - safe format change, Xeno can do it alone
     DUPLICATE_CANDIDATE  - same person appears more than once
     CLIENT_CONFIRMATION  - needs Kaapi Kart to decide (we must not guess)
     EXCLUDED             - kept out of the live customer base
6. Returns a cleaned table, an exception report and a summary.

Nothing is ever deleted. Every change and every exclusion is written to the
exception report so it can be reviewed.
"""

import re
from dataclasses import dataclass, field
from datetime import date, datetime

import pandas as pd

# ---------------------------------------------------------------------------
# Issue categories
# ---------------------------------------------------------------------------
AUTO_FIX = "AUTO_FIX"
DUPLICATE_CANDIDATE = "DUPLICATE_CANDIDATE"
CLIENT_CONFIRMATION = "CLIENT_CONFIRMATION"
EXCLUDED = "EXCLUDED"

# Record statuses used in the cleaned output
STATUS_READY = "Ready"
STATUS_REVIEW = "Needs client confirmation"
STATUS_EXCLUDED = "Excluded"
STATUS_MERGED = "Merged into another record"

# Known spellings of the same city. Only cities we are sure about are listed.
# Anything not listed is kept as it is (just trimmed), never guessed.
CITY_ALIASES = {
    "bangalore": "Bangalore",
    "bengaluru": "Bangalore",
    "chennai": "Chennai",
    "madras": "Chennai",
    "hyderabad": "Hyderabad",
}

# The cities where Kaapi Kart has stores (from the assignment scenario).
STORE_CITIES = {"Bangalore", "Chennai"}

# Date formats we accept. Order matters: the first format that works wins.
DATE_FORMATS = ["%d-%m-%Y", "%d/%m/%Y", "%Y-%m-%d"]

# A simple, readable email check: something@something.something
EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[A-Za-z]{2,}$")

REQUIRED_COLUMNS = [
    "customer_id", "name", "mobile", "email",
    "date_of_birth", "city", "source", "whatsapp_opt_in",
]


# ---------------------------------------------------------------------------
# Field-level helpers (each one is small and easy to test)
# ---------------------------------------------------------------------------
def normalize_mobile(raw):
    """
    Turn a raw mobile value into a 10-digit Indian mobile number.

    Returns (normalized_number, problem).
    - normalized_number is None when the number is not usable.
    - problem is None when the number is fine.

    Rules (assumptions, stated in the README):
    - Remove spaces, dashes, brackets and a leading '+'.
    - 12 digits starting with 91  -> drop the 91 (country code).
    - 11 digits starting with 0   -> drop the 0 (trunk prefix).
    - The final number must be 10 digits and start with 6, 7, 8 or 9.
    """
    if raw is None or str(raw).strip() == "":
        return None, "Mobile number is missing"

    digits = re.sub(r"\D", "", str(raw))  # keep digits only

    if len(digits) == 12 and digits.startswith("91"):
        digits = digits[2:]
    elif len(digits) == 11 and digits.startswith("0"):
        digits = digits[1:]

    if len(digits) != 10:
        return None, f"Mobile has {len(digits)} digits after cleaning (needs 10)"
    if digits[0] not in "6789":
        return None, "Indian mobile numbers must start with 6, 7, 8 or 9"
    return digits, None


def parse_dob(raw, reference_date):
    """
    Read a date of birth written in any of the accepted formats.

    Returns (date_or_None, problem).
    - Blank DOB  -> (None, "missing")         : allowed, not invented.
    - Impossible date like 31-02-1999 -> (None, problem).
    - Date after reference_date (future) -> (None, problem).
    """
    if raw is None or str(raw).strip() == "":
        return None, "missing"

    text = str(raw).strip()
    looks_like_date = re.fullmatch(r"\d{1,4}[-/]\d{1,2}[-/]\d{1,4}", text)
    if not looks_like_date:
        return None, f"'{text}' is not in a recognised date format"

    for fmt in DATE_FORMATS:
        try:
            parsed = datetime.strptime(text, fmt).date()
        except ValueError:
            continue
        if parsed > reference_date:
            return None, f"Date of birth {text} is in the future"
        return parsed, None

    # The text looks like a date but no format accepted it,
    # e.g. 31-02-1999 (February has no 31st day).
    return None, f"'{text}' is not a real calendar date"


def is_valid_email(raw):
    """True if the email looks like name@domain.tld."""
    if raw is None or str(raw).strip() == "":
        return False
    return bool(EMAIL_PATTERN.match(str(raw).strip()))


def normalize_city(raw):
    """
    Return (clean_city, changed).
    Known spellings are mapped to one standard name.
    Unknown cities are only trimmed, never replaced.
    """
    text = "" if raw is None else str(raw).strip()
    if text == "":
        return "", False
    standard = CITY_ALIASES.get(text.lower(), text)
    return standard, standard != text


def detect_test_account(name, mobile_digits, email):
    """
    Return a list of reasons why this looks like a test record.
    An empty list means it does not look like a test record.
    """
    reasons = []
    if re.search(r"\btest\b", str(name or ""), flags=re.IGNORECASE):
        reasons.append("Name contains 'Test'")
    if mobile_digits and len(set(mobile_digits)) == 1:
        reasons.append(f"Mobile {mobile_digits} is one repeated digit")
    local_part = str(email or "").split("@")[0].lower()
    if local_part in {"test", "testing", "dummy", "demo"}:
        reasons.append(f"Email '{email}' is a test address")
    return reasons


def normalize_opt_in(raw):
    """Keep consent exactly as given. Only 'Yes' counts as opted in."""
    return "Yes" if str(raw).strip().lower() == "yes" else "No"


def _same_text(a, b):
    return str(a or "").strip().lower() == str(b or "").strip().lower()


# ---------------------------------------------------------------------------
# Main cleaning result
# ---------------------------------------------------------------------------
@dataclass
class CleaningResult:
    original: pd.DataFrame          # records exactly as received
    record_level: pd.DataFrame      # every record, with fixes and a status
    cleaned: pd.DataFrame           # one row per Ready customer (by mobile)
    exceptions: pd.DataFrame        # every issue found, one row per issue
    summary: dict = field(default_factory=dict)


def load_customers(path):
    """
    Read the CSV with every column as text.
    This matters: reading mobiles as numbers would drop the leading 0
    in 09845011223 and could change other values.
    """
    df = pd.read_csv(path, dtype=str, keep_default_na=False)
    missing = [c for c in REQUIRED_COLUMNS if c not in df.columns]
    if missing:
        raise ValueError(f"Customer file is missing columns: {missing}")
    return df


def clean_customers(raw_df, reference_date=None):
    """
    Run all checks and return a CleaningResult.

    reference_date is "today" for the future-DOB check. It is a parameter
    so tests and demos give the same answer on any day.
    """
    if reference_date is None:
        reference_date = date.today()

    missing = [c for c in REQUIRED_COLUMNS if c not in raw_df.columns]
    if missing:
        raise ValueError(f"Customer data is missing columns: {missing}")

    original = raw_df.copy()
    issues = []      # list of dicts -> becomes the exception report
    records = []     # one dict per record with cleaned values

    def add_issue(cid, fld, original_value, problem, category, action, blocking):
        issues.append({
            "customer_id": cid,
            "field": fld,
            "original_value": original_value,
            "issue": problem,
            "category": category,
            "proposed_action": action,
            "blocks_go_live": "Yes" if blocking else "No",
        })

    # ---- Step 1: check each record on its own ---------------------------
    for _, row in raw_df.iterrows():
        cid = str(row["customer_id"]).strip()
        rec = {
            "customer_id": cid,
            "name": str(row["name"]).strip(),
            "mobile_original": row["mobile"],
            "mobile": None,
            "email": str(row["email"]).strip(),
            "date_of_birth": "",
            "city": "",
            "source": str(row["source"]).strip(),
            "whatsapp_opt_in": normalize_opt_in(row["whatsapp_opt_in"]),
            "status": STATUS_READY,
            "notes": [],
        }

        # Mobile
        mobile, mobile_problem = normalize_mobile(row["mobile"])
        rec["mobile"] = mobile
        if mobile_problem:
            rec["status"] = STATUS_EXCLUDED
            rec["notes"].append("Invalid mobile")
            add_issue(cid, "mobile", row["mobile"], mobile_problem, EXCLUDED,
                      "Exclude until client provides a valid 10-digit number", True)
        elif mobile != str(row["mobile"]).strip():
            add_issue(cid, "mobile", row["mobile"],
                      f"Format differs; normalised to {mobile}", AUTO_FIX,
                      "Store as 10 digits", False)

        # Test account
        test_reasons = detect_test_account(row["name"], mobile, row["email"])
        if test_reasons:
            rec["status"] = STATUS_EXCLUDED
            rec["notes"].append("Test record")
            add_issue(cid, "record", f"{row['name']} / {row['mobile']}",
                      "; ".join(test_reasons), EXCLUDED,
                      "Exclude from live customers; client to confirm", False)

        # Date of birth
        dob, dob_problem = parse_dob(row["date_of_birth"], reference_date)
        if dob is not None:
            rec["date_of_birth"] = dob.strftime("%d-%m-%Y")
            if rec["date_of_birth"] != str(row["date_of_birth"]).strip():
                add_issue(cid, "date_of_birth", row["date_of_birth"],
                          f"Format differs; standardised to {rec['date_of_birth']}",
                          AUTO_FIX, "Store as DD-MM-YYYY", False)
        elif dob_problem == "missing":
            add_issue(cid, "date_of_birth", "", "Date of birth is missing",
                      CLIENT_CONFIRMATION,
                      "Leave blank; collect at next visit (no birthday bonus until then)",
                      False)
        else:
            add_issue(cid, "date_of_birth", row["date_of_birth"], dob_problem,
                      CLIENT_CONFIRMATION, "Leave blank; ask client for the correct date",
                      False)

        # Email
        email_raw = str(row["email"]).strip()
        if email_raw == "":
            add_issue(cid, "email", "", "Email is missing", CLIENT_CONFIRMATION,
                      "Leave blank; do not invent", False)
        elif not is_valid_email(email_raw):
            rec["email"] = ""
            add_issue(cid, "email", email_raw, "Email has no valid domain ending",
                      CLIENT_CONFIRMATION, "Blank the field; ask client for the full email",
                      False)

        # City
        city, changed = normalize_city(row["city"])
        rec["city"] = city
        if changed:
            add_issue(cid, "city", row["city"], f"Spelling standardised to {city}",
                      AUTO_FIX, "Use one spelling per city", False)
        if city and city not in STORE_CITIES:
            add_issue(cid, "city", row["city"],
                      f"{city} has no Kaapi Kart store (source: {rec['source']})",
                      CLIENT_CONFIRMATION,
                      "No change. Keep the customer; flag for awareness only", False)

        records.append(rec)

    # ---- Step 2: compare records that share a mobile number -------------
    by_mobile = {}
    for rec in records:
        if rec["status"] != STATUS_EXCLUDED and rec["mobile"]:
            by_mobile.setdefault(rec["mobile"], []).append(rec)

    for mobile, group in by_mobile.items():
        if len(group) < 2:
            continue
        ids = ", ".join(r["customer_id"] for r in group)
        master = group[0]
        others = group[1:]

        same_person = all(
            _same_text(r["name"], master["name"])
            and _same_text(r["email"], master["email"])
            and r["date_of_birth"] == master["date_of_birth"]
            for r in others
        )

        if same_person:
            # Strong match on name, email and DOB: merge, but record it.
            for r in others:
                r["status"] = STATUS_MERGED
                r["notes"].append(f"Merged into {master['customer_id']}")
            sources = sorted({r["source"] for r in group})
            master["source"] = "; ".join(sources)
            master["notes"].append(f"Merged from {ids}")
            master["whatsapp_opt_in"] = (
                "Yes" if all(r["whatsapp_opt_in"] == "Yes" for r in group) else "No"
            )
            add_issue(ids, "mobile", mobile,
                      "Same mobile, name, email and date of birth",
                      DUPLICATE_CANDIDATE,
                      f"Merge into {master['customer_id']}, keep all sources; inform client",
                      False)
        else:
            # Same number, different details: never merge automatically.
            for r in group:
                r["status"] = STATUS_REVIEW
                r["notes"].append(f"Shares mobile {mobile} with another customer")
            names = " / ".join(r["name"] for r in group)
            add_issue(ids, "mobile", mobile,
                      f"Same mobile used by different names ({names})",
                      CLIENT_CONFIRMATION,
                      "Do not merge. Ask client who owns this number", True)

    # ---- Step 3: build output tables ------------------------------------
    record_level = pd.DataFrame([
        {**{k: v for k, v in r.items() if k != "notes"}, "notes": "; ".join(r["notes"])}
        for r in records
    ])

    cleaned_cols = ["mobile", "customer_id", "name", "email", "date_of_birth",
                    "city", "source", "whatsapp_opt_in", "notes"]
    cleaned = record_level[record_level["status"] == STATUS_READY][cleaned_cols].reset_index(drop=True)

    exceptions = pd.DataFrame(issues, columns=[
        "customer_id", "field", "original_value", "issue",
        "category", "proposed_action", "blocks_go_live",
    ])

    review_mobiles = record_level.loc[record_level["status"] == STATUS_REVIEW, "mobile"].nunique()
    summary = {
        "records_received": len(records),
        "ready_customers": len(cleaned),
        "pending_mobiles": int(review_mobiles),
        "unique_usable_mobiles": len(cleaned) + int(review_mobiles),
        "excluded_records": int((record_level["status"] == STATUS_EXCLUDED).sum()),
        "merged_records": int((record_level["status"] == STATUS_MERGED).sum()),
        "whatsapp_ready": int((cleaned["whatsapp_opt_in"] == "Yes").sum()),
        "issues_by_category": exceptions["category"].value_counts().to_dict(),
    }

    return CleaningResult(original, record_level, cleaned, exceptions, summary)


if __name__ == "__main__":
    # Quick manual check: python -m modules.data_cleaner
    result = clean_customers(load_customers("data/customers.csv"), date(2026, 12, 3))
    pd.set_option("display.width", 200)
    pd.set_option("display.max_columns", 20)
    print("\nRECORD STATUS\n", result.record_level[["customer_id", "name", "mobile", "status", "notes"]])
    print("\nCLEANED\n", result.cleaned[["mobile", "customer_id", "name", "city", "whatsapp_opt_in"]])
    print("\nEXCEPTIONS\n", result.exceptions[["customer_id", "field", "category", "issue"]])
    print("\nSUMMARY\n", result.summary)
