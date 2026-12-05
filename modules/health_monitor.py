"""
Points health monitor (prevention for Task 4-type complaints).

Goal: find problems that would make a customer hear "you have zero points"
BEFORE they reach the counter, and tell Store Operations (Suresh) first.

Three tools:
1. run_health_checks()  - daily hypercare checks over customers and bills
2. lookup_customer()    - counter lookup: what a customer's balance is and WHY
3. build_ops_alert()    - draft heads-up message for the Store Operations Head
                          (a preview only; nothing is sent)
"""

from datetime import datetime

import pandas as pd

from modules.data_cleaner import STATUS_EXCLUDED, STATUS_MERGED, STATUS_READY, STATUS_REVIEW, normalize_mobile
from modules.loyalty_engine import bills_from_dataframe, calculate_points

CRITICAL = "Critical"
WARNING = "Warning"
INFO = "Info"
SEVERITY_ORDER = {CRITICAL: 0, WARNING: 1, INFO: 2}


def _prepare_bills(transactions):
    """Add normalised mobile and real dates to the bills table."""
    tx = transactions.copy()
    tx["norm_mobile"] = tx["mobile"].apply(lambda m: normalize_mobile(m)[0])
    tx["day"] = pd.to_datetime(tx["bill_date"], format="%Y-%m-%d", errors="coerce").dt.date
    tx["amount_num"] = pd.to_numeric(tx["amount"], errors="coerce")
    return tx


def _mobiles_by_status(record_level):
    result = {}
    for _, r in record_level.iterrows():
        if isinstance(r["mobile"], str) and r["mobile"]:
            result.setdefault(r["mobile"], set()).add(r["status"])
    return result


