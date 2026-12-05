"""
Kaapi Kart - Implementation Workbench (Streamlit app).

Run:  streamlit run app.py

This file only handles screens and user input. All business rules live in
modules/ so they can be tested without the UI.
Integrations (store billing, Shopify, WhatsApp) are SIMULATED with CSV files.
"""

from datetime import date, timedelta

import pandas as pd
import streamlit as st

from database.db import get_connection, init_db, read_table
from modules.campaign_builder import DEFAULT_TEMPLATE, MAX_MESSAGE_LENGTH, build_audience, render_message
from modules.data_cleaner import clean_customers, normalize_mobile
from modules.health_monitor import build_ops_alert, lookup_customer, run_health_checks
from modules.implementation_tracker import (
    AUTO_TASKS, PHASES, STATUSES, apply_verification, progress, set_check, update_task, verify_all,
)
from modules.loyalty_engine import ASSUMPTIONS, bills_from_dataframe, calculate_points
from modules.support_manager import (
    CASE_STATUSES, PRIORITIES, create_case, create_scope_request, overdue_cases, update_case,
)

st.set_page_config(page_title="Kaapi Kart | Implementation Workbench", page_icon="☕", layout="wide")

st.markdown(
    """
    <style>
    h1, h2, h3 { color: #4E342E; }
    [data-testid="stSidebar"] { background-color: #F5EFE9; }
    [data-testid="stMetric"] { background: #FFFFFF; border: 1px solid #E3D5CA;
                               border-radius: 8px; padding: 12px 16px; }
    .sim-note { background: #FFF8E1; border-left: 4px solid #8D6E63; padding: 8px 12px;
                border-radius: 4px; font-size: 0.9rem; color: #4E342E; }
    </style>
    """,
    unsafe_allow_html=True,
)


# ---------------------------------------------------------------------------
# Shared setup
# ---------------------------------------------------------------------------
@st.cache_resource
def connection():
    conn = get_connection()
    init_db(conn)  # safe to run on every start: no duplicate sample rows
    return conn


conn = connection()

st.sidebar.title("☕ Kaapi Kart")
st.sidebar.caption("Implementation Workbench · Xeno onboarding")
page = st.sidebar.radio(
    "Navigate",
    ["Overview", "Go-live Tracker", "Customer Data Audit", "Loyalty Calculator",
     "Campaign Builder", "Points Health Monitor", "Support Cases"],
)
reference_date = st.sidebar.date_input(
    "Reference date ('today' for checks)", value=date(2026, 6, 15),
    help="Fixed by default so results are repeatable. Used for future-DOB and inactivity checks.",
)
go_live_date = st.sidebar.date_input(
    "Go-live date", value=date(2026, 6, 12),
    help="Used to flag bills made before go-live (Task 4: complaint arrives 3 days after go-live).",
)
st.sidebar.markdown(
    '<div class="sim-note">Prototype. Store billing, Shopify and WhatsApp are '
    "<b>simulated</b> with sample CSV data. No messages are sent.</div>",
    unsafe_allow_html=True,
)

customers_raw = read_table(conn, "customers")
transactions = read_table(conn, "transactions")
cleaning = clean_customers(customers_raw, reference_date)


def download_button(df, label, filename):
    st.download_button(label, df.to_csv(index=False).encode("utf-8"), filename, "text/csv")


# ---------------------------------------------------------------------------
# Pages
# ---------------------------------------------------------------------------
def verification_panel(key):
    """Button that re-runs the real logic and updates tasks/checks it can prove."""
    st.write("Tasks that Xeno performs inside this prototype are **verified by the app**, not ticked by hand: "
             f"{', '.join(AUTO_TASKS)}. Client tasks (files, approvals) stay manual.")
    if st.button("Run automated verification", key=key, type="primary"):
        results = verify_all(cleaning, transactions, reference_date)
        apply_verification(conn, results, reference_date.strftime("%d %b %Y"))
        st.session_state["last_verification"] = results
        st.rerun()  # redraw so the progress numbers above include the new results
    results = st.session_state.get("last_verification")
    if results:
        passed = sum(ok for ok, _ in results.values())
        st.success(f"{passed} of {len(results)} automatic checks passed. Tracker updated.")
        st.dataframe(pd.DataFrame([{"check": k, "result": "PASS" if ok else "FAIL", "evidence": ev}
                                   for k, (ok, ev) in results.items()]), hide_index=True)


