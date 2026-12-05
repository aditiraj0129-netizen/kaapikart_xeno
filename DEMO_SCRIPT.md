cd ~/Downloads/kaapi-workbench-v5/kaapi-kart-implementation
cat > DEMO_SCRIPT.md << 'EOF'
# Demo video script: Kaapi Kart Implementation Workbench

**Presenter:** Aditi Raj, Vellore Institute of Technology
**Length:** about 5 to 6 minutes
**How to record:** run the app (`./run.sh`), start a QuickTime screen recording, and click through each part as you speak. The **Do** lines tell you what to click; the quoted lines are what you say.

Keep the sidebar reference date at 15 Jun 2026 and the go-live date at 12 Jun 2026, so the numbers on screen match this script.

---

## 1. Introduction (about 30 seconds)

**Do:** Open the app on the Overview page. Leave it still while you talk.

> "Hi, I'm Aditi Raj, a final-year student at Vellore Institute of Technology. This is my submission for the Xeno Implementation Intern assignment.
>
> The assignment describes Kaapi Kart, a coffee chain with twelve stores and a Shopify website, going live on Xeno in four weeks. It asks for a go-live plan, a check of their customer data, a loyalty points calculation, a win-back campaign, and a reply to a complaint from Suresh, their Store Operations Head.
>
> I answered all four tasks in my PDF. But I also wanted to show how I'd actually do this work, so I built a small tool that does it: it cleans the data, calculates points, prepares the campaign audience, logs support cases, and catches problems before the client's customers notice them.
>
> One thing to be clear about: this runs on the sample data from the assignment. The store billing system, Shopify and WhatsApp are simulated with files, and the tool never sends a real message."

---

## 2. The sidebar (about 20 seconds)

**Do:** Point at the sidebar: the page list, the two dates, and the yellow note.

> "On the left are the seven pages, one for each part of the job.
>
> Below them are two dates. The reference date is the 'today' the app uses for its checks. I fixed it at 15 June 2026, so the results are the same every time I run it. If it used the real date, the 60-day campaign audience would change every single day.
>
> The go-live date is 12 June, three days earlier, which matches the assignment: Suresh's complaint arrives three days after go-live.
>
> And the yellow note says plainly that the integrations are simulated, so nobody mistakes this for a live system."

---

## 3. Overview and automated verification (about 45 seconds)

**Do:** Point at the four metric boxes. Click **Run automated verification**. Scroll down to the PASS / FAIL table.

> "The Overview is the screen I'd open first every morning. It shows plan progress, readiness checks, how many usable customers we have, and how many support cases are open.
>
> I didn't want progress to depend on someone ticking boxes, because a tick doesn't prove anything. So this button re-runs the actual logic. If the data cleaning works, that task is marked complete. If Ananya's points come out exactly as the rules say, the loyalty setup and loyalty testing tasks are complete. Each one saves its evidence, so anyone can see why it passed.
>
> Now we're at three of sixteen tasks and six of eight readiness checks. Look at what failed: store testing. One bill at the T Nagar store has an invalid phone number, and one bill at Adyar is on a number that has no customer profile. That Adyar bill is exactly the situation in Suresh's complaint.
>
> So the tool refuses to say we're ready to go live. I think that's the right behaviour. I'd much rather it blocks the launch than hides a problem.
>
> The Kaapi Kart tasks, like sending files or giving approval, stay manual. Software can't prove that a person did those."

---

## 4. Task 1: Go-live Tracker (about 40 seconds)

**Do:** Open **Go-live Tracker**. Expand Week 1. Change one status in the table, then click **Save Week 1 changes**. Scroll down to the readiness checklist and type something in one evidence box.

> "Task 1 is the four-week plan. Week 1 is discovery and data collection, Week 2 is cleaning and configuration, Week 3 is testing with the client, and Week 4 is go-live and monitoring.
>
> Every task has an owner, either Xeno or Kaapi Kart, and its dependencies. I put anything with an outside waiting time in Week 1, like WhatsApp and SMS sender approval and getting the billing system contact. If those start late, they delay everything after them.
>
> I can change a task's status and add notes here, and when I save, it's stored in the database, so it's still there next time.
>
> Below is the go-live readiness checklist: customer lookup, store bills, website bills, points, returns, birthday bonus, the Gold multiplier and client approval. Each item has an evidence box, because 'it works' isn't enough. I want a bill number or a test result next to it."

---

## 5. Task 2: Customer Data Audit (about 70 seconds)

**Do:** Open **Customer Data Audit**. Point at the metrics and the blue line showing 6. Click the **Original** tab, then **Record status**, then **Exceptions**. In the filter, choose `CLIENT_CONFIRMATION`. Then open **Cleaned** and point at the download button.