def run_health_checks(record_level, transactions, reference_date, go_live_date=None,
                      silent_store_days=7):
    """
    Return a DataFrame of findings, most serious first. Columns:
    check, severity, affected, customer_impact, action, notify
    """
    tx = _prepare_bills(transactions)
    statuses = _mobiles_by_status(record_level)
    known = {m for m, s in statuses.items() if s & {STATUS_READY, STATUS_REVIEW, STATUS_MERGED}}
    review = {m for m, s in statuses.items() if STATUS_REVIEW in s}
    test_numbers = set(record_level.loc[record_level["notes"].str.contains("Test record", na=False), "mobile"])
    findings = []

    def add(check, severity, affected, impact, action, notify):
        findings.append({"check": check, "severity": severity, "affected": affected,
                         "customer_impact": impact, "action": action, "notify": notify})

    purchases = tx[tx["type"] == "Purchase"]

    # 1. Bills with an unusable mobile number: points can never be credited
    bad = purchases[purchases["norm_mobile"].isna()]
    if not bad.empty:
        add("Bill has invalid mobile number", CRITICAL,
            ", ".join(f"{r.bill_id} ({r.store}: '{r.mobile}')" for r in bad.itertuples()),
            "Customer gets no points for this purchase",
            "Store to re-capture the correct mobile; Xeno to link the bill once corrected",
            "Suresh (store staff entry issue)")

    # 2. Bills on a valid number that is not in the customer base
    unknown = purchases[purchases["norm_mobile"].notna() & ~purchases["norm_mobile"].isin(known)
                        & ~purchases["norm_mobile"].isin(test_numbers)]
    if not unknown.empty:
        add("Bill on a number with no customer profile", CRITICAL,
            ", ".join(f"{r.bill_id} ({r.store}, {r.norm_mobile})" for r in unknown.itertuples()),
            "Customer may be told she has zero points at the counter",
            "Xeno to check why no profile exists (new customer, typo, or sync gap) and link the bill",
            "Suresh + Xeno implementation team")

    # 3. Bills on numbers held for identity confirmation
    held = purchases[purchases["norm_mobile"].isin(review)]
    if not held.empty:
        add("Bill on a number waiting for identity confirmation", WARNING,
            ", ".join(f"{r.bill_id} ({r.norm_mobile})" for r in held.itertuples()),
            "Points are held; staff may see no balance",
            "Neha to confirm who owns the number; tell staff points are on hold, not lost",
            "Neha (decision), Suresh (staff script)")

    # 4. Returns that point to a bill we do not have
    returns = tx[tx["type"] == "Return"]
    purchase_ids = set(purchases["bill_id"])
    orphan = returns[~returns["original_bill_id"].isin(purchase_ids)]
    if not orphan.empty:
        add("Return without a matching original bill", CRITICAL,
            ", ".join(orphan["bill_id"]),
            "Points cannot be reversed correctly; balance may be wrong",
            "Find the original bill; hold the reversal until it is linked",
            "Xeno")
    repeated = returns[returns.duplicated("original_bill_id", keep=False)]
    if not repeated.empty:
        add("Same bill returned more than once", CRITICAL,
            ", ".join(repeated["bill_id"]),
            "Points taken back twice; balance too low",
            "Check with store; reverse only once", "Suresh + Xeno")

    # 5. Bad amounts or dates
    weird = tx[(tx["amount_num"].isna()) | (tx["amount_num"] <= 0) | tx["day"].isna()
               | (tx["day"] > reference_date)]
    if not weird.empty:
        add("Bill with invalid amount or date", CRITICAL, ", ".join(weird["bill_id"]),
            "Points will be wrong or missing", "Correct the bill data at source", "Suresh + Xeno")

    # 6. Stores that have gone quiet: possible broken bill feed
    real = tx[~tx["norm_mobile"].isin(test_numbers) & tx["day"].notna()]
    last_by_store = real.groupby("store")["day"].max()
    silent = [(s, (reference_date - d).days) for s, d in last_by_store.items()
              if (reference_date - d).days > silent_store_days]
    if silent:
        add(f"No bills received for more than {silent_store_days} days", WARNING,
            ", ".join(f"{s} ({d} days)" for s, d in sorted(silent, key=lambda x: -x[1])),
            "If the store is trading, its customers are not earning points",
            "Confirm with the store manager whether billing is normal; if yes, check the feed",
            "Suresh")

    # 7. Bills from before go-live
    if go_live_date is not None:
        early = purchases[purchases["day"].notna() & (purchases["day"] < go_live_date)
                          & purchases["norm_mobile"].isin(known)]
        if not early.empty:
            add("Bills dated before go-live", INFO, f"{len(early)} bills",
                "Points for these depend on the agreed migration rule",
                "Confirm with Neha whether pre-go-live bills earn points; brief store staff",
                "Neha, Suresh")

    # 8. Bills on test numbers
    test_bills = tx[tx["norm_mobile"].isin(test_numbers)]
    if not test_bills.empty:
        add("Bills on test accounts", INFO, ", ".join(test_bills["bill_id"]),
            "None, but they would distort reports", "Exclude from reporting", "Xeno")

    # 9. Ready customers with no usable DOB: no birthday bonus
    no_dob = record_level[(record_level["status"] == STATUS_READY) & (record_level["date_of_birth"] == "")]
    if not no_dob.empty:
        add("Customer has no valid date of birth", INFO, ", ".join(no_dob["customer_id"]),
            "No birthday bonus; customer may ask why",
            "Collect DOB at next visit", "Suresh (store staff)")

    columns = ["check", "severity", "affected", "customer_impact", "action", "notify"]
    df = pd.DataFrame(findings, columns=columns)
    if not df.empty:
        df = df.sort_values("severity", key=lambda s: s.map(SEVERITY_ORDER)).reset_index(drop=True)
    return df


