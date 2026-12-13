# Validation: how far can we trust the complaint tags?

> **Updated after the 260-label human audit (8 Dec 2026):** these figures are superseded by the label-error-corrected versions in `docs/gold_validation.md` (260 human labels). Main changes: funnel share 46% → 37% (31-43%); Cramer's V 0.25 → 0.16; the new-user eligibility claim is dropped.

Run: `python src/validate.py` (pandas + numpy, runs on the Mac in about 30 seconds). Every number below comes from an `outputs/validation_*.csv` file. Tags and counts only, no review text.

**Base:** 2,473 NLP-ready complaint reviews (1-3 stars), OneCard 61%. Final tags = 3-labeller AI vote for 298 reviews, the LLM labeller D for the other 2,175 (`outputs/final_tags.csv`).

## Bottom line
1. **The AI tags are consistent.** Labeller D matches the 3-labeller vote with an F1 of 0.67 or better for every stage, and 0.94 for "sign-up funnel or not".
2. **They are not yet proven against a human.** On my blind 60, agreement is kappa 0.43 on stage and only 0.17 on new vs existing user. Ten of the 27 stage disagreements are "no detail (S0)" against a real stage, which codebook rule 1 (v1.1) was written to fix after that check.
3. **So every headline is a range, and findings are called "directional".** The two that hold up under every check: about a third to a half of complaints are about sign-up, and **eligibility/rejection is the biggest wall for new users across all apps**. Excluding OneCard, KYC and eligibility are tied.

## 1. Labeller D against the 3-labeller vote (298 hidden-check reviews)
Precision = when D says X, how often the vote agrees. Recall = of the vote's X, how many D found. F1 = the balance of the two. (`validation_by_class.csv`, confusion matrix in `validation_confusion_stage.csv`.)

| Stage | Vote count | Precision | Recall | F1 |
|---|---|---|---|---|
| S0 no detail | 52 | 0.94 | 0.88 | 0.91 |
| S1 install/open | 22 | 0.95 | 0.82 | 0.88 |
| S2a sign-up OTP (new) | 7 | 0.80 | 0.57 | **0.67** |
| S2b login (returning) | 6 | 0.71 | 0.83 | 0.77 |
| S3 KYC | 7 | 0.78 | 1.00 | 0.88 |
| S4 eligibility | 49 | 0.91 | 0.88 | 0.90 |
| S5 mandate/disbursal | 10 | 0.80 | 0.80 | 0.80 |
| S6 using product | 121 | 0.89 | 0.97 | 0.93 |
| S7 exit | 7 | 1.00 | 1.00 | 1.00 |
| S8 support | 17 | 0.93 | 0.76 | 0.84 |
| **Funnel yes/no** | 101 | 0.96 | 0.92 | **0.94** |
| New user | 40 | 0.74 | 0.85 | 0.79 |

Compared with the classifier step word model (TF-IDF + logistic regression, cross-validated): KYC F1 0.00 → 0.88, mandate 0.17 → 0.80, OTP/login 0.44 → 0.67-0.77. The weakest spots are S2a (only 7 examples, so its F1 is shaky) and issue types I2 dead end (F1 0.57) and I4 consent (0.67).

Caveat: the vote is also made by the LLM. High agreement shows the labelling is **repeatable**, not that it is **right**.

## 2. Against a human: my blind 60
(`validation_human60.csv`, `validation_confusion_human60.csv`)

| Check | n | Kappa | Raw agreement |
|---|---|---|---|
| Stage, all | 59 | 0.43 | 54% |
| Stage, only where both gave a real stage (no S0) | 43 | 0.46 | 60% |
| Funnel yes/no | 59 | 0.43 | 76% |
| New vs existing | 59 | **0.17** | 41% |

What the disagreements look like:
- **10 of 27 are S0 vs a stage.** I often tagged a short "loan rejected" review as S0; the AI tagged S4. Rule 1 in v1.1 now says tag the stage. I labelled before the rule existed.
- **AI says S4 eligibility on 9 reviews; I agreed on 1** (4 S0, 2 support, 1 each disbursal/exit). So S4 is where a human reading differs most.
- **New vs existing is the weakest tag.** I marked 14 reviews "new" that the AI marked "existing". That means the "new users" counts below could be too low, not too high.

## 3. Stage shares, corrected for label error
Method: D's confusion matrix says, for example, "when D says S2b, the vote says S2b 5 times in 7". So each D tag is spread across the stages it is really likely to be. Then a bootstrap (2,000 resamples of both the reviews and the 298 check rows) gives a 95% interval that includes **both** sampling noise and label error. (`validation_corrected_shares.csv`)

