# Where Fintech Sign-Up Loses Users

**Why do users drop off in Indian fintech sign-up?**

A product case study (December 2026) by Kalash Singh Parmar on six Indian fintech apps: Kissht, KreditBee, Moneyview (lending), PowerUp Money, Groww (investing) and OneCard (credit card).

**Start here:**
- One-page case study: [outputs/case_study.pdf](outputs/case_study.pdf)
- Two-page founder memo: [outputs/memo.pdf](outputs/memo.pdf)
- One-page visual summary: [open the dashboard](https://parmarkalash75.github.io/where-fintech-signup-loses-users/outputs/dashboard/) (source: [outputs/dashboard/index.html](outputs/dashboard/index.html))

## The answer in four lines
1. **About a third of complaints are about getting in:** 37% of 2,473 complaints (likely range 31–43%), 25% without OneCard.
2. **The wall is technical, not paperwork:** "the app won't open" (15%) is far bigger than KYC trouble (3%). Inside the funnel, about 58% of issues are failures such as an OTP that never arrives (rough: from AI tags before error correction).
3. **The first fix to build is a simpler sign-up** (type an email instead of forced Google sign-in, ask for permissions later, a shorter first form): worth ₹0.5–2.2 crore a year per 1 lakh monthly sign-up starts for a lender, and first by RICE in 94% of simulated runs.
4. **How to prove it:** an A/B test, designed but not run: 20,943 users per group to detect a 2% lift, with a guardrail on first-EMI bounces.

**What "getting in" covers.** The 37% is every stage before a user is actively using the product: the app won't install or open (15%), returning-user login (5%), eligibility or rejection (5%), bank mandate or payout (5%), sign-up OTP (4%) and KYC (3%). Only OTP and KYC are certainly first-time sign-up. Won't-open and login include existing users, and reviews rarely say whether the writer was new, so I don't split the 37% into new and existing users.

All rupee figures are ranges from stated assumptions ([docs/assumptions.md](docs/assumptions.md)). Shares are corrected for tagging error using 260 reviews I labelled blind.

## Methods and skills
- **Models:** NMF topic model (TF-IDF + NMF), classifier (TF-IDF + logistic regression), LLM labelling
- **Statistical measures:** Cohen's kappa, precision / recall / F1, confusion matrix, confidence intervals (Wilson, bootstrap)
- **Statistical tests:** chi-square with Cramér's V, logistic regression (odds ratios), two-proportion z-test with a placebo check
- **Validation:** 5-fold cross-validation, blind hold-out (260 human labels), majority vote across 3 AI labellers, label-error correction
- **Impact sizing:** ₹ driver tree, Monte Carlo (20,000 draws, P10–P90), tornado sensitivity, inputs from public lender filings
- **Experiment design:** A/B test with power, MDE, sample size, guardrails, SRM check and a holdout
- **Product frameworks:** funnel, codebook (stage × issue), sign-up walkthroughs and friction index, RICE with sensitivity, PRD and metrics tree

## What's where
| Step | Files |
|---|---|
| Reviews and cleaning | src/scrape_reviews.py, src/clean.py, docs/app_list.md |
| Sign-up walkthroughs | walkthroughs/log.csv, walkthroughs/guide.md |
| Themes and codebook | src/topics.py, docs/codebook.md |
| Labelling and validation | src/classify.py, docs/validation.md, docs/gold_validation.md |
| Statistics | src/stats.py, docs/stats.md |
| Rupee sizing | src/sizing.py, docs/assumptions.md |
| Prioritisation and PRD | src/rice.py, outputs/prd.md |
| A/B test design | src/experiment.py, outputs/experiment_design.md, outputs/wireframe_fix1.svg |
| Dashboard, memo, case study | outputs/dashboard/, outputs/memo.pdf, outputs/case_study.pdf (built by src/make_case_study.py) |

## Deliverables
| For | File |
|---|---|
| A one-page read | [outputs/case_study.pdf](outputs/case_study.pdf) |
| A founder or hiring manager | [outputs/memo.pdf](outputs/memo.pdf) (two pages) |
| A visual summary | [the dashboard](https://parmarkalash75.github.io/where-fintech-signup-loses-users/outputs/dashboard/) ([source](outputs/dashboard/index.html)) |
| A product team | [outputs/prd.md](outputs/prd.md), [outputs/wireframe_fix1.svg](outputs/wireframe_fix1.svg) |
| An analyst running the test | [outputs/experiment_design.md](outputs/experiment_design.md) |
| Anyone checking the method | [docs/decision_log.md](docs/decision_log.md), [docs/gold_validation.md](docs/gold_validation.md), [docs/assumptions.md](docs/assumptions.md) |

## How to re-run it
```
pip install -r requirements.txt
```
Everything after labelling runs from the tags in this repository (no review text needed), from the repo root:
```
python3 src/final_labels.py     # final tags and stage shares
python3 src/validate.py         # AI vs the voted labels
python3 src/gold_eval.py        # AI vs my 260 blind labels, error-corrected shares
python3 src/gold_eval_E.py      # same check for the second AI labeller
python3 src/friction.py         # walkthrough friction index
python3 src/sizing.py           # rupee sizing, Monte Carlo, tornado
python3 src/rice.py             # RICE and sensitivity
python3 src/experiment.py       # A/B sample size and guardrails
python3 src/make_case_study.py  # rebuilds outputs/case_study.html
```
The earlier steps (`scrape_reviews.py`, `clean.py`, `topics.py`, `classify.py`, `stats.py` and the labelling scripts) need the raw review text, which is never committed. Re-scraping with `src/scrape_reviews.py` gives a fresh sample, so counts will differ a little.

## How much to trust the labels
An LLM tagged all 2,473 complaints. Against 180 reviews I labelled blind (an unbiased sample), it agreed at Cohen's kappa 0.51 (0.43–0.60): moderate. AI labellers agreed with each other at 0.87, but that shows consistency, not accuracy, so I quote 0.51. Rather than trust the tags, I measured how often the AI's label differs from mine and carried that error into every share (1,000 bootstrap rounds), which is why every number is a range.

| Finding | Holds with label error? | Why |
|---|---|---|
| About a third of complaints are about getting in | Yes, as "about a third" | 31–43% across rounds; the precise 37% is not the claim |
| Won't-open is bigger than KYC | Yes | 11–19% vs 2–5%: the ranges don't overlap |
| Apps differ in where users get stuck | Yes | p < 0.001 in 100% of rounds (Cramér's V 0.13–0.18) |
| Eligibility is the biggest wall for new users | No, dropped | new-vs-existing tag agrees with me at only kappa 0.31 |

Full detail: [docs/gold_validation.md](docs/gold_validation.md).

## Limits
- Reviews come from unhappy users who chose to post: they show where pain sits, not drop-off rates.
- AI tags agree moderately with my labels (kappa 0.51, range 0.43–0.60). One human labeller and no user interviews.
- Baseline sign-up rate, traffic, lift and effort are assumptions: no app publishes them.
- OneCard is 61% of complaints, so pooled shares lean towards it. Shares without OneCard are reported alongside.
- Reviews are from Android (Play Store), but five of six walkthroughs were on iOS, which never shows SMS or call-log permission asks. Permission friction is under-counted.

## Privacy
Raw review text and my walkthrough screenshots are never committed or published. The repository holds only tags, counts, code and paraphrased examples. Tag files keep each review's Play Store ID so results can be traced, but no text, names or user details. Walkthroughs stopped before KYC or any credit check.

## Licence
Code and the author's own text and charts: MIT (see `LICENSE`). Play Store review text is not included.
