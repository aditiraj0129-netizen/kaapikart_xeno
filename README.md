# Kaapi Kart Implementation Workbench

A working prototype of the job an Implementation Intern does when a retail brand goes live on Xeno: check the client's customer data, set up and test the loyalty rules, prepare a campaign audience, handle support issues after launch, and catch problems before the client's customers run into them.

I built it for the Xeno Implementation Intern assignment. The client, Kaapi Kart, is fictional: a coffee and snacks chain with 12 stores (8 in Bangalore, 4 in Chennai), a Shopify website and about 40,000 customers.

**Author:** Aditi Raj, Vellore Institute of Technology

**Important:** this is a prototype. It is not connected to Xeno, Shopify, any store billing system or WhatsApp. Those are simulated with CSV files, and the tool never sends a WhatsApp message or a real email.

---

## Contents

1. [The assignment](#the-assignment)
2. [What the app does, page by page](#what-the-app-does-page-by-page)
3. [How each task was handled](#how-each-task-was-handled)
4. [Catching problems before the client does](#catching-problems-before-the-client-does)
5. [Daily monitoring and alerts to Suresh](#daily-monitoring-and-alerts-to-suresh)
6. [Playwright: automated demo and UI check](#playwright-automated-demo-and-ui-check)
7. [Automated tests](#automated-tests)
8. [Architecture and design decisions](#architecture-and-design-decisions)
9. [Running it](#running-it)
10. [Project layout](#project-layout)
11. [Data: what is real and what is invented](#data-what-is-real-and-what-is-invented)
12. [Assumptions and open questions for the client](#assumptions-and-open-questions-for-the-client)
13. [Bugs found during development](#bugs-found-during-development)
14. [Limitations](#limitations)
15. [How AI was used](#how-ai-was-used)

---

## The assignment

Kaapi Kart wants to go live on Xeno in 4 weeks. The assignment has four tasks:

1. **Go-live plan.** A week-by-week plan, what is needed from the client and by when, and the top risks.
2. **Customer data check.** Find every problem in 10 sample customer records, decide what Xeno can fix and what the client must confirm, and count the unique usable customers. Xeno identifies a customer by mobile number.
3. **Loyalty and campaign.** Calculate one customer's points bill by bill under the given rules, then design a 60-day win-back campaign.
4. **Client email.** Three days after go-live, Suresh (Store Operations Head) writes that a regular customer at the Adyar store was told she has zero points. He also wants a referral programme next week, which is not in the contract.

The written answers are in the submission PDF. This repository is the tool that does the same work and shows it running.

---

## What the app does, page by page

| Page | What you can do there |
| --- | --- |
| **Overview** | See plan progress, readiness checks, usable customers and open support cases on one screen. Run the automated verification. |
| **Go-live Tracker** | Follow the 16-task plan across 4 weeks. Change a task's status and notes and save. Fill in the 8-item go-live readiness checklist with evidence. |
| **Customer Data Audit** | See the original 10 records, the status of each record, the cleaned table and the exception report. Download the cleaned and exception files as CSV. |
| **Loyalty Calculator** | Pick a customer and see every bill with base points, multiplier, birthday bonus, points change, running balance, annual spend and tier. |
| **Campaign Builder** | Set the inactivity period (60 days by default) and see who is eligible, who is excluded and why, plus the WhatsApp message with a live character count. |
| **Points Health Monitor** | See the daily checks that find bills which will not earn points, look up a customer the way store staff would, and read the heads-up message drafted for Suresh. |
| **Support Cases** | Log and update support cases. Log out-of-contract requests, like the referral programme, in a separate list. |

The sidebar has two dates. **Reference date** is the "today" the app uses for checks (fixed at 15 Jun 2026, so results are repeatable). **Go-live date** defaults to 12 Jun 2026, three days earlier, as in Task 4.

---

## How each task was handled

### Task 1: Go-live plan

The plan has 16 tasks:

| Week | Focus |
| --- | --- |
| 1 | Discovery and data collection |
| 2 | Data cleaning and configuration |
| 3 | Integration testing and UAT |
| 4 | Go-live and monitoring |

Each task has an owner (Xeno or Kaapi Kart), its dependencies and a status. Anything with an outside lead time, such as WhatsApp and SMS sender approval or the billing system contact, is in Week 1 so it does not hold up Week 4.

The readiness checklist has 8 items that must pass before the go / no-go call:

1. Customer lookup works with normalised mobile numbers
2. Store bills tested from every store
3. Website (Shopify) bills tested
4. Points credited correctly
5. Returns reverse points correctly
6. Birthday bonus works
7. Gold multiplier works
8. Client approval received

**Progress is proven, not ticked.** The **Run automated verification** button re-runs the real logic. A task is marked Completed only when it passes, and the evidence is saved next to it. With the sample data:

| Result | Task or check | Reason |
| --- | --- | --- |
| Completed | W2-1 Data cleaning | 10 records checked, 18 issues logged, nothing dropped |
| Completed | W2-3 Loyalty setup | Ananya's fixed test case gives exactly 120, 365, 645, 789, 898, 754 |
| Completed | W3-2 Loyalty testing | Return, birthday bonus, threshold bill and 1.5x all behave as the rules say |
| In Progress | W3-1 Store bill testing | Bill T107 at T Nagar has an invalid number; bill T109 at Adyar is on a number with no profile |
| Manual | All Kaapi Kart tasks and client approval | Software cannot prove a person sent a file or gave approval |

So the Overview shows 19% (3 of 16 tasks) and 6 of 8 readiness checks. That is deliberate. The tool should refuse to call the launch ready while real problems are open.

### Task 2: Customer data check

`modules/data_cleaner.py` applies these rules:

- **Mobile numbers:** spaces, `+91`, a leading `91` on 12-digit numbers and a leading `0` on 11-digit numbers are removed. The result must be 10 digits starting with 6, 7, 8 or 9.
- **Dates of birth:** DD-MM-YYYY, DD/MM/YYYY and YYYY-MM-DD are accepted. A date that does not exist (31-02-1999) or is in the future (05-11-2027) is left blank and sent to the client, never guessed.
- **Emails:** must look like name@domain.tld. `rahul.m@yahoo` fails and is sent to the client.
- **Cities:** only spellings we are sure about are mapped (Bengaluru to Bangalore, chennai to Chennai). Hyderabad is kept as it is. A website customer can live anywhere, so it is flagged for awareness only.
- **Test accounts:** "Test" in the name, a repeated-digit number like 9999999999, or a test email address.
- **WhatsApp consent:** copied exactly. Only "Yes" counts.

Every problem gets one of four categories:

| Category | Meaning | Example |
| --- | --- | --- |
| AUTO_FIX | A format change that does not change meaning; Xeno can do it alone | `+91 98450 11223` becomes `9845011223` |
| DUPLICATE_CANDIDATE | The same person appears twice | C001 and C003: same mobile, name, email and birthday |
| CLIENT_CONFIRMATION | Needs a decision from Kaapi Kart | C002 and C007 share a number but have different names |
| EXCLUDED | Kept out of the live customer base | C004 (5-digit number), C008 (test account) |

C001 and C003 are merged because everything matches, and the merge is logged. C002 and C007 are not merged. Guessing there could give one person's points to someone else, so both are held until the client says who owns the number.

**Nothing is deleted.** Every original record keeps a status (Ready, Needs client confirmation, Excluded, or Merged), and a test checks that all 10 are still accounted for.

**Result: 6 unique usable customers.** That is 5 ready, plus 1 number (9845011223) waiting for the client. The count:

1. Start with 10 records.
2. Remove the test record C008: 9 left.
3. Remove C004, which has no valid mobile: 8 left.
4. Merge C003 into C001: 7 left.
5. C002 and C007 share one number: 6.

### Task 3a: Loyalty points

`modules/loyalty_engine.py` is a general rules engine. `calculate_points()` takes any customer's bills; Ananya's answer is not typed in anywhere.

The rules from the assignment:

- 1 point for every Rs 10, rounded down.
- Gold once calendar-year spend reaches Rs 5,000. The bill that crosses Rs 5,000 earns normal points; later bills earn 1.5x, rounded down.
- A 100-point birthday bonus on the first bill in the birthday month, once a year.
- A returned bill takes back the points earned on it. Gold stays until 31 December.

**Worked example: Ananya Rao.** Her birthday is in March, and two of her bills came from the website:

| Bill | Amount (Rs) | What happens | Points change | Balance | Spend (Rs) | Tier |
| --- | --- | --- | --- | --- | --- | --- |
| B1 | 1,200 | 1200 / 10 = 120 | +120 | 120 | 1,200 | Regular |
| B2 | 2,450 | 245, website bill | +245 | 365 | 3,650 | Regular |
| B3 | 1,800 | Crosses Rs 5,000, so normal 180; first March bill, so +100 | +280 | 645 | 5,450 | Gold |
| B4 | 960 | 96 x 1.5 = 144 | +144 | 789 | 6,410 | Gold |
| B5 | 735 | 73 x 1.5 = 109.5, rounded down to 109 | +109 | 898 | 7,145 | Gold |
| B6 | return of B4 | The 144 earned on B4 comes back off | -144 | **754** | 6,185 | **Gold** |

The website bills were saved as `919876543210`. Because every number is normalised, they land on the same customer as her store bills. If they didn't, her points would be split across two profiles and she would reach Gold later.

### Task 3b: Win-back campaign

`modules/campaign_builder.py` finds each customer's last purchase across store **and** website bills. A customer is eligible only if all of these are true:

- the record is Ready (not a test account, not an invalid number, not waiting for the client);
- WhatsApp opt-in is Yes;
- a purchase date exists;
- the last purchase was more than the chosen number of days before the reference date.

Every excluded customer gets a written reason. On the sample data with 60 days, 2 customers are eligible: Ananya (74 days) and Vikram (82 days). Change it to 80 days and only Vikram is left.

The message preview counts characters as you type and warns at 300. The offer is left as a placeholder, because the offer is Kaapi Kart's decision. The tool does not send anything.

### Task 4: Support case and the referral request

`modules/support_manager.py` stores each case with the customer's mobile, store, bill ID, issue, owner, priority, status, expected response date and resolution notes. Three rules are built in:

- The mobile is normalised and checked when the case is created.
- A case cannot be marked Resolved or Closed without resolution notes.
- Open cases past their expected response date are flagged as overdue.

The referral programme goes into a separate **Out-of-scope requests** list, marked "Not in current contract. Route to Xeno account team for a scope discussion; no commitment made." Keeping it apart means a scope request is never confused with a bug or a promised feature.

---

## Catching problems before the client does

Suresh's complaint ("she was told she has zero points") is preventable. A customer can end up with no points for a handful of reasons, and each one can be checked every morning. `modules/health_monitor.py` runs these checks:

| Check | Why it matters | Example in sample data |
| --- | --- | --- |
| Bill with an invalid mobile number | Points can never be credited | T107 at T Nagar, number `98765` |
| Bill on a valid number with no customer profile | Customer may be told "zero points" | T109 at Adyar, `94455 66778` |
| Bill on a number waiting for identity confirmation | Points are on hold; staff may see nothing | T101 on 9845011223 |
| Return with no matching original bill | Points cannot be reversed correctly | (none) |
| Same bill returned twice | Points taken back twice | (none) |
| Invalid amount or date | Wrong or missing points | (none) |
| Store with no bills for N days | Possible broken bill feed for that store | Flagged per store |
| Bills from before go-live | Points depend on the agreed migration rule | Listed for the client |
| Customer with no valid date of birth | No birthday bonus; customer may ask why | C005, C006 |

Findings are sorted Critical, then Warning, then Info. Each one says who should be told.

**Counter lookup.** Store staff type the number the way the customer says it, and the tool explains the balance instead of only showing a number. "Zero" can mean four different things: no profile, points on hold, bill not received yet, or a bill from before go-live. Staff should know which before they speak to the customer. For `94455 66778`, the lookup says a bill was received but no profile exists, and tells staff not to say "zero points" but to raise a support case.

**Heads-up for Suresh.** From the same findings, the tool drafts a message listing each Critical and Warning problem, its customer impact and the next step. It also gives counter staff a safe line to use:

> "We are checking your points for this purchase and will confirm your balance shortly."

The aim is that Suresh hears about a problem from us before he hears about it from a customer.

---

## Daily monitoring and alerts to Suresh

`scripts/daily_check.py` runs the same checks without the app, every morning by hand or on a schedule:

1. It cleans the customer data and runs the health checks on all bills.
2. It re-runs the automated go-live verification.
3. If anything is Critical or Warning, or a check fails, it writes an email to **Suresh, copying Neha**. The subject tells him how urgent it is: `[Action needed]`, `[FYI]` or `[All clear]`.
4. It exits with code 1 when anything is Critical, so a scheduler or CI job can flag the run.

**Who gets which alert is deliberate:**

- Bill and points problems that affect customers go to the **client** (Suresh, cc Neha).
- If the check itself crashes, that is our problem, so the alert goes to the **Xeno team only**. The client should never receive our internal errors.

**Emails are saved, not sent.** By default they are written to `outbox/` as `.eml` files, which open in Apple Mail. Real sending only happens with `--send`, and only if SMTP settings are provided (`KK_SMTP_HOST`, `KK_SMTP_USER`, `KK_SMTP_PASSWORD`). All default addresses use the reserved `.example` domain, which never delivers.

```bash
python scripts/daily_check.py                  # check; write an email if there are problems
python scripts/daily_check.py --always         # also write an "all clear" email
python scripts/daily_check.py --reference-date 2026-06-15 --go-live-date 2026-06-12
```

To run it every morning at 9:00 on a Mac, run `crontab -e` and add this line, with your own path:

```
0 9 * * * cd /Users/YOU/path/kaapi-kart-implementation && .venv/bin/python scripts/daily_check.py >> outbox/cron.log 2>&1
```

---

## Playwright: automated demo and UI check

`scripts/demo_walkthrough.py` uses Playwright to drive a real browser through the app, the way a person would. It does two jobs at once.

**1. Records the demo.** It starts the app with its own demo database, so your normal data is untouched. It then visits all 7 pages, shows a caption at the bottom of the screen for each scene, and saves:

- a video, `demo_output/video/kaapi_kart_demo.webm` (plus `.mp4` if ffmpeg is installed);
- 18 screenshots, `demo_output/screenshots/01_...png` to `18_...png`.

**2. Checks the UI end to end.** At each scene it checks that the right result is on screen:

- 6 usable customers on the data page;
- 754 points on the loyalty page;
- 7 of 8 verification checks passing;
- the "no customer profile" explanation for the Adyar number;
- the support case being created.

If any step fails, it saves a `FAILED_<scene>.png` screenshot, writes an internal alert email for the Xeno team to `outbox/`, and exits with code 1.

```bash
python -m playwright install chromium          # first time only
python scripts/demo_walkthrough.py --headed    # watch it run
python scripts/demo_walkthrough.py             # run without showing the browser
```

**Taking it further:** in a real rollout this walkthrough would run after every change (for example in GitHub Actions). If an update broke the loyalty page, the team would find out from a failed run, not from a client. The narration for the demo video is in `DEMO_SCRIPT.md`.

---

## Automated tests

There are 71 pytest tests. All of them pass:

```bash
source .venv/bin/activate
python -m pytest -v
```

| Test file | What it covers |
| --- | --- |
| `test_data_cleaner.py` | Every mobile format, impossible and future dates, emails, city mapping, test accounts, and each assignment rule for C001 to C010; nothing dropped; the count of 6 |
| `test_loyalty.py` | Normal points, rounding down, the threshold bill, 1.5x, birthday bonus once, return reversal, Ananya's full sequence ending at 754, no bonus without a birthday, an invalid return |
| `test_campaign.py` | Last purchase across store and website, the eligible list, every exclusion reason, a configurable inactivity period, the message length limit |
| `test_health_monitor.py` | Each health check (including invented bad returns), sort order, counter lookup in every situation, the alert text |
| `test_support.py` | Case validation, resolve needs notes, overdue cases, referral logged as out of scope, tracker updates, database setup that runs twice without duplicates, automated verification |
| `test_alerting.py` | Suresh and Neha as recipients, subject levels, internal alerts kept internal, `.eml` output, SMTP refusing without settings, daily check exit codes |

---

## Architecture and design decisions

```
Streamlit pages (app.py)            screens and input only
        |
Business logic (modules/)           every rule lives here and is tested
  data_cleaner        loyalty_engine      campaign_builder
  support_manager     implementation_tracker
  health_monitor      alerting
        |
SQLite (database/db.py)             customers, bills, tasks, checks, cases, scope requests
        ^
Sample CSV files (data/)            loaded once on first start

Scripts (scripts/)                  daily_check.py and demo_walkthrough.py use the same modules
```

The main design choices, and why:

- **No business rules in the UI.** Every rule is a plain Python function. It can be tested without a browser and explained without Streamlit, and the daily check script uses exactly the same code as the app.
- **Streamlit, pandas and SQLite.** These are enough for a single-user internal tool. There is nothing to set up beyond `pip install`, and no extra services.
- **Every CSV column is read as text.** If mobile numbers were read as numbers, `09845011223` would silently lose its leading zero and hide a real format problem.
- **"Today" is a setting.** With the real date, the 60-day audience and the future-date check would change every day, and tests would break over time.
- **The database setup can run any number of times.** Tables use `CREATE TABLE IF NOT EXISTS` and sample rows use `INSERT OR IGNORE` with fixed IDs, so restarting the app never duplicates data.
- **Unclear rules are settings, not silent choices.** For example, whether a birthday bonus is taken back when its bill is returned is a parameter that defaults to "no", and it is listed as a question for the client.
- **The demo uses its own database** (via the `KK_DB_PATH` environment variable), so recordings never add test cases to real data.

---

## Running it

You need Python 3.10 or newer (tested with 3.13). On macOS:

```bash
cd kaapi-kart-implementation
chmod +x run.sh
./run.sh
```

`run.sh` creates a virtual environment, installs the requirements, runs the tests and opens the app at http://localhost:8501. Press Ctrl+C to stop it.

Or step by step:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python -m pytest -q
streamlit run app.py
```

To reset saved statuses and cases, stop the app and delete `database/kaapi_kart.db`. It is rebuilt from the CSV files on the next start.

---

## Project layout

```
kaapi-kart-implementation/
  app.py                         Streamlit app, 7 pages
  run.sh                         setup, tests and launch in one command
  requirements.txt
  pytest.ini
  DEMO_SCRIPT.md                 narration for the demo video
  .streamlit/config.toml         light theme with a coffee-brown accent
  data/
    customers.csv                the 10 records from Appendix A, unchanged
    transactions.csv             bills B1-B6 from Appendix B, plus sample bills T101-T109
  modules/
    data_cleaner.py              Task 2
    loyalty_engine.py            Task 3a
    campaign_builder.py          Task 3b
    support_manager.py           Task 4
    implementation_tracker.py    Task 1, plus automated verification
    health_monitor.py            daily checks, counter lookup, heads-up message
    alerting.py                  client and internal emails
  database/
    db.py                        SQLite setup
  scripts/
    daily_check.py               morning check and email to Suresh
    demo_walkthrough.py          Playwright demo recording and UI check
  tests/                         71 tests
```

---

## Data: what is real and what is invented

| Data | Source |
| --- | --- |
| Customers C001 to C010 | Exactly as in Appendix A of the assignment |
| Bills B1 to B6 (Ananya) | Exactly as in Appendix B, dated 2026 |
| Bills T101 to T109 | **Invented by me** to exercise the campaign builder and health checks |

The invented bills are designed to trigger specific situations:

- T107 has an invalid number.
- T109 at Adyar is on a number with no profile; it recreates the Task 4 complaint.
- T101 is on the shared number 9845011223.
- T102 and T103 make Karthik a recent buyer.

---

## Assumptions and open questions for the client

**Rounding for Gold bills.** 1.5x is applied to the already-rounded normal points: Rs 735 gives 73, then 109. Applying it before rounding would give 110, and Ananya would end on 755. This is the first question for Neha.

**Returns and Gold.** A return reduces annual spend, but Gold is kept until 31 December, as the rules say.

**Returns and the birthday bonus.** The bonus is not taken back when its bill is returned, because the rule only mentions "points earned on" the bill. This needs confirming.

**Merging duplicates.** Records are merged only when mobile, name, email and date of birth all match. Anything less goes to the client.

**Bills before go-live.** Whether they earn points depends on a migration rule that still has to be agreed.

---

## Bugs found during development

These are real problems found while building and testing. Each fix is in the code.

1. **A test expected the wrong result.** The test for a 90-day inactivity period expected Vikram to be eligible. His last purchase was 82 days earlier, so the code was right and the test was wrong. The test now uses 80 days. Lesson: work out the expected answer by hand before writing the test.
2. **Mixed values in a number column.** "Days since purchase" held whole numbers for most customers and an empty string for customers with no purchase, and Streamlit warned while converting the table. It now uses a proper nullable integer column.
3. **Verification button crashed two pages.** A helper function was not where the page code expected it, which raised `NameError` on Overview and Go-live Tracker. A smoke test that loads every page caught it before anyone saw it.
4. **Progress numbers did not update after verification.** Streamlit draws the page top to bottom, so the metrics at the top had already been drawn before the button saved its results. The page now redraws right after verification.
5. **Daily check crashed when printing the email's location.** It tried to show the path relative to the project folder, which fails when the outbox is somewhere else. A test that writes to a temporary folder caught it.
6. **Demo captions and a hidden column.** Reviewing the recorded screenshots showed long captions cut off behind the sidebar, and the loyalty table pushing the balance column off screen. The captions were moved and the columns reordered.

---

## Limitations

**Integrations are simulated.** Store billing, Shopify and WhatsApp are CSV files. A real rollout needs the client's billing vendor and Xeno's own connectors.

**Emails are saved, not sent.** SMTP sending exists but is off unless configured.

**Single-user local tool.** There is no login, no user roles and no audit history of who changed what.

**Simple quiet-store check.** It compares days since the last bill against a fixed limit. With live data it should compare each store against its own normal daily bill count.

**Deployment.** SQLite keeps data in a file on disk. On hosts where the file system resets on restart, saved statuses and cases are lost. A hosted version would need a managed database.

---

## How AI was used

The assignment allows AI tools, and I used an AI assistant throughout this project. It wrote first drafts of the modules and tests from my requirements, suggested implementation details, and helped me debug the bugs listed above. It also helped me review the written answers for the PDF.

These decisions were mine:

- building a working tool instead of a written-only answer, and choosing the stack (Python, Streamlit, SQLite, pytest);
- what each part had to do: the four data-quality categories, never merging conflicting identities, the configurable reference date and inactivity period, and keeping the referral request out of scope;
- adding prevention after go-live: the health checks, the counter lookup and warning Suresh before customers complain;
- having the app prove task progress instead of ticking boxes;
- using Playwright for the demo and adding the email alerts.

I ran the app and the tests on my own machine, checked the results against the assignment by hand (including Ananya's points), and reviewed each module so that I can explain and stand behind every part of it.