| Stage | Raw share (Wilson 95%) | Corrected share (bootstrap 95%) |
|---|---|---|
| S1 install/open | 18.0% (16.5-19.5) | 18.8% (15.7-22.2) |
| S2a sign-up OTP | 2.0% (1.5-2.6) | 2.7% (1.3-4.3) |
| S2b returning login | 8.2% (7.2-9.4) | 6.3% (2.9-9.1) |
| S3 KYC | 3.2% (2.6-4.0) | 2.5% (1.5-3.6) |
| S4 eligibility | 11.5% (10.3-12.8) | 12.2% (10.4-14.1) |
| S5 mandate/disbursal | 3.0% (2.4-3.8) | 2.9% (1.9-4.1) |
| S6 using product | 34.2% (32.4-36.1) | 32.5% (29.6-35.5) |
| S8 support | 7.9% (6.9-9.1) | 9.2% (6.8-12.2) |
| **Funnel S1-S5** | **45.9% (43.9-47.8)** | **45.5% (41.7-49.1)** |

Plain English: correcting for the AI's own mistakes barely moves anything, but the intervals get 2-3 times wider. **S2b > S2a (returning login beats new sign-up OTP) is no longer safe**: the corrected intervals almost touch (S2a up to 4.3%, S2b down to 2.9%). Keep it as tentative.

### Human-reading scenario for the funnel share
If every review were re-read the way I read the blind 60 (I called 53% of AI funnel tags funnel, and 12% of AI non-funnel tags funnel), the funnel share would be **31% (bootstrap 19-43%, n=59)** instead of 46%. (`validation_funnel_human_scenario.csv`)

**Reported range for the funnel share: roughly 30-50% of complaints (AI reading 42-49%, human-reading scenario 19-43%).** The rupee sizing should use this whole range.

## 4. Where new users get stuck (the headline)
348 complaints come from new users (14%). Two intervals: Wilson = sampling only; label-error = also removes D's likely false positives (precision of "new user at stage X", from the 298 check rows). (`validation_new_user_shares.csv`)

| Stage | All apps: share (Wilson) | With label error | Excl. OneCard (n=125) | With label error |
|---|---|---|---|---|
| S4 eligibility/rejection | **45% (39-50)** | 29-51% | 26% (19-34) | 16-33% |
| S5 disbursal / card reserve | 20% (16-24) | 10-27% | 18% (13-26) | 10-26% |
| S3 KYC/documents | 17% (13-21) | 11-25% | 27% (20-36) | 17-37% |
| S2a sign-up OTP/email | 10% (7-14) | 6-17% | 12% (7-19) | 5-20% |
| Other | 9% | 8-17% | 17% | 13-29% |

- **Across all apps, eligibility is the biggest wall for new users.** Even its lowest plausible share with label error (29%) is above the highest plausible share of every other stage (disbursal 27%, KYC 25%). This is mostly OneCard (123 of 155).
- **Excluding OneCard, KYC (27%) and eligibility (26%) are a tie.** Don't rank them.
- **Sign-up OTP/email (S2a) is the smallest new-user wall** in both views. The "OTP is the big sign-up problem" intuition is not supported by these reviews.
- Biggest risk: new vs existing has human kappa 0.17. These shares are **directional**.

## 5. Codebook v2
See `docs/codebook.md` (v2 section). Gaps from the labelling step got codes: I9 collections harassment, I10 feature request, I11 unwanted contact/spam, a `positive` flag, a fetch/link-portfolio rule, and worked examples for new vs existing.

**Not re-tagged.** All gap reviews in the 300 sit in S6, S0 or S8 (outside the funnel), so funnel numbers can't change, except PowerUp portfolio fetch. A keyword count found 23 PowerUp complaints mentioning fetch/import/sync, 21 tagged S6, of which 12 are new or unclear users. Moving those 12 into the funnel would raise PowerUp's funnel share from 20% to about 25%. Small; noted, not re-tagged, to save usage.

## What this means for the rest of the project
- **Statistics:** use corrected shares and their bootstrap intervals; run chi-square on app x stage with the raw tags and say the labels carry extra error.
- **Rupee sizing:** funnel share 30-50%; new-user stage shares from the "with label error" column; the eligibility fix and KYC fix should both be sized.
- **Interview line:** "LLM-labelled 2,473 reviews; agreement with a 3-labeller consensus kappa 0.87 (F1 ≥ 0.67 per stage); a 60-review human audit gave kappa 0.43, so I corrected shares for label error and report ranges." (Superseded: the 260-label audit gives kappa 0.51; see `docs/gold_validation.md`.)
- **One cheap improvement if I want it later:** re-label 30 new-user reviews blind using codebook v2's new-vs-existing examples (about 15 minutes). That would test the weakest tag directly.