def page_overview():
    st.title("Implementation Overview")
    st.write("Kaapi Kart: 12 stores (8 Bangalore, 4 Chennai) + Shopify website · "
             "go-live target: 4 weeks.")

    tasks = read_table(conn, "implementation_tasks")
    checks = read_table(conn, "readiness_checks")
    p = progress(tasks, checks)
    cases = read_table(conn, "support_cases")
    open_cases = 0 if cases.empty else int((~cases["status"].isin(["Resolved", "Closed"])).sum())
    s = cleaning.summary

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Plan progress", f"{p['tasks_pct']}%", f"{p['tasks_done']}/{p['tasks_total']} tasks")
    c2.metric("Readiness checks", f"{p['checks_done']}/{p['checks_total']}")
    c3.metric("Usable customers (sample)", s["unique_usable_mobiles"],
              f"{s['ready_customers']} ready · {s['pending_mobiles']} pending")
    c4.metric("Open support cases", open_cases)

    st.subheader("Verify progress")
    verification_panel("verify_overview")

    st.subheader("What needs attention")
    blocking = cleaning.exceptions[cleaning.exceptions["blocks_go_live"] == "Yes"]
    st.write(f"**{len(blocking)} data issues** need a client decision before those customers can go live.")
    st.dataframe(blocking[["customer_id", "issue", "proposed_action"]], hide_index=True)

    pending = tasks[tasks["status"] != "Completed"]
    st.write(f"**{len(pending)} plan tasks** are not completed yet.")
    st.dataframe(pending[["task_id", "task_name", "owner", "status"]].head(6), hide_index=True)


def page_tracker():
    st.title("Go-live Tracker")
    tasks = read_table(conn, "implementation_tasks")
    checks = read_table(conn, "readiness_checks")
    p = progress(tasks, checks)

    st.progress(p["tasks_pct"] / 100, text=f"{p['tasks_done']} of {p['tasks_total']} tasks completed "
                                            f"({p['tasks_in_progress']} in progress)")
    verification_panel("verify_tracker")

    for week, phase in PHASES.items():
        week_tasks = tasks[tasks["week"] == week]
        done = int((week_tasks["status"] == "Completed").sum())
        with st.expander(f"Week {week} — {phase}   ({done}/{len(week_tasks)} done)", expanded=(week == 1)):
            edited = st.data_editor(
                week_tasks[["task_id", "task_name", "description", "owner", "dependencies", "status", "notes"]],
                hide_index=True, key=f"week_{week}",
                disabled=["task_id", "task_name", "description", "owner", "dependencies"],
                column_config={"status": st.column_config.SelectboxColumn("status", options=STATUSES,
                                                                          required=True)},
            )
            if st.button(f"Save Week {week} changes", key=f"save_{week}"):
                original = week_tasks.set_index("task_id")
                changed = 0
                for _, row in edited.iterrows():
                    before = original.loc[row["task_id"]]
                    if row["status"] != before["status"] or (row["notes"] or "") != (before["notes"] or ""):
                        update_task(conn, row["task_id"], row["status"], row["notes"] or "")
                        changed += 1
                st.success(f"Saved {changed} change(s).")
                st.rerun()

    st.subheader("Go-live readiness checklist")
    if p["ready_for_go_live"]:
        st.success("All readiness checks are complete. Ready for the go / no-go call.")
    else:
        st.warning(f"{p['checks_total'] - p['checks_done']} readiness check(s) outstanding.")
    for _, chk in checks.iterrows():
        col1, col2 = st.columns([2, 3])
        done = col1.checkbox(chk["item"], value=bool(chk["done"]), key=f"chk_{chk['check_id']}")
        evidence = col2.text_input("Evidence", value=chk["evidence"] or "", key=f"ev_{chk['check_id']}",
                                   label_visibility="collapsed", placeholder="Evidence (e.g. test bill ID)")
        if done != bool(chk["done"]) or evidence != (chk["evidence"] or ""):
            set_check(conn, chk["check_id"], done, evidence)