> "Task 2 is the customer data. Xeno identifies a customer by mobile number, so getting the number right matters most.
>
> The Original tab shows the ten records exactly as the client sent them. The same number appears in different formats: with plus 91, with 91 at the front, with a zero at the front, with spaces. The tool turns all of these into one clean ten-digit number.
>
> The answer is six usable customers: five ready, and one number that's waiting for the client.
>
> In Record status, every one of the ten records is still listed with its status. Nothing is deleted. Even the test account and the invalid number are kept, just marked as excluded, and a test checks that all ten are always accounted for.
>
> The Exceptions tab is the report I'd send to Neha. Every problem has one of four categories.
>
> Auto-fix is a format change that doesn't change the meaning, so Xeno can just do it.
>
> Duplicate is the same person twice. C001 and C003 are both Ananya, with the same number, name, email and birthday, so they're merged, and the merge is written down.
>
> Client confirmation means we shouldn't guess. C002 and C007 share a phone number but have different names. If I merged them, I might give one person's points to someone else, so the tool holds both and asks the client who owns the number. Rahul's email is missing its ending, and Meera's birthday is in the future, so both go to the client too.
>
> Excluded means kept out of the live data: the five-digit number and the test account.
>
> The Cleaned tab is the final table. Missing values like Karthik's email are left blank, not made up. Sneha lives in Hyderabad, where there's no store, but she shops on the website, so she stays in. Both tables can be downloaded as files to send to the client."

---

## 6. Task 3a: Loyalty Calculator (about 50 seconds)

**Do:** Open **Loyalty Calculator**. Ananya is already selected. Point at 754 and Gold, then walk through the table row by row. Open the **Assumptions** box at the bottom.

> "Task 3a is Ananya's loyalty points. This isn't a typed-in answer; it's a rules engine that works for any customer's bills.
>
> First, two of her bills came from the website, where her number was saved with 91 in front. Because every number is cleaned first, those bills land on the same customer. Otherwise her points would be split across two profiles.
>
> Now the bills. B1 is 1,200 rupees, so 120 points, one point per ten rupees. B2 adds 245.
>
> B3 is the important one. It takes her total spend past 5,000 rupees, and the rule says the bill that crosses the line still earns normal points, so 180, not 270. It's also her first bill in March, her birthday month, so she gets the 100-point bonus. Now she's Gold.
>
> From B4 she earns one and a half times: 96 becomes 144. B5 is 73 times one and a half, which is 109.5, rounded down to 109.
>
> Then B6 is a return of B4, so the 144 points she earned on that bill are taken back. Her spend goes down too, but Gold stays until 31 December, as the rules say.
>
> Final answer: 754 points, Gold.
>
> Where the rules aren't clear, I wrote down what I assumed instead of deciding quietly. For example, rounding before or after the one-and-a-half times changes her total from 754 to 755. That's a question I'd ask Neha."

---

## 7. Task 3b: Campaign Builder (about 50 seconds)

**Do:** Open **Campaign Builder**. Point at the 60-day setting and change it to 80, then back to 60. Scroll to the excluded table. Scroll to the message, type an offer in the offer box, and point at the character count.

> "Task 3b is the win-back campaign for customers who haven't visited in 60 days.
>
> The 60 days is a setting. If I change it to 80, Ananya drops out, because her last visit was 74 days ago, and only Vikram is left. At 60 there are two customers: Ananya and Vikram.
>
> The last visit is checked across both the stores and the website, so someone who only shopped online isn't wrongly treated as inactive.
>
> The excluded table matters just as much. Everyone left out has a reason written next to them: Sneha hasn't agreed to WhatsApp messages, the test account is excluded, the shared number is still waiting for the client, Karthik bought something recently, and Meera has no purchase on record yet.
>
> Here's the WhatsApp message. It counts characters as I type and warns me before 300. The offer is a blank for Neha to fill in, because the discount is the client's decision, not mine.
>
> To find out whether it worked, I'd keep 10 percent of the eligible customers aside and not message them, then compare how many of each group came back in two weeks. That tells you how many visits the message actually caused.
>
> And this page never sends anything. It only prepares the list and the message."

---

## 8. Points Health Monitor: stopping problems early (about 60 seconds)

**Do:** Open **Points Health Monitor**. Point at the Critical, Warning and Info counts and the findings table. In the counter lookup, show the result for `94455 66778`, then type `+91 98765 43210`. Scroll to the message to Suresh and point at the download button.

