"""
Loyalty points engine for Kaapi Kart (Task 3a).

Rules from Appendix B of the assignment:
1. 1 point for every Rs 10 of bill amount, rounded down (Rs 735 -> 73).
2. A customer becomes Gold once calendar-year spend reaches Rs 5,000.
   The bill that crosses Rs 5,000 earns NORMAL points.
   Every bill after that earns 1.5x points, rounded down.
3. 100-point birthday bonus on the first bill in the birthday month,
   once a year.
4. A returned bill takes back the points earned on it.
   Gold status, once reached, stays until 31 December.

Points the assignment does NOT answer are settings with a default,
so they are visible and easy to change (see ASSUMPTIONS below).
"""

from dataclasses import dataclass
from datetime import date, datetime

import pandas as pd

POINTS_PER_RUPEES = 10
GOLD_THRESHOLD = 5000
GOLD_MULTIPLIER = 1.5
BIRTHDAY_BONUS = 100

ASSUMPTIONS = [
    "Gold 1.5x is applied to the normal (already rounded-down) points, then "
    "rounded down again: Rs 735 -> 73 -> 109. The other reading (110) is a "
    "question for the client.",
    "A return reduces annual spend by the returned amount. Gold is NOT removed, "
    "because Rule 4 keeps Gold until 31 December.",
    "A return takes back the points actually earned on the original bill "
    "(including the 1.5x if it was a Gold bill).",
    "The birthday bonus is NOT taken back if its bill is returned, because Rule 4 "
    "only mentions points earned on the bill. This needs client confirmation.",
    "Only bills in the selected calendar year count; spend restarts on 1 January.",
]


@dataclass
class Bill:
    bill_id: str
    bill_date: date
    amount: float
    bill_type: str = "Purchase"          # "Purchase" or "Return"
    original_bill_id: str = ""           # filled only for returns
    store: str = ""


def base_points(amount):
    """Rule 1: 1 point per Rs 10, rounded down."""
    if amount < 0:
        raise ValueError("Bill amount cannot be negative")
    return int(amount // POINTS_PER_RUPEES)


def gold_points(normal_points):
    """Rule 2: 1.5x of normal points, rounded down (73 -> 109)."""
    return int(normal_points * GOLD_MULTIPLIER)


def calculate_points(bills, birth_month=None, year=None, reverse_birthday_bonus_on_return=False):
    """
    Work through a customer's bills in date order and return
    (ledger_dataframe, final_points, final_tier).

    birth_month: 1-12, or None if the date of birth is unknown (no bonus).
    year: calendar year to calculate; defaults to the year of the first bill.
    """
    if not bills:
        return pd.DataFrame(), 0, "Regular"

    bills = sorted(bills, key=lambda b: (b.bill_date, b.bill_id))
    if year is None:
        year = bills[0].bill_date.year
    bills = [b for b in bills if b.bill_date.year == year]

    points = 0
    spend = 0.0
    is_gold = False
    bonus_given = False
    earned_on = {}        # bill_id -> points earned on that bill (for returns)
    bonus_on = None       # bill_id that received the birthday bonus
    rows = []

    for bill in bills:
        row = {
            "bill_id": bill.bill_id,
            "date": bill.bill_date.strftime("%d %b %Y"),
            "store": bill.store,
            "type": bill.bill_type,
            "amount": bill.amount,
            "base_points": 0,
            "multiplier": "",
            "birthday_bonus": 0,
            "points_change": 0,
            "note": "",
        }

        if bill.bill_type == "Return":
            original = bill.original_bill_id
            if original not in earned_on:
                raise ValueError(
                    f"Return {bill.bill_id} refers to {original!r}, "
                    "which is not an earlier purchase in this year"
                )
            taken_back = earned_on.pop(original)
            if reverse_birthday_bonus_on_return and bonus_on == original:
                taken_back += BIRTHDAY_BONUS
            points -= taken_back
            spend -= bill.amount
            row["points_change"] = -taken_back
            row["note"] = f"Return of {original}: points earned on it taken back"

        else:
            normal = base_points(bill.amount)
            row["base_points"] = normal
            if is_gold:
                earned = gold_points(normal)
                row["multiplier"] = "1.5x"
            else:
                earned = normal
                row["multiplier"] = "1x"

            bonus = 0
            if birth_month and bill.bill_date.month == birth_month and not bonus_given:
                bonus = BIRTHDAY_BONUS
                bonus_given = True
                bonus_on = bill.bill_id

            spend += bill.amount
            crossed = (not is_gold) and spend >= GOLD_THRESHOLD
            if crossed:
                is_gold = True
                row["note"] = "Crossed Rs 5,000: normal points on this bill, Gold from next bill"

            points += earned + bonus
            earned_on[bill.bill_id] = earned
            row["birthday_bonus"] = bonus
            row["points_change"] = earned + bonus

        row["annual_spend"] = spend
        row["points_balance"] = points
        row["tier"] = "Gold" if is_gold else "Regular"
        rows.append(row)

    return pd.DataFrame(rows), points, ("Gold" if is_gold else "Regular")


def bills_from_dataframe(df):
    """Turn rows of transactions.csv into Bill objects."""
    bills = []
    for _, r in df.iterrows():
        bills.append(Bill(
            bill_id=str(r["bill_id"]),
            bill_date=datetime.strptime(str(r["bill_date"]), "%Y-%m-%d").date(),
            amount=float(r["amount"]),
            bill_type=str(r["type"]),
            original_bill_id=str(r.get("original_bill_id", "") or ""),
            store=str(r.get("store", "")),
        ))
    return bills