def page_data_audit():
    st.title("Customer Data Audit")
    st.caption("Xeno identifies a customer by mobile number. Records are never deleted; "
               "every change and exclusion is listed in the exception report.")
    s = cleaning.summary
    c1, c2, c3, c4, c5 = st.columns(5)
    c1.metric("Records received", s["records_received"])
    c2.metric("Ready", s["ready_customers"])
    c3.metric("Pending client", s["pending_mobiles"], help="Unique mobiles held for identity confirmation")
    c4.metric("Excluded", s["excluded_records"])
    c5.metric("Merged duplicates", s["merged_records"])
    st.info(f"Unique usable customers = {s['ready_customers']} ready + {s['pending_mobiles']} pending "
            f"= **{s['unique_usable_mobiles']}**")

    tab1, tab2, tab3, tab4 = st.tabs(["Original", "Record status", "Cleaned", "Exceptions"])
    with tab1:
        st.dataframe(cleaning.original, hide_index=True)
    with tab2:
        st.dataframe(cleaning.record_level.drop(columns=["mobile_original"]), hide_index=True)
    with tab3:
        st.dataframe(cleaning.cleaned, hide_index=True)
        download_button(cleaning.cleaned, "Download cleaned CSV", "kaapi_kart_cleaned_customers.csv")
    with tab4:
        category = st.multiselect("Filter by category", sorted(cleaning.exceptions["category"].unique()))
        view = cleaning.exceptions if not category else cleaning.exceptions[
            cleaning.exceptions["category"].isin(category)]
        st.dataframe(view, hide_index=True)
        download_button(cleaning.exceptions, "Download exception CSV", "kaapi_kart_exceptions.csv")


def page_loyalty():
    st.title("Loyalty Calculator")
    st.caption("Rules: 1 pt per ₹10 (rounded down) · Gold at ₹5,000 calendar-year spend "
               "(crossing bill earns normal points, later bills 1.5×) · 100-pt birthday bonus once a year · "
               "returns take back the points earned on the bill.")

    options = {f"{r['name']} ({r['mobile']})": r for _, r in cleaning.cleaned.iterrows()}
    choice = st.selectbox("Customer", list(options.keys()))
    customer = options[choice]

    tx = transactions.copy()
    tx["norm_mobile"] = tx["mobile"].apply(lambda m: normalize_mobile(m)[0])
    tx = tx[tx["norm_mobile"] == customer["mobile"]]
    if tx.empty:
        st.warning("No bills on record for this customer.")
        return

    years = sorted({d[:4] for d in tx["bill_date"]})
    year = int(st.selectbox("Calendar year", years, index=len(years) - 1))
    birth_month = int(customer["date_of_birth"][3:5]) if customer["date_of_birth"] else None
    if birth_month is None:
        st.info("No valid date of birth on file, so no birthday bonus can be applied.")

    try:
        ledger, final, tier = calculate_points(bills_from_dataframe(tx), birth_month, year)
    except ValueError as err:
        st.error(f"Could not calculate points: {err}")
        return

    c1, c2, c3 = st.columns(3)
    c1.metric("Final balance", f"{final} pts")
    c2.metric("Tier", tier)
    c3.metric("Net annual spend", f"₹{ledger['annual_spend'].iloc[-1]:,.0f}")
    order = ["bill_id", "date", "type", "amount", "base_points", "multiplier", "birthday_bonus",
             "points_change", "points_balance", "annual_spend", "tier", "store", "note"]
    st.dataframe(ledger[order], hide_index=True)
    st.caption("Bills are matched across store and website by normalised mobile number "
               "(e.g. website bills saved as 919876543210).")
    with st.expander("Assumptions (where the rules are unclear)"):
        for a in ASSUMPTIONS:
            st.write(f"- {a}")


