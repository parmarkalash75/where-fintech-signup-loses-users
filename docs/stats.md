# Statistics on the complaint tags

> **Updated after the 260-label human audit (8 Dec 2026):** these figures are superseded by the label-error-corrected versions in `docs/gold_validation.md` (260 human labels). Main changes: funnel share 46% → 37% (31-43%); Cramer's V 0.25 → 0.16; the new-user eligibility claim is dropped.

Script: `src/stats.py` (pandas, numpy, matplotlib; about 4 s on the Mac; no scipy, so the chi-square and normal p-values use small helpers checked against textbook values: chi2 3.84 on 1 df gives p = 0.050, 31.41 on 20 df gives 0.050).
Base: 2,473 complaint reviews (1-3 stars) with AI tags from `outputs/final_tags.csv`, plus all 15,097 ratings for the Kissht test. No review text is read or written.

**Reading rule from the validation step:** the AI tags match a 3-labeller vote well (kappa 0.87) but only moderately match my blind 60 (kappa 0.43). Every share below is a sampling interval only; label error widens it further. The all-app funnel share is reported as **roughly 30-50%**, not 46%.

## 1. Sign-up funnel share by app (Wilson 95%)
`outputs/stats_stage_by_app.csv`, figure `outputs/stats_funnel_by_app.png`

| App | Funnel (S1-S5) share | 95% Wilson | n |
|---|---|---|---|
| OneCard | 59% | 56-61% | 1,505 |
| KreditBee | 51% | 44-59% | 170 |
| Moneyview | 39% | 32-46% | 199 |
| Kissht | 29% | 21-39% | 89 |
| PowerUp | 20% | 15-26% | 230 |
| Groww | 6% | 4-9% | 280 |
| All 6 | 46% (sampling) / 30-50% (with label error) | 44-48% | 2,473 |
| All excl. OneCard | 26% | 23-29% | 968 |

Lending apps (KreditBee, Moneyview) sit well above the investing apps (PowerUp, Groww): their intervals do not overlap. OneCard's high share is mostly "app won't open" (S1) and login (S2b) from existing users, so it is not a new-user sign-up number.

## 2. Does the stage mix differ by app? Chi-square test of independence
`outputs/stats_chi_square.csv`, `outputs/stats_chi_square_residuals.csv`

Stages collapsed into 6 groups so expected counts stay large enough: S0 / S1 / S2 (a+b) / S3-S5 / S6 / S7-S8.

| Table | Chi-square | df | p | Cramer's V | Smallest expected count |
|---|---|---|---|---|---|
| All 6 apps | 762 | 25 | < 0.001 | 0.25 | 8.7 (all cells >= 5) |
| Excluding OneCard | 253 | 20 | < 0.001 | 0.26 | 2.3 (3 of 30 cells < 5; passes the usual 80% rule) |

- **Answer:** yes. Where users complain depends strongly on the app (Cramer's V 0.25 = a moderate effect), and it is not only OneCard driving it.
- **Which cells drive it** (adjusted residuals; beyond about +/-2 is notable): KreditBee (+10) and Moneyview (+6) are over-represented in KYC/eligibility/disbursal; OneCard in app-won't-open (+16) and OTP/login (+10); Groww (+13) and PowerUp (+8) in using-the-product. Without OneCard, PowerUp is over-represented in OTP/login (+5).
- **Caveat:** the test treats tags as exact. Label error adds noise, which usually blurs differences rather than creating them, so a p-value this small survives it. It cannot tell us *why* apps differ (product type, user base, review behaviour).

## 3. Does the issue type predict a 1-star review? Logistic regression
`outputs/stats_logit_one_star.csv`, `outputs/stats_logit_summary.csv`

Outcome: 1 star vs 2-3 stars, among 2,467 complaints (6 "uncertain" dropped). Predictors: issue type (baseline: technical failure) and app (baseline: OneCard), so each odds ratio compares issues *within the same app*.

- 86% of complaints are already 1-star, so there is little left to explain (McFadden R2 = 0.04, which is low).
- Issue types do add information beyond the app (likelihood-ratio test chi-square 25.5, df 8, p = 0.001), but mostly through one effect:
  - **Unwanted change (a bad update): odds ratio 0.53 (0.35-0.81).** Users annoyed by a redesign are more likely to give 2-3 stars than 1.
  - No support response 1.57 (0.99-2.48) and decision without a reason 1.54 (0.86-2.77) lean towards 1-star but their intervals include 1 (no effect), so they are **not** proven.
- Apps: Groww and PowerUp complaints are less often 1-star (odds ratio 0.39 each) than OneCard's.
- **Product reading:** the star rating barely separates complaint types, so "1-star share" is a weak metric for which issue hurts most. Use complaint counts by stage, not star ratings, to prioritise fixes.
- **Caveat:** label error in the issue tag pulls odds ratios towards 1, so true effects may be a little larger. This is association, not cause.

## 4. Kissht before vs after June 2026: two-proportion z-test
`outputs/stats_kissht_ztest.csv`, `outputs/stats_kissht_monthly.csv`, figure `outputs/stats_kissht_monthly.png`

All ratings (not only complaints), full months only: Jan-May 2026 (1,000 reviews) vs Jun-Nov 2026 (1,200).

| App | 1-star before | 1-star after | Change (95% CI) | p |
|---|---|---|---|---|
| **Kissht** | 6.9% | 1.5% | **-5.4 pts (-7.1 to -3.7)** | < 0.001 |
| PowerUp | 11.8% | 8.1% | -3.7 pts (-6.2 to -1.1) | 0.004 |
| Moneyview | 11.1% | 9.2% | -1.9 pts | 0.13 |
| Groww | 10.2% | 9.2% | -1.0 pts | 0.41 |
| KreditBee | 9.1% | 8.3% | -0.8 pts | 0.53 |
| OneCard | 58.7% | 61.7% | +3.0 pts | 0.15 |

- **The drop is real, not noise:** Kissht's 1-star share fell by about four-fifths, and 3 of the 5 other apps show no significant change over the same split (placebo check), so it is not a Play Store-wide shift. PowerUp also fell, by less.
- **But it was not the version 3.0 update.** Version 2.6 vs 3.0 looks significant (6.6% vs 1.7%, p < 0.001), but that comparison is confounded by time: the drop starts in **June, while everyone was still on 2.6.x** (June: 3 one-star in 200). In July, when both versions were live, 2.6 had 0 of 61 one-star and 3.0 had 1 of 70: no difference. The same build (2.6.4) had 6 one-star in 39 in May and 2 in 108 in June.
- **Most likely explanations (cannot be verified from public data):** a change in *who is asked to rate* (an in-app rating prompt shown only to happy users, e.g. right after a successful repayment), a server-side change in approvals or limits, or Play Store review moderation. The average rating jumped from about 4.7 to 4.9 in June, which fits a prompt change. Treat this as a measurement warning: **star ratings can move for reasons unrelated to the product**, which is one reason the A/B test (the A/B-design step) uses funnel conversion, not ratings, as its metric.

## What carries forward
- the sizing step sizing: funnel share 30-50%; lending apps' funnel complaints concentrate in KYC/eligibility/disbursal (chi-square residuals), which supports sizing the eligibility fix and the KYC fix.
- the A/B-design step experiment: primary metric must be a conversion rate, not ratings (Kissht result).
- Resume/methods list may now include **Wilson intervals**, **chi-square test of independence (Cramer's V)**, **logistic regression (odds ratios)**, **two-proportion z-test** with a **placebo check**.
