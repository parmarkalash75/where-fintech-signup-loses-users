# Which fix first (RICE) and the product spec for the winner

Built 8 Dec 2026. Script: `src/rice.py` (run from the repo root: `PYTHONPATH=src python3 src/rice.py`). Outputs: `outputs/rice_scores.csv`, `outputs/rice_sensitivity.csv`. No review text is used anywhere in this file.

**The three fixes, named in full** (all for a digital personal-loan app, from Days 2 to 8):
- **Fix 1, simpler sign-up (F1):** let people type an email instead of forcing Google sign-in, show the app's value before asking for permissions, and shorten the first form.
- **Fix 2, help at the KYC/PAN step (F2):** explain why PAN and documents are needed and let people save and come back. (KYC = "know your customer", the identity check the law requires before a loan. PAN = the tax ID card number.)
- **Fix 3, a reason when someone is rejected (F3):** tell rejected applicants why, and what they can do next.

**Answer in one line:** build Fix 1 first. It wins on RICE in about 94% of simulation runs, and it stays first unless it turns out to take more than about 7 person-weeks of work (my guess is 3).

---

## Part 1. RICE: ranking the fixes

### What RICE is, in plain English
RICE is a simple scoring rule product teams use to decide what to build first when there are more ideas than people. Each idea gets four numbers:

| Letter | Means | Question it answers | How I measured it here |
|---|---|---|---|
| **R** Reach | how many people it touches | How many users a month see the screen we are changing? | From the sizing step funnel, per 1 lakh sign-up starts a month |
| **I** Impact | how much it helps each of them | How much extra money a year does each reached user bring? | the sizing step rupee value divided by reach |
| **C** Confidence | how sure we are | Will the fix really work as sized? | A judgement, 0 to 100%, with reasons below |
| **E** Effort | how much work | How many person-weeks to build and ship? | A stated guess, with a range |

**Score = Reach x Impact x Confidence / Effort.** Higher is better. It is "value you can count on, per week of work".

One change from the textbook: normally Impact is a rough 0.25 to 3 scale ("small" to "massive"). Because the sizing step already worked out rupees, I use rupees instead, so Reach x Impact is simply the sizing step rupee value. That removes one guess.

### Worked example: Fix 1
- **Reach:** every new user sees the sign-up screen, so 1,00,000 people a month (per 1 lakh starts).
- **Impact:** about ₹9.4 extra a year per user reached. Check: 1,00,000 x 12 months x ₹9.4 = ₹1.13 crore, the sizing step median.
- **Confidence:** 50%.
- **Effort:** 3 person-weeks (one person working 3 weeks, or three people for 1 week).
- **Score:** ₹113 lakh x 0.5 / 3 = **18.9** (₹ lakh a year, confidence-adjusted, per person-week).

### The scores (middle values)
| Fix | Reach (users a month) | Impact (₹ a year per user reached) | Value (₹ Cr a year, median) | Confidence | Effort (person-weeks) | **RICE score** | Rank |
|---|---|---|---|---|---|---|---|
| Fix 1 simpler sign-up | 1,00,000 | 9.4 | 1.13 | 50% | 3 | **18.9** | 1 |
| Fix 2 KYC/PAN help | 66,000 | 10.8 | 0.86 | 40% | 4 | **8.6** | 2 |
| Fix 3 reason on rejection | 33,000 | 23.1 | 0.91 | 30% | 8 | **3.4** | 3 |

Reading it: Fix 3 helps each person it reaches the most (₹23 each), but it reaches the fewest people, is the least certain and takes the most work. Fix 1 touches everyone and is cheap to build.