def page_campaign():
    st.title("Win-back Campaign Builder")
    st.markdown('<div class="sim-note">Preview and audience preparation only. '
                "No WhatsApp messages are sent from this tool.</div>", unsafe_allow_html=True)
    days = st.number_input("Inactivity period (days)", min_value=1, max_value=365, value=60)

    eligible, excluded, summary = build_audience(cleaning.record_level, transactions, reference_date, int(days))
    c1, c2, c3 = st.columns(3)
    c1.metric("Customers checked", summary["customers_checked"])
    c2.metric("Eligible", summary["eligible"])
    c3.metric("Excluded", summary["excluded"])

    st.subheader("Eligible audience")
    if eligible.empty:
        st.info("No customers match the rules for this reference date and period.")
    else:
        st.dataframe(eligible, hide_index=True)
        download_button(eligible, "Download eligible audience CSV", "winback_eligible.csv")
    st.subheader("Excluded, with reasons")
    st.dataframe(excluded[["customer_id", "name", "mobile", "last_purchase", "days_since_purchase",
                           "exclusion_reasons"]], hide_index=True)

    st.subheader("WhatsApp message preview")
    template = st.text_area("Template (placeholders: {first_name}, {expiry_date}, {offer})",
                            DEFAULT_TEMPLATE, height=110)
    col1, col2 = st.columns(2)
    expiry = col1.text_input("Offer valid until", (reference_date + timedelta(days=7)).strftime("%d %b"))
    offer = col2.text_input("Offer (client to approve)", "[offer to be confirmed by Neha]")
    sample_name = eligible["name"].iloc[0].split()[0] if not eligible.empty else "Customer"
    try:
        message, length, ok = render_message(template, sample_name, expiry, offer)
    except ValueError as err:
        st.error(str(err))
        return
    st.code(message, language=None)
    if ok:
        st.success(f"{length} characters (limit: under {MAX_MESSAGE_LENGTH}).")
    else:
        st.error(f"{length} characters: shorten the message to under {MAX_MESSAGE_LENGTH}.")
    st.caption("Measurement plan: hold out 10% of the eligible audience at random; compare 14-day "
               "return rate of messaged vs held-out customers.")


def page_health():
    st.title("Points Health Monitor")
    st.caption("Daily hypercare checks that catch 'zero points' problems before a customer reaches the "
               "counter, a counter lookup that explains a balance, and a heads-up draft for Store Operations.")

    days = st.number_input("Flag a store as quiet after this many days without bills", 1, 60, 7)
    findings = run_health_checks(cleaning.record_level, transactions, reference_date, go_live_date, int(days))
    counts = findings["severity"].value_counts() if not findings.empty else {}
    c1, c2, c3 = st.columns(3)
    c1.metric("Critical", int(counts.get("Critical", 0)))
    c2.metric("Warning", int(counts.get("Warning", 0)))
    c3.metric("Info", int(counts.get("Info", 0)))
    if findings.empty:
        st.success("No issues found.")
    else:
        st.dataframe(findings, hide_index=True)
    st.caption("Sample data is sparse, so the 'quiet store' check flags stores with few sample bills. "
               "With live data it would be run daily per store.")

    st.subheader("Counter lookup")
    st.write("Type the number exactly as the customer says it. The tool explains the balance instead of "
             "just showing a number.")
    entered = st.text_input("Customer mobile", "94455 66778")
    if entered.strip():
        result = lookup_customer(entered, cleaning.record_level, transactions, reference_date, go_live_date)
        if result["points"] is not None:
            st.success(result["headline"])
        else:
            st.warning(result["headline"])
        for line in result["explanation"]:
            st.write(f"- {line}")
        if not result["ledger"].empty:
            st.dataframe(result["ledger"], hide_index=True)

    st.subheader("Heads-up for Store Operations (preview, not sent)")
    alert = build_ops_alert(findings, reference_date)
    st.text_area("Message to Suresh", alert, height=360)
    st.download_button("Download message", alert.encode("utf-8"), "ops_alert.txt", "text/plain")


