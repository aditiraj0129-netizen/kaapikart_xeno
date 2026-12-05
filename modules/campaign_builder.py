"""
Win-back campaign audience builder (Task 3b).

This is a PREVIEW tool only. It never sends a message.

It looks at every customer record from the data cleaner, finds their last
purchase across store AND website bills (matched by normalised mobile),
and decides who is eligible for a win-back WhatsApp message.
"""

from datetime import date, datetime

import pandas as pd

from modules.data_cleaner import (
    STATUS_EXCLUDED, STATUS_MERGED, STATUS_REVIEW, normalize_mobile,
)

DEFAULT_INACTIVITY_DAYS = 60
MAX_MESSAGE_LENGTH = 300

DEFAULT_TEMPLATE = (
    "Hi {first_name}, we miss you at Kaapi Kart! It has been a while since your "
    "last coffee with us. Visit any of our stores or order online by {expiry_date} "
    "and get {offer}. Reply STOP to opt out."
)


def last_purchase_by_mobile(transactions):
    """
    Return {normalised_mobile: last purchase date}.
    Only 'Purchase' bills count as a visit; returns are not visits.
    Bills with an unusable mobile are ignored here.
    """
    result = {}
    for _, row in transactions.iterrows():
        if str(row["type"]) != "Purchase":
            continue
        mobile, problem = normalize_mobile(row["mobile"])
        if problem:
            continue
        try:
            bill_day = datetime.strptime(str(row["bill_date"]), "%Y-%m-%d").date()
        except ValueError:
            continue
        if mobile not in result or bill_day > result[mobile]:
            result[mobile] = bill_day
    return result


def build_audience(record_level, transactions, reference_date=None,
                   inactivity_days=DEFAULT_INACTIVITY_DAYS):
    """
    Return (eligible_df, excluded_df, summary).

    record_level: the per-record table from data_cleaner.clean_customers().
    A customer is eligible only if ALL of these are true:
      - record status is Ready (not test, not invalid, not under review)
      - WhatsApp opt-in is Yes
      - a last purchase date exists
      - last purchase was MORE than `inactivity_days` days before reference_date
    """
    if reference_date is None:
        reference_date = date.today()
    if inactivity_days < 1:
        raise ValueError("Inactivity period must be at least 1 day")

    last_dates = last_purchase_by_mobile(transactions)
    rows = []

    for _, rec in record_level.iterrows():
        if rec["status"] == STATUS_MERGED:
            continue  # its bills are counted under the master record

        mobile = rec["mobile"] if isinstance(rec["mobile"], str) else ""
        last = last_dates.get(mobile) if mobile else None
        days = (reference_date - last).days if last else None
        is_test = "Test record" in str(rec["notes"])

        reasons = []
        if is_test:
            reasons.append("Test account")
        elif rec["status"] == STATUS_EXCLUDED:
            reasons.append("Invalid mobile")
        if rec["status"] == STATUS_REVIEW:
            reasons.append("Identity conflict - waiting for client")
        if rec["whatsapp_opt_in"] != "Yes":
            reasons.append("No WhatsApp opt-in")
        if last is None:
            reasons.append("No purchase date on record - verify first")
        elif days <= inactivity_days:
            reasons.append(f"Purchased within {inactivity_days} days")

        rows.append({
            "customer_id": rec["customer_id"],
            "name": rec["name"],
            "mobile": mobile,
            "last_purchase": last.strftime("%d-%m-%Y") if last else "",
            "days_since_purchase": days,
            "whatsapp_opt_in": rec["whatsapp_opt_in"],
            "valid_mobile": "Yes" if mobile else "No",
            "record_status": rec["status"],
            "test_account": "Yes" if is_test else "No",
            "eligible": "Yes" if not reasons else "No",
            "exclusion_reasons": "; ".join(reasons),
        })

    audience = pd.DataFrame(rows)
    # Whole numbers, with a proper blank (not "") when there is no purchase
    audience["days_since_purchase"] = audience["days_since_purchase"].astype("Int64")
    eligible = audience[audience["eligible"] == "Yes"].drop(columns=["exclusion_reasons"]).reset_index(drop=True)
    excluded = audience[audience["eligible"] == "No"].reset_index(drop=True)

    summary = {
        "customers_checked": len(audience),
        "eligible": len(eligible),
        "excluded": len(excluded),
        "reference_date": reference_date.strftime("%d-%m-%Y"),
        "inactivity_days": inactivity_days,
    }
    return eligible, excluded, summary


def render_message(template, first_name, expiry_date, offer):
    """
    Fill the template and check its length.
    Returns (message, length, is_within_limit).
    """
    if not first_name:
        first_name = "there"
    try:
        message = template.format(first_name=first_name, expiry_date=expiry_date, offer=offer)
    except KeyError as missing:
        raise ValueError(f"Template uses an unknown placeholder: {missing}") from None
    return message, len(message), len(message) < MAX_MESSAGE_LENGTH
