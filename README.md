# Where Fintech Sign-Up Loses Users

**Why do users drop off in Indian fintech sign-up?**

A product case study (December 2026) by Kalash Singh Parmar on six Indian fintech apps: Kissht, KreditBee, Moneyview (lending), PowerUp Money, Groww (investing) and OneCard (credit card).

**Start here:**
- One-page case study: [outputs/case_study.pdf](outputs/case_study.pdf)
- Two-page founder memo: [outputs/memo.pdf](outputs/memo.pdf)
- One-page visual summary: [outputs/dashboard/index.html](outputs/dashboard/index.html) (open in a browser)

## The answer in four lines
1. **About a third of complaints are about getting in:** 37% of 2,473 complaints (likely range 31–43%), 25% without OneCard.
2. **The wall is technical, not paperwork:** "the app won't open" (15%) is far bigger than KYC trouble (3%). Inside the funnel, about 58% of issues are failures such as an OTP that never arrives.
3. **The first fix to build is a simpler sign-up** (type an email instead of forced Google sign-in, ask for permissions later, a shorter first form): worth ₹0.5–2.2 crore a year per 1 lakh monthly sign-up starts for a lender, and first by RICE in 94% of simulated runs.
4. **How to prove it:** an A/B test, designed but not run: 20,943 users per group to detect a 2% lift, with a guardrail on first-EMI bounces.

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

## Limits
- Reviews come from unhappy users who chose to post: they show where pain sits, not drop-off rates.
- AI tags agree moderately with my labels (kappa 0.51, range 0.43–0.60). One human labeller and no user interviews.
- Baseline sign-up rate, traffic, lift and effort are assumptions: no app publishes them.

## Privacy
Raw review text and my walkthrough screenshots are never committed or published. The repository holds only tags, counts, code and paraphrased examples. Walkthroughs stopped before KYC or any credit check.