def lookup_customer(mobile_input, record_level, transactions, reference_date, go_live_date=None):
    """
    Counter lookup. Returns a dict with the customer's status, balance
    and a plain-English explanation that staff can read out.
    """
    mobile, problem = normalize_mobile(mobile_input)
    if problem:
        return {"found": False, "mobile": None, "headline": "Invalid mobile number",
                "explanation": [problem, "Ask the customer to repeat the number."],
                "points": None, "tier": None, "ledger": pd.DataFrame()}

    tx = _prepare_bills(transactions)
    bills = tx[tx["norm_mobile"] == mobile]
    matches = record_level[record_level["mobile"] == mobile]
    explanation = []
    if mobile != str(mobile_input).strip():
        explanation.append(f"Number entered as '{mobile_input}' was read as {mobile}.")

    statuses = set(matches["status"])
    result = {"found": not matches.empty, "mobile": mobile, "points": None, "tier": None,
              "ledger": pd.DataFrame(), "explanation": explanation}

    if matches.empty:
        result["headline"] = "No customer profile for this number"
        if not bills.empty:
            explanation.append(f"{len(bills)} bill(s) were received on this number "
                               f"(latest {bills['bill_date'].max()}), but there is no profile to attach them to.")
            explanation.append("Do NOT tell the customer she has zero points. Raise a support case; "
                               "the implementation team will link the bills.")
        else:
            explanation.append("No bills received on this number either. Check whether she gave a "
                               "different number at billing, or whether the bill was made before go-live.")
        return result

    if STATUS_REVIEW in statuses:
        result["headline"] = "Points on hold: identity being confirmed"
        explanation.append("Two different customers are recorded on this number. Points are held, not lost, "
                           "until Kaapi Kart confirms the owner.")
        return result

    if statuses <= {STATUS_EXCLUDED}:
        result["headline"] = "Number is not active in the loyalty programme"
        explanation.append("This record is excluded (test or invalid record).")
        return result

    if bills.empty:
        result["headline"] = "Customer found, no bills received yet"
        explanation.append("If she bought recently, check the bill reached Xeno (store feed) "
                           "and that the same number was used at billing.")
        result["points"], result["tier"] = 0, "Regular"
        return result

    master = matches[matches["status"] == STATUS_READY].iloc[0]
    dob = master["date_of_birth"]
    birth_month = int(dob[3:5]) if dob else None
    year = reference_date.year
    ledger, points, tier = calculate_points(bills_from_dataframe(bills), birth_month, year)
    result.update({"headline": f"{master['name']}: {points} points, {tier}",
                   "points": points, "tier": tier, "ledger": ledger})
    explanation.append(f"{len(bills)} bill(s) found across store and website; latest {bills['bill_date'].max()}.")
    if go_live_date is not None:
        early = bills[bills["day"] < go_live_date]
        if not early.empty:
            explanation.append(f"{len(early)} bill(s) are from before go-live; "
                               "they count only if the migration rule says so.")
    if not dob:
        explanation.append("No valid date of birth on file, so no birthday bonus yet.")
    return result


def build_ops_alert(findings, reference_date, recipient="Suresh"):
    """
    Draft a short heads-up for the Store Operations Head, sent BEFORE
    customers complain. Includes only Critical and Warning items.
    """
    serious = findings[findings["severity"].isin([CRITICAL, WARNING])] if not findings.empty else findings
    day = reference_date.strftime("%d %b %Y")
    if serious.empty:
        return (f"Hi {recipient},\n\nDaily loyalty check for {day}: no issues found. "
                "Bills are reaching Xeno and points are being credited normally.\n\nRegards,\n"
                "Aditi Raj, Implementation Intern, Xeno")

    lines = [f"Hi {recipient},", "",
             f"Our daily loyalty check for {day} found {len(serious)} item(s) your store teams should "
             "know about before customers ask:", ""]
    for i, row in enumerate(serious.itertuples(), start=1):
        lines.append(f"{i}. [{row.severity}] {row.check}: {row.affected}")
        lines.append(f"   Customer impact: {row.customer_impact}")
        lines.append(f"   Next step: {row.action}")
    lines += ["",
              "Suggested line for counter staff: \"We are checking your points for this purchase "
              "and will confirm your balance shortly.\" (Please avoid saying 'zero points'.)",
              "",
              "We are working on these items and will update you by end of day.",
              "", "Regards,", "Aditi Raj, Implementation Intern, Xeno"]
    return "\n".join(lines)