### Why these confidence numbers
All three lifts are my assumptions (the sizing step), so no fix gets above 60%. The differences come from how strong the evidence is and how many guesses are stacked:
- **Fix 1, 50% (range 40 to 60%).** The problem was seen directly in the walkthroughs: forced Google email at Kissht and Moneyview, the OneCard sign-up was abandoned at the email step, and permission pop-ups came before any value at 4 of 6 apps. The value depends on one guess (the lift).
- **Fix 2, 40% (30 to 50%).** Seen at 2 apps (PAN asked straight after OTP at PowerUp and KreditBee). The smallest complaint share (about 3%, range 2 to 5%). KYC is required by law, so help text cannot remove the step; save-and-return only helps if people come back.
- **Fix 3, 30% (20 to 40%).** The problem is real: "decision without a reason" is the second most common issue in the 260 human labels. But the money rests on two stacked guesses (how many rejected people later get a loan, and how much riskier they are). the statistics step found no clear link to 1-star ratings. Telling exact reasons could also help people game the credit model.

### Why these effort numbers (cannot be verified: no engineering team was asked)
- **Fix 1, 3 person-weeks (2 to 5).** Mostly screens: a typed-email field with a one-time code to check it, and moving the permission pop-ups later. Most apps already send SMS codes, so an email code is a small addition.
- **Fix 2, 4 (3 to 7).** Explainer screens, plus saving half-finished KYC on the server and sending reminders.
- **Fix 3, 8 (5 to 12).** The risk team has to turn model decisions into plain reasons, legal must approve the wording, every reason needs its own next-step screen, and "try again in N days" needs logic.

### Sensitivity check: does the winner change if my guesses are wrong?
I re-ran the score 20,000 times, drawing the rupee value (the sizing step simulation), confidence and effort from their ranges each time, and counted how often each fix came first (`outputs/rice_sensitivity.csv`).

| Scenario | Fix 1 first | Fix 2 first | Fix 3 first |
|---|---|---|---|
| Full RICE, everything uncertain | **94%** | 6% | 0.2% |
| Ignore my confidence numbers (same for all) | 87% | 12% | 1% |
| Ignore my effort numbers (same for all) | 80% | 14% | 6% |
| Rupees only (the sizing step) | 55% | 19% | 26% |
| Fix 1 at its worst effort (5), Fix 3 at its best (5) | 70% | 27% | 4% |
| Flip confidence against Fix 1 (30%, others 50%) | 54% | 40% | 6% |

- **Fix 1 stays first in every scenario**, even when I remove each of my judgement calls or turn them against it.
- **Break-even:** at median rupees, Fix 1 stays ahead of Fix 2 until it takes about **7 person-weeks**, more than double my guess. So the one thing to check with an engineer is "can Fix 1 ship in under about 7 person-weeks?"
- **Effort does most of the work in this ranking.** On rupees alone the three are close (Fix 1 first only 55% of the time). That's an honest weakness: effort is a guess.

