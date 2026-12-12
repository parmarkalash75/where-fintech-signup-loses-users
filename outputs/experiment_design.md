# A/B test design for Fix 1 (simpler sign-up)

**Designed, not run.** Built 8 Dec 2026. Numbers come from `src/experiment.py` (run from the repo root: `python3 src/experiment.py`, standard Python only, under a second). Outputs: `outputs/experiment_sample_size.csv`, `outputs/experiment_guardrails.csv`, `outputs/experiment_srm_example.csv`. Wireframe: `outputs/wireframe_fix1.svg`. No review text is used anywhere.

**Fix 1, simpler sign-up** (from `outputs/prd.md`): let people type an email instead of forcing Google sign-in, show the product before asking for permissions, and shorten the first form.

**Answer in one paragraph:** split new users 50/50 between the old and new sign-up, and compare the share who finish sign-up. For an app with 1 lakh sign-up starts a month, about 21,000 people per group (2 weeks of traffic) is enough to catch a lift as small as 2% (65% becoming 66.3%), the bottom of the sizing step range. I'd run it for 4 weeks anyway, so the default-rate check has enough loans, and read that check about 6 weeks later when first EMIs fall due. A seed startup with 10,000 starts a month can only reliably catch a 5% lift (3 weeks), and **cannot measure default rate inside the test at all**: it has to rely on faster warning signs and a small group kept on the old flow after launch.

---

## Part 1. The words, in plain English

Each term is used later; here is what it means, with a small example.

| Term | Plain English | Tiny example |
|---|---|---|
| **A/B test** | Show two versions to two randomly chosen groups at the same time and compare one number. Random choice means the only systematic difference between the groups is the version they saw. | 10,000 new users: 5,000 see the old sign-up (group A, the **control**), 5,000 see the new one (group B, the **treatment**). |
| **Hypothesis** | The claim you're testing, written so the data can prove it wrong. | "Letting people type an email raises sign-up completion." |
| **Unit of randomisation** | Who or what gets assigned to A or B. | One phone's app install. The same person always sees the same version. |
| **Primary metric** | The one number that decides "did it work?". Picked before the test so you can't shop for a good-looking number afterwards. | Sign-up completion rate = people who finished sign-up / people who started it. |
| **Baseline** | The primary metric today, in the old flow. | Assumed 65% (range 55 to 80%, the sizing step). **Not verified:** apps don't publish it. |
| **Lift** | How much better B is than A. **Relative** lift is a percentage of the baseline; **absolute** lift is in percentage points. | 65% to 68.25% is a 5% relative lift, or 3.25 points absolute. |
| **Noise / random chance** | Even with two identical versions, two random groups never score exactly the same. | Flip a coin 100 times twice: you might get 48 heads, then 53. |
| **Significance level (alpha)** | How often you accept a false alarm: declaring a winner when there's really no difference. Set at 5%. | If B were truly no better, 1 test in 20 would still look like a "win" by chance. |
| **p-value** | If there were truly no difference, how likely is a gap at least this big? Small p-value means "hard to explain by chance". Below 0.05 counts as significant here. | p = 0.01: a gap this big would happen by luck only 1 time in 100. |
| **Power** | The chance the test catches a real lift of the planned size. Set at 80%. | If the true lift is 2%, a test with 80% power declares it 8 times out of 10; 2 times in 10 it misses it. |
| **MDE (minimum detectable effect)** | The smallest lift the test is built to catch with 80% power. Smaller MDE needs many more people. | MDE 5% needs about 3,300 people per group; MDE 2% needs about 21,000. |
| **Sample size** | How many people each group needs to hit the chosen alpha, power and MDE. | See Part 3. |
| **Confidence interval (CI)** | The range the true lift probably sits in (95% CI: right 95 times in 100). More honest than one number. | "Lift +3.1 points, 95% CI +1.8 to +4.4." |
| **Guardrail metric** | A number that must **not** get worse beyond a set limit, even if the primary metric improves. | First-EMI bounce rate must not rise more than 2 points. |
| **Non-inferiority test** | A test that asks "is B not worse by more than X?" rather than "is B better?". Used for guardrails. | "New flow's bounce rate is no more than 2 points above the old one's." |
| **SRM (sample ratio mismatch)** | The groups came out a different size than planned. A sign the split is broken, so results can't be trusted. | Planned 50/50, got 20,350 vs 19,650 (Part 6). |
| **Peeking** | Checking results every day and stopping as soon as it looks good. It inflates false alarms well above 5%. | Look 10 times and the false-alarm rate can roughly triple to about 15 to 20%. |
| **Holdout** | A small group kept on the old version after launch, so slow effects (like defaults) can still be compared. | After launch, 10% of new users stay on the old sign-up for 3 months. |

