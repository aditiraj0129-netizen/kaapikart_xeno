
# Demo video script: Kaapi Kart Implementation Workbench

**Presenter:** Aditi Raj, Vellore Institute of Technology
**Video:** `python scripts/demo_walkthrough.py --headed` records about 2 minutes with on-screen captions.
**Voice-over:** about 300 words, roughly 2.5 words per second. If you need more time, set `READING_SPEED = 0.9` in `scripts/demo_walkthrough.py` (about 2.5 minutes).

Times are approximate. Start speaking when the caption for that scene appears.

---

## 0:00 Opening (about 8 seconds)

**Screen:** title caption on the Overview page.

> "Hi, I'm Aditi Raj from VIT. For the Kaapi Kart assignment I built a small working tool that does the implementation work, using the assignment's sample data. Integrations are simulated and nothing is sent."

## 0:08 Overview (about 20 seconds)

**Screen:** metrics, then "Run automated verification", then the PASS/FAIL table.

> "This is the overview of the go-live. Progress isn't ticked by hand. This button re-runs the real logic and completes only what it can prove: data cleaning, loyalty setup and loyalty testing.
> It does not say we're ready. Two bills fail: an invalid number at T Nagar, and an Adyar bill on a number with no profile, which is exactly Suresh's complaint."

## 0:28 Task 1: Go-live plan (about 12 seconds)

**Screen:** Week 1 tasks, then the readiness checklist.

> "Task 1. Sixteen tasks over four weeks, each with an owner and dependencies. Week 1 starts anything slow, like WhatsApp approval. Eight readiness checks need evidence; client approval stays manual."

## 0:40 Task 2: Customer data (about 17 seconds)

**Screen:** metrics, then the Exceptions tab, then the Cleaned tab.

> "Task 2. Ten records give six usable customers: five ready, one waiting for the client. C001 and C003 are the same person, so they're merged and logged. C002 and C007 share a number with different names, so I don't merge them; the client decides. Nothing is deleted or invented."

## 0:57 Task 3a: Loyalty points (about 12 seconds)

**Screen:** Ananya's 754 points, then the bill table.

> "Task 3a. Ananya ends on 754 points, Gold. B3 crosses five thousand, so it earns normal points plus the birthday bonus. Later bills get 1.5 times, and the return takes back 144."

## 1:09 Task 3b: Win-back campaign (about 15 seconds)

**Screen:** eligible list, then excluded list, then the message preview.

> "Task 3b. Two customers are eligible after 60 days. Every exclusion has a reason, like no consent or a test account. The message stays under 300 characters, Neha approves the offer, and a 10% holdout measures the result."

## 1:24 Prevention: Points Health Monitor (about 18 seconds)

**Screen:** findings, then the counter lookup, then the message to Suresh.

> "This is how we avoid Suresh's complaint. Daily checks find bills that won't earn points. The counter lookup tells staff why a balance looks empty, so they never just say zero points. And Suresh gets a heads-up before a customer complains."

## 1:42 Task 4: Support and referral (about 13 seconds)

**Screen:** the Adyar case being created, then Out-of-scope requests.

> "Task 4. The Adyar complaint is logged with the bill, owner and a response date. The referral programme isn't in the contract, so it goes to the account team, with no promise made."

## 1:55 Closing (about 6 seconds)

**Screen:** summary caption.

> "Seventy-one automated tests cover these rules. Thank you."

---

## Optional extra clip (record separately, about 20 seconds)

**Screen:** terminal. Run `python scripts/daily_check.py`, then `open outbox/` and open the email.

> "This script runs the same checks every morning. If something is critical, it writes an email to Suresh, copying Neha. If our own automation breaks, only the Xeno team is alerted, never the client."

---

#