### One thing RICE does not capture: Fix 3 may be required anyway
RBI rules for **banks and all-India financial institutions** require lenders to tell applicants in writing the main reasons their loan was rejected ([RBI 2007 circular](https://www.rbi.org.in/scripts/NotificationUser.aspx?Id=3315); carried into the [2025 directions for AIFIs](https://rbi.org.in/Scripts/BS_ViewMasDirections.aspx?id=12968)). Most loan apps lend through NBFCs (non-bank lenders). **I could not confirm whether the same rule applies to NBFCs in the final current text**, so this is unverified. If it does apply, Fix 3 is a compliance task, not a choice, and should be scheduled regardless of its score.

**Recommended order:** Fix 1 now; check the Fix 3 compliance question with the lender's legal team in parallel; Fix 2's cheap part (a one-line "why we need your PAN" note) can ride along with Fix 1.

---

## Part 2. Product spec (PRD) for Fix 1: simpler sign-up

A **PRD** (product requirements document) is the one page a product manager writes so that design, engineering and business agree on what is being built, why, and how success is measured, before anyone writes code.

### 1. Problem
New users of digital loan apps leave before they finish creating an account. In my walkthroughs of 6 Indian fintech apps:
- 2 of the 3 lending apps (Kissht, Moneyview) forced a Google account for email, with no option to type one.
- The OneCard sign-up was abandoned at the email step.
- 4 of 6 apps showed two permission pop-ups (notifications, app tracking) before showing anything about the product.

In app reviews, sign-up form problems are about 4% of complaints (range 2 to 7%, label-error-corrected). Reviews show the problem exists; they don't show how many users it stops.

### 2. Who it's for
A first-time borrower on a phone who wants to see if they can get a loan. Likely cases (assumed, not checked with users, because no interviews were done): no Google account on the phone, a shared or work phone, or not wanting to link a personal Gmail to a loan app.

### 3. Goal and non-goals
- **Goal:** more new users finish sign-up, without bringing in riskier borrowers.
- **Not in scope:** the KYC/PAN step (Fix 2), rejection messages (Fix 3), the credit model, and marketing.

### 4. What we build
| # | Requirement | Done when (acceptance) |
|---|---|---|
| R1 | Email can be **typed** or chosen with one-tap Google sign-in; both are shown | A user with no Google account can finish sign-up |
| R2 | A typed email is checked with a **6-digit code**, with "resend" after 30 seconds and a "change email" link | Wrong or fake emails can't finish; delivery rate is tracked |
| R3 | **Permission pop-ups move later**: notifications are asked for when the user first sees their loan offer, with one line on why ("We'll tell you when your money is sent") | No system pop-up appears before the first screen that shows the product |
| R4 | The first form asks only what's needed to show an **indicative offer** (name, date of birth, pincode, income range); other fields move to later | First form has 5 or fewer fields (walkthroughs counted 6 at Kissht and 9 at Moneyview, including 4 consent tick boxes) |
| R5 | Progress is saved: a user who leaves returns to the same step | Re-opening the app does not restart sign-up |

**Phasing:** R1 to R3 first (small, mostly screens). R4 and R5 next, because they touch the risk team's data needs.

### 5. Metrics tree
A **metrics tree** links the one number we want to move to the smaller numbers that drive it, and to the "guardrail" numbers that must not get worse.

```
Business result: extra loans a year x profit per loan (the sizing step: Rs 0.5 to 2.2 Cr per lakh starts a month)
 └── Loans per 1,000 sign-up starts
      ├── PRIMARY METRIC: sign-up completion rate  (finished account / started sign-up, new users)
      │    ├── email step: share who pass it (typed vs Google)
      │    ├── permission step: share still in the app after the pop-ups
      │    └── first form: completion rate and median time on form
      ├── KYC completion rate      (should not fall: check we're not just moving the drop-off)
      ├── approval rate            (watch: falls if we bring in weaker applicants)
      └── disbursal rate           (approved users who take the money)

GUARDRAILS (must not get worse beyond a set limit):
  - early default: first-EMI bounce rate and 30-day overdue rate on new loans
  - fraud: duplicate or fake accounts, share of emails that bounce
  - notification opt-in rate (moving the pop-up later could lower or raise it)
  - app crashes and support tickets about sign-up
```
Default rate is the most important guardrail: a fix that lets more people in can let more risky people in.

### 6. How we'll know it worked
An **A/B test**: half of new installs get the new sign-up, half the old one, chosen at random, and we compare sign-up completion. Full design (sample size, how long, checks) is in `outputs/experiment_design.md`. **Designed, not run.** The A/B test is also how we learn the real lift, the biggest unknown in the rupee sizing.

### 7. Risks and how to handle them
| Risk | Why it matters | Mitigation |
|---|---|---|
| Apps may force Google sign-in on purpose (verified email, fewer typos, fraud signals) | Removing it could raise fraud | Keep Google as the one-tap option; check typed emails with a code; watch the fraud guardrail |
| Fewer people allow notifications | Loses a reminder channel | Ask at the moment of value with a reason; measure opt-in as a guardrail |
| Drop-off just moves to KYC | No extra loans | Primary result is judged on loans per 1,000 starts, not sign-up alone |
| Shorter first form gives the risk model less data | Worse early decisions | Agree the minimum fields with the risk team before R4 |

### 8. Open questions (cannot be verified from outside the company)
- Each app's real sign-up starts and step-by-step drop-off (not public).
- Why each app forces Google sign-in (product choice, fraud, or vendor default).
- Engineering effort (my 2 to 5 person-week guess has not been checked with an engineer).
- Whether RBI's digital lending rules limit when permissions can be asked; I believe asking later and with a reason fits them, but have not checked the current text.
