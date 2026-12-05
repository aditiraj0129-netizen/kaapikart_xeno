# Demo video script — Kaapi Kart Implementation Workbench

**Length:** about 4 minutes with voice-over (the automated recording runs about 80 seconds; pause or slow it down when you narrate, or record yourself clicking through by hand following these scenes).
**Presenter:** Aditi Raj, Vellore Institute of Technology

Scene numbers match the captions in the automated recording (`scripts/demo_walkthrough.py`).

---

## Opening (15 seconds) — no screen action

> "Hi, I'm Aditi Raj from VIT. For the Kaapi Kart assignment I did two things: I wrote the go-live plan and answers, and I built a small working tool that does the implementation work itself — cleaning the data, checking points, preparing the campaign, and catching problems before the client's customers notice. Everything runs on the assignment's sample data. Store billing, Shopify and WhatsApp are simulated; nothing is sent."

## Scene 1 — Overview (30 seconds)

**Show:** Overview page → click **Run automated verification**.

> "This is the overview: plan progress, readiness checks, usable customers and open cases.
> I didn't want progress to be manual ticks, so this button re-runs the real logic. It completes only the tasks it can prove — data cleaning, loyalty setup and loyalty testing — and saves the evidence.
> Notice it does **not** say we're ready. Store testing fails, because two bills have real problems: one at T Nagar with an invalid number, and one at Adyar on a number with no profile. That second one is exactly the situation in Suresh's complaint. I'd rather the tool block go-live than hide it."

## Scene 2 — Go-live Tracker, Task 1 (25 seconds)

**Show:** expand Week 1, scroll to the checklist.

> "Task 1: the four-week plan. Every task has an owner — Xeno or Kaapi Kart — and its dependencies. Week 1 front-loads anything with an outside lead time, like WhatsApp and SMS approvals and the billing-system contact.
> The readiness checklist needs evidence for each item. Client approval stays manual, because software can't prove a person approved something."

## Scene 3 — Customer Data Audit, Task 2 (40 seconds)

**Show:** metrics → Exceptions tab → Cleaned tab.

> "Task 2. Ten records in. Xeno identifies a customer by mobile, so the first step is normalising numbers: +91, 91 and a leading zero all become 10 digits.
> The result is 6 usable customers: 5 ready and 1 pending.
> C001 and C003 are the same Ananya — same mobile, name, email and birthday — so they're merged and the merge is logged. C002 and C007 share a number but have different names, so the tool refuses to merge them and asks the client. Guessing there could give one person's points to someone else.
> Every issue has a category: safe auto-fix, duplicate, needs client confirmation, or excluded. Missing values like Karthik's email are left blank, never invented. And nothing is deleted — a test checks that every original record is still accounted for."

## Scene 4 — Loyalty Calculator, Task 3a (35 seconds)

**Show:** Ananya's ledger.

> "Task 3a. This is a reusable rules engine, not a hard-coded answer.
> Her website bills were saved as 91-prefixed numbers; because we normalise, they still count.
> B3 takes her past ₹5,000, so it earns normal points — 180 — plus the 100 birthday bonus, since it's her first March bill. From B4 she's Gold: 96 times 1.5 is 144. B5 is 73 times 1.5, 109.5, rounded down to 109. Then B4 is returned, so the 144 earned on it comes back off.
> Final: 754 points, Gold — and Gold stays till 31 December.
> Where the rules are unclear — like rounding before or after the 1.5× — I listed the assumption and made it a question for Neha rather than deciding silently."

## Scene 5 — Campaign Builder, Task 3b (30 seconds)

**Show:** eligible table → excluded table → message preview.

> "Task 3b: the win-back audience. Inactivity period and 'today' are settings, so results are repeatable.
> Last purchase is checked across store and website. Every excluded customer has a written reason: no WhatsApp consent, test account, identity still unresolved, bought recently, or no purchase on record.
> The message preview counts characters live, and the offer is left as a placeholder, because the offer is the client's decision, not mine.
> To measure it, I'd hold out 10% of the audience and compare their return rate with the people we messaged."

## Scene 6 — Points Health Monitor, prevention (40 seconds)

**Show:** findings → counter lookup → heads-up message.

> "This is what I'd want running in the first two weeks after go-live. Suresh's complaint — 'she was told zero points' — is preventable.
> Every day the tool checks for bills that won't earn points: invalid numbers, numbers with no profile, numbers on hold, returns without an original bill, double returns, and stores that have gone quiet, which might mean a broken feed.
> The counter lookup explains *why* a balance looks empty. Zero can mean no profile, points on hold, bill not received, or a bill from before go-live — and staff should know which before they speak to a customer.
> And it drafts a heads-up for Suresh with each problem, the customer impact and the next step, plus a safe line for staff. The goal is that Suresh hears from us before he hears from a customer."

## Scene 7 — Support Cases, Task 4 (30 seconds)

**Show:** create the Adyar case → Out-of-scope tab.

> "Task 4. I log Suresh's complaint with the mobile, store, bill, owner, priority and a response date. A case can't be closed without resolution notes, and overdue cases are flagged.
> The referral programme goes into a separate out-of-scope list marked 'not in contract — no commitment'. So it's never confused with a bug, and we never promise a feature that isn't in the contract."

## Scene 8 — Automation behind the scenes (25 seconds) — show the terminal

**Show:** run `python scripts/daily_check.py`, then open the `.eml` file in `outbox/`.

> "Two scripts run without the UI. The daily check runs the same health checks every morning. If something is critical, it writes an email to Suresh, copying Neha, and exits with an error code, so a scheduler can flag it.
> Notice who gets what: bill problems go to the client, but if our own automation breaks, that alert goes to the Xeno team only. The client shouldn't receive our internal errors.
> This demo itself was recorded by a Playwright script that clicks through every page and checks the key numbers — 6 customers, 754 points — so if a change ever breaks something, the walkthrough fails and alerts us."

## Closing (15 seconds)

> "71 automated tests cover the rules, including every case from the assignment. What's real: the logic and the assignment data. What's simulated: the integrations and the bills starting with T. Thank you."

---

### Recording tips
- Use the automated video as your screen footage and record your voice over it (iMovie: drag in the .mp4, then add a voice-over), or record yourself clicking with QuickTime → File → New Screen Recording.
- Zoom the browser to 110% if text looks small.
- Keep the reference date at 15 Jun 2026 so your numbers match this script.