---

## Part 2. The design

| Item | Choice | Why |
|---|---|---|
| **Hypothesis** | Offering a typed email (with Google as a one-tap option), moving permission pop-ups to after the user sees their loan offer, and cutting the first form to 5 or fewer fields will raise sign-up completion among new users, without raising early defaults. | Each part targets a problem seen in the walkthrough step walkthroughs (PRD section 1). |
| **Who is in the test** | New installs only, counted the first time they open the sign-up screen. Existing users never see either version. | People who install but never open sign-up can't be affected, so counting them would only add noise. |
| **Unit** | The app install (device ID), assigned once and kept. | A user who leaves and comes back must see the same version, or the comparison blurs. |
| **Split** | 50/50. Start at 5% of new users for 2 days to catch crashes (a **ramp**), then go to 50/50. Ramp-days are not counted in the results. | 50/50 gives the most power for a given number of people. |
| **Versions** | A = today's flow. B = the full Fix 1 bundle (R1 to R3 of the PRD: typed email with a 6-digit email code, permission pop-ups later, shorter form). | Testing the bundle needs the fewest people. The step-level funnel (below) shows which part did the work. Testing each part in its own group would split traffic several ways and need several times the people. |
| **Primary metric** | Sign-up completion within 7 days of first opening sign-up. | 7 days gives people who leave and come back a fair chance, and both groups get the same window. |
| **Secondary metrics** (explain the result, don't decide it) | Pass rate at each step (email, permissions, form); median time to finish; KYC completion; **loans per sign-up start**. | A fix that just moves the drop-off to KYC adds no loans. |
| **Guardrails** | See Part 4. | |
| **Alpha, power** | 5% two-sided for the primary; 80% power. | Industry-standard defaults. Two-sided means we'd also notice if B made things worse. |

---

## Part 3. How many people, and for how long

### The formula, and one worked example
For comparing two percentages, the people needed **in each group** is:

```
n = (z_alpha + z_power)^2 x [ p1 x (1 - p1) + p2 x (1 - p2) ] / (p2 - p1)^2
```

- `p1` = baseline (65%), `p2` = baseline with the lift (68.25% for a 5% lift).
- `z_alpha` = 1.96 (for 5% two-sided) and `z_power` = 0.84 (for 80% power). These are fixed numbers from the normal "bell curve"; together (1.96 + 0.84)^2 = 7.85.
- `p x (1 - p)` measures how noisy a yes/no outcome is. It's biggest at 50%.
- `(p2 - p1)^2` is the gap squared. **Halve the gap and you need four times the people.**

Worked example, 5% relative lift on a 65% baseline:
- Gap = 68.25% - 65% = 3.25 points, squared = 0.00106
- Noise = 0.65 x 0.35 + 0.6825 x 0.3175 = 0.2275 + 0.2167 = 0.444
- n = 7.85 x 0.444 / 0.00106 = **about 3,300 per group** (the script gives 3,301), 6,600 in total.

### The results (base case 65%)
| Lift we want to catch (MDE) | 65% becomes | People per group | 1 lakh starts a month | 10,000 starts a month (seed startup) |
|---|---|---|---|---|
| 2% (the sizing step low) | 66.3% | 20,943 | 13 days of traffic | 127 days (about 4 months) |
| 5% (the sizing step base) | 68.25% | 3,301 | 2 days | 20 days |
| 10% (the sizing step high) | 71.5% | 802 | half a day | 5 days |

The baseline matters too (`outputs/experiment_sample_size.csv` has all 18 cases). For a 2% lift: 32,030 per group if the baseline is 55%, 9,509 if it's 80%. A lower baseline needs more people, because the same relative lift is a smaller gap in points and the outcome is noisier.

### Duration rules
- **Whole weeks, at least 2.** Sign-up behaviour differs on weekdays and weekends, and at month-end (salary day) for loan apps. A test that ends on a Wednesday over-weights some days.
- **Decide the end date before starting, and read the primary result once, at the end.** No peeking.
- Results must not be read before every user has had their full 7-day window. So add 7 days after the last person joins.

### What I'd plan
| | Large app (1 lakh starts a month) | Seed startup (10,000 starts a month) |
|---|---|---|
| MDE for the primary metric | **2%** relative (1.3 points) | **5%** relative (3.25 points) |
| Why | Covers the whole the sizing step range (2 to 10%), and traffic is cheap | 2% would take about 4 months. If the true lift is only 2%, that's worth about ₹4 lakh a year at this size (the sizing step median, scaled), so missing it is an acceptable cost |
| People joining the test | 4 weeks (about 92,000 people, 46,000 per group). 2 weeks is enough for the primary; the extra 2 weeks are for the default guardrail | 3 weeks (about 7,000 people) |
| Primary read | the earlier step (4 weeks + 7-day window) | the earlier step |
| Default guardrail read | About 6 weeks after that, when first EMIs are due | Not possible inside the test (Part 4) |

With 46,000 per group, the large app can actually catch a lift of about 1.4% (65% to 65.9%) (power calculations run backwards: a bigger sample means a smaller MDE).

### Why loans per start is a secondary, not the primary
The real goal is more loans, but only about 7% of sign-up starts become a loan (65% x 65% x 22% x 75%, the sizing step base). Rarer outcomes need far more people: catching a 5% rise in loans per start needs **85,723 per group**, about 2 months of a large app's full traffic, and over 4 years for a seed startup. So sign-up completion is the decision number, and loans per start is checked for direction (it should not go down).

### What a 1% lift is worth
Using the sizing step medians (92,000 loans a year per lakh starts a month, ₹2,300 contribution per loan), each **1% relative lift in sign-up completion is worth about ₹21 lakh a year** per lakh starts a month, if the extra sign-ups go on to borrow at the usual rate. Corners of the sizing step ranges give ₹9 to 44 lakh. That's an assumption stacked on assumptions; the test measures the first link (sign-up) directly.

---

## Part 4. Guardrails: what must not get worse

| Guardrail | Limit (B may not be worse than A by more than) | How fast it can be read | Notes |
|---|---|---|---|
| **Early default:** first-EMI bounce rate on loans from test users | 2 points (e.g. 10% to 12%) | Slow: about 6 weeks after the last loan | The most important one. See below |
| Approval rate | 2 points | Fast (days) | An early warning: if the credit model approves fewer B users, B is bringing in weaker applicants |
| Credit-score mix of applicants (share below the lender's usual cut-off) | 3 points | Fast | Another early warning for risk |
| Fake or duplicate accounts; share of typed emails that bounce | 1 point | Fast | Typed email is easier to fake than Google sign-in (PRD risk 1) |
| Notification opt-in rate | 5 points | Fast | The pop-up moves later; could go either way |
| App crash rate on sign-up screens; sign-up support tickets | Any significant rise | Fast | Checked daily during the ramp |

The limits are my judgement, not verified with any lender's risk team.

### Worked example: how many loans the default guardrail needs
Assume a 10% first-EMI bounce rate (**an assumption, not verified**; the closest public number is Kissht's credit cost of 6.8 to 9% of loans a year, a different measure). We want to show B is not worse by more than 2 points, with a one-sided 5% test and 80% power:

```
loans per group = (1.645 + 0.84)^2 x 2 x 0.10 x 0.90 / 0.02^2 = 6.18 x 0.18 / 0.0004 = about 2,780
```
At 7% of starts becoming loans, that's about **40,000 sign-up starts per group**: 0.8 months of a large app's traffic, but **8 months** for a seed startup (other cases in `outputs/experiment_guardrails.csv`: 3 to 11 months). Then add about 1.5 months for first EMIs to fall due.

### The honest catch: the test can't see the break-even
How much riskier can the new users be before Fix 1 loses money? With the sizing step base inputs and a 5% lift:
- The fix adds about 4,600 loans a year, worth about **₹1.06 crore** (per lakh starts a month).
- Each extra point of default chance costs about ₹166 per loan (₹30,000 ticket x 85% lost x 65% still owed x 1%).
- The **extra** borrowers could default up to about **14 points more** than usual (for example 22% instead of 8%) before the fix breaks even. Spread across everyone in group B, that's only a **0.7-point** rise in the average.

A 0.7-point rise is far too small for any test of this size to see (it would need hundreds of thousands of loans). So the 2-point guardrail catches a **disaster** (say, a wave of fraud), not a slow profit leak. Two things carry the rest:
1. **The credit model still decides who gets a loan.** Fix 1 changes who finishes sign-up, not who is approved. The approval-rate and score-mix guardrails show quickly whether B's applicants look different.
2. **A holdout after launch:** keep 10% of new users on the old flow for 3 months and compare 30-day overdue rates as loans mature.

For a seed startup, these two are the only default protection. That's a real limit of the design, stated up front.

---

## Part 5. Analysis plan (written before the test starts)

1. **Check the split first (SRM, Part 6).** If it fails, stop and fix the bug; don't read results.
2. **Primary result:** sign-up completion in A and B, the absolute difference with a 95% CI, the relative lift, and a two-proportion z-test p-value. Everyone assigned is counted in their group even if they hit an error (**intention-to-treat**), so a broken version can't look good by dropping its failures.
3. **Guardrails:** for each, a one-sided non-inferiority check against its limit.
4. **Secondary metrics:** reported with CIs but not used to decide. Because there are several, a "significant" one could be chance; I'd adjust with the **Holm method** (a standard correction that tightens the bar when you test several numbers) before calling any of them real.
5. **Segments, chosen now, not after looking:** phones with no Google account signed in (if the app can log this), phone price tier (proxy: Android version), city tier, and acquisition channel. Segments are for learning, not for rescuing a failed test: a "win" in one segment out of many is often luck.
6. **Rupee read-out:** put the measured lift and its CI back into the sizing step model to replace the assumed +2 to 10%. This is the main reason the test is worth running: it turns the biggest unknown in the sizing step into a measured number.

### Decision rules
| Result | Decision |
|---|---|
| Primary significantly up, all fast guardrails within limits | Roll out to 90%, keep a 10% holdout for 3 months for defaults |
| Primary up, a fast guardrail breached (e.g. approval rate down 3 points) | Don't ship. Look at which part (email, pop-up, form) caused it using the step funnel; re-test the safe parts |
| Primary flat (CI includes zero), guardrails fine | Fix 1 doesn't move sign-up by more than the MDE. Ship only parts with other benefits (e.g. typed email for users without Google) and move to Fix 2 |
| Primary down | Don't ship |
| SRM fails | Results invalid; fix assignment and re-run |
| Later: holdout shows 30-day overdue more than 2 points higher in the new flow | Roll back or tighten the credit cut-off for the affected users |

---

## Part 6. SRM check, worked example

The split was meant to be 50/50, and 40,000 people joined. Group A got 20,350 and B got 19,650. Is a 700-person gap just chance?

```
expected in each group = 20,000
chi-square = (20,350 - 20,000)^2 / 20,000 + (19,650 - 20,000)^2 / 20,000
           = 6.125 + 6.125 = 12.25
p-value    = 0.0005 (chi-square with 1 degree of freedom)
```
A p-value that small means a gap like this would happen by chance about 1 time in 2,000. The usual alarm line for SRM is p below 0.001, so **this test fails the check**. Typical causes: the new version crashes for some phones before they're logged, a bot filter treats the groups differently, or users who reinstall get reassigned. Run the check daily during the test; it's cheap.

A related habit: run an **A/A test** first (both groups get the old flow) for a few days. If it shows a "significant" difference or an SRM, the measurement pipeline is broken.

---

## Part 7. Things that could still go wrong (and what's done about each)

| Problem | What it would do | Handling |
|---|---|---|
| Novelty effect (people react to anything new) | Inflate the early lift | Mostly not an issue: new users haven't seen the old flow. Compare week 1 vs later weeks anyway |
| A big marketing push mid-test | Changes who arrives | Both groups get the same mix, because assignment is random; note it in the read-out |
| The email code doesn't arrive (bad delivery) | Makes B look worse for the wrong reason | Track email delivery rate; fix before the test, during the ramp |
| Users reinstall and get the other version | Blurs the groups | Assign by device ID; log reassignments; exclude if over 1% |
| Fix 1 conflicts with RBI digital lending rules on permissions | Legal risk | **Not verified.** Check with legal before the test (PRD open question) |

## Part 8. What can't be verified
- The real baseline sign-up rate, traffic and step drop-off of any app (not public). Every sample size moves with the baseline: 9,500 to 32,000 per group for a 2% lift.
- The first-EMI bounce rate (I assumed 8 to 15%).
- The guardrail limits (my judgement; a risk team would set them).
- Whether the bundled change could be shipped as specified (no engineer asked).