def page_support():
    st.title("Support Cases")
    tab1, tab2 = st.tabs(["Support cases", "Out-of-scope requests"])

    with tab1:
        with st.form("new_case", clear_on_submit=False):
            st.subheader("Log a case")
            c1, c2, c3 = st.columns(3)
            reported_by = c1.text_input("Reported by", "Suresh (Store Operations Head)")
            store = c2.text_input("Store", "Adyar")
            mobile = c3.text_input("Customer mobile", placeholder="10-digit mobile")
            issue = st.text_area("Reported issue", "Regular customer told she has zero points at the counter, "
                                                   "although she bought from us last week.")
            c4, c5, c6, c7 = st.columns(4)
            txn = c4.text_input("Transaction / bill ID")
            owner = c5.text_input("Owner", "Implementation Intern")
            priority = c6.selectbox("Priority", PRIORITIES, index=PRIORITIES.index("High"))
            expected = c7.date_input("Expected response", reference_date + timedelta(days=1))
            if st.form_submit_button("Create case"):
                try:
                    cid = create_case(conn, reported_by, mobile, store, issue, owner, priority, txn,
                                      expected, reference_date)
                    st.success(f"Case #{cid} created.")
                except ValueError as err:
                    st.error(str(err))

        cases = read_table(conn, "support_cases")
        st.subheader("All cases")
        if cases.empty:
            st.info("No cases yet.")
        else:
            late = overdue_cases(cases, reference_date)
            if not late.empty:
                st.warning(f"{len(late)} case(s) past their expected response date.")
            st.dataframe(cases, hide_index=True)

            st.subheader("Update a case")
            case_id = st.selectbox("Case", cases["case_id"].tolist())
            current = cases[cases["case_id"] == case_id].iloc[0]
            c1, c2 = st.columns(2)
            status = c1.selectbox("Investigation status", CASE_STATUSES,
                                  index=CASE_STATUSES.index(current["status"]))
            new_priority = c2.selectbox("Priority ", PRIORITIES, index=PRIORITIES.index(current["priority"]))
            notes = st.text_area("Resolution / investigation notes", current["resolution_notes"] or "")
            if st.button("Save case update"):
                try:
                    update_case(conn, int(case_id), status=status, resolution_notes=notes,
                                priority=new_priority)
                    st.success("Case updated.")
                    st.rerun()
                except ValueError as err:
                    st.error(str(err))

    with tab2:
        st.caption("Requests outside the current contract are logged here, separately from support "
                   "cases. Nothing logged here is a commitment.")
        with st.form("scope"):
            requested_by = st.text_input("Requested by", "Suresh")
            request = st.text_input("Request", "Launch a referral programme by next week")
            in_contract = st.checkbox("Included in current contract", value=False)
            if st.form_submit_button("Log request"):
                try:
                    create_scope_request(conn, requested_by, request, in_contract, reference_date)
                    st.success("Request logged and routed to the account team.")
                except ValueError as err:
                    st.error(str(err))
        st.dataframe(read_table(conn, "scope_requests"), hide_index=True)


PAGES = {
    "Overview": page_overview,
    "Go-live Tracker": page_tracker,
    "Customer Data Audit": page_data_audit,
    "Loyalty Calculator": page_loyalty,
    "Campaign Builder": page_campaign,
    "Points Health Monitor": page_health,
    "Support Cases": page_support,
}
PAGES[page]()