> "This page is the part I care about most, because it's about Suresh's complaint: a regular customer was told she has zero points. That's embarrassing for the store, and I think it's preventable.
>
> A customer usually ends up with no points for a handful of reasons, and each one can be checked every morning. The bill has an invalid phone number. The bill is on a number with no customer profile. The number is on hold because two people share it. A return doesn't match any original bill, or the same bill is returned twice. A store has gone quiet, which might mean its billing feed is broken. Or the bill is from before go-live. The tool checks all of these and sorts them by how serious they are.
>
> Then there's the counter lookup, which is what I'd give store staff. They type the number the way the customer says it. For the Adyar number, it doesn't just show zero. It says a bill was received but there's no profile, and it tells staff not to say 'zero points' but to raise a support case.
>
> Zero can mean four different things: no profile, points on hold, a bill that hasn't arrived yet, or a bill from before go-live. Staff should know which one before they talk to the customer.
>
> If I type Ananya's number with plus 91 and spaces, it still finds her: 754 points.
>
> At the bottom is a message drafted for Suresh from today's findings. It lists each problem, what the customer would experience, the next step, and a line staff can safely use at the counter. The idea is simple: Suresh should hear about a problem from us before he hears about it from a customer."

---

## 9. Task 4: Support Cases (about 45 seconds)

**Do:** Open **Support Cases**. Type `94455 66778` as the mobile and `T109` as the bill ID, then click **Create case**. Scroll to **Update a case**, set the status to Resolved with the notes empty, and click save so the error shows. Open the **Out-of-scope requests** tab and click **Log request**.

> "Task 4 is Suresh's email itself. The complaint is logged as a support case with the customer's number, the store, the bill, who owns it, its priority, and when we'll respond.
>
> A few rules are built in. The phone number is checked when the case is created. A case can't be closed without notes explaining what was done; if I try, it stops me. And if a case goes past its response date, it's flagged as overdue.
>
> Suresh also asked for a referral programme by next week. That isn't in Kaapi Kart's current contract, so it doesn't go in as a support case. It goes into a separate out-of-scope list, marked 'not in contract', and it's passed to Xeno's account team to discuss. Nothing is promised. Keeping it separate means a new feature request never gets mixed up with a bug, and nobody accidentally commits to something that isn't in the contract."

---

## 10. Automation behind the scenes (about 45 seconds)

**Do:** Switch to the terminal. Run `python scripts/daily_check.py`, then `open outbox/` and open the email.

> "Two scripts run without the app.
>
> The first is the daily check. It runs the same health checks every morning, and if anything is critical, it writes an email to Suresh, copying Neha, with the problems and next steps. It also finishes with an error code, so a scheduler can see something needs attention. On a Mac, one line in the crontab runs it at nine every morning.
>
> I was careful about who gets which email. Problems with bills and points go to the client, because they affect customers. But if our own script breaks, that alert goes only to the Xeno team. The client shouldn't get our internal errors.
>
> Right now the emails are saved as files that open in Apple Mail. Real sending only works if someone sets up a mail server, so nothing goes out by accident.
>
> The second script uses Playwright. It opens a real browser and clicks through every page like a person would. It checks that the right numbers are on screen, like six customers and 754 points, records a video, and takes screenshots. If anything is wrong, it stops, saves a screenshot of the failure and alerts the team. In a real project, this would run after every change, so a broken page is caught before the client ever sees it."

---

## 11. Testing and design (about 30 seconds)

**Do:** In the terminal, run `python -m pytest -q` and let it show `71 passed`.

> "There are 71 automated tests. They cover every case in the assignment: each phone number format, the duplicate, the conflict, the future birthday, every step of Ananya's points, the campaign exclusions, the health checks and the email alerts.
>
> On design: all the business rules live in plain Python modules, separate from the screens. That means the rules can be tested without opening the app, and the daily check uses exactly the same code as the app does. The data is stored in SQLite, and the setup can run any number of times without creating duplicate records."

---

## 12. Closing (about 25 seconds)

**Do:** Go back to the Overview page.

> "To sum up: the plan, the data check, the loyalty calculation, the campaign and the support case are all working here, plus the daily checks that warn Suresh before his customers notice anything.
>
> What's real is the logic and the data from the assignment. What's simulated is the integrations, and the bills starting with T, which I added to test these situations. The code and a live version are linked in my PDF.
>
> Thank you for watching."

---

## Recording tips

1. Run `./run.sh` and wait for the app to open. Zoom the browser to 110% if the text looks small.
2. Read the script out loud once before recording.
3. Open QuickTime, then File, then New Screen Recording. Choose your microphone under Options.
4. Record in parts if that's easier (for example, sections 1 to 5, then 6 to 12), and join them in iMovie.
5. Speak a little slower than feels natural, and pause briefly after each answer (6 customers, 754 points, 2 eligible).
6. The 2-minute automated video (`python scripts/demo_walkthrough.py --headed`) is a backup with captions, if you don't want to use your voice.
EOF
git add DEMO_SCRIPT.md
git commit -m "Full demo narration covering all features"
git push
