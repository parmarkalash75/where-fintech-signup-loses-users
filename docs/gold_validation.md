# AI tags vs my 260 human labels (quality pass)

Run: `python3 src/gold_eval.py` (about 50 s on the Mac). Every number comes from an `outputs/gold_*.csv` file. Tags and counts only, no review text.
Sheet built by `src/make_label_sheet.py`. Human labels saved as tags in `data/labels_human_260.csv`.

## What was labelled
- **260 reviews labelled blind by me:** the blind 60 from the first labelling round, plus 200 new ones (none of them labelled in that round).
- Of the 200, **120 were random** (spread across apps in proportion) and **80 were targeted** where the AI looked unsure (20 each: new/existing "unclear" on a sign-up stage; "existing" on app-won't-open or login; AI "no detail" where the word model saw a stage; AI and word model disagree on sign-up yes/no).
- **The headline scores use the "unbiased" 180** (blind 60 + random 120), because the targeted 80 were picked for being hard.
- OneCard is 142 of the 260, so the overall scores mostly reflect OneCard.

## 1. How often does the AI agree with a human? (unbiased 180, bootstrap 95% CI)
Kappa: 0 = no better than chance, 1 = perfect. Below 0.4 is weak, 0.4-0.6 moderate, 0.6-0.8 good.

| Tag | Kappa (95% CI) | Raw agreement | Reading |
|---|---|---|---|
| Stage (10 classes) | 0.51 (0.43-0.60) | 60% | moderate |
| Stage group (6, as in the statistics step tests) | 0.54 (0.46-0.63) | 63% | moderate |
| Sign-up funnel yes/no | 0.55 (0.43-0.67) | 79% | moderate, the most usable tag |
| Issue type | 0.53 (0.44-0.62) | 60% | moderate |
| New vs existing user | **0.31 (0.21-0.42)** | 57% | weak |
| "New user stuck in sign-up" yes/no | **0.17 (-0.02 to 0.37)** | 86%* | not shown to beat chance |

*High raw agreement only because almost everything is "no".
- Random 120 alone: stage 0.57, funnel 0.65. Blind 60 alone: stage 0.40, funnel 0.32. The 60 were labelled before codebook v2 tightened the rules, which may explain the gap; this can't be verified.
- In the first validation check, 60 reviews gave stage kappa 0.43; re-scored here the blind 60 give 0.40 (CI 0.25-0.54). With 180 reviews the range is about half as wide: 0.43-0.60.

## 2. Where the AI goes wrong (all 260; `gold_error_patterns.csv`, `gold_by_class.csv`)
1. **It calls people "existing" too readily.** The AI said "existing" 117 times; I agreed 43 times and said "unclear" 60 times. The AI seems to infer "existing" from words like "can't log in" or "app won't open" when the review doesn't say the person used the app before.
2. **It reads a stage into vague complaints.** I said "no detail" (S0) where the AI gave a stage 24 times (most often S6 using the product, 11, and S4 eligibility, 6). The AI's S0 is precise (0.84) but finds only half of my S0s.
3. **It under-calls support (S8).** When the main complaint is "support never replied", I tag S8; the AI tags the underlying stage (S6→S8 7, S1→S8 4, S4→S8 3, S5→S8 3). The AI's S8 finds only 35% of my.
4. **It over-calls eligibility (S4).** The AI said S4 20 times in the unbiased set; I agreed 6 times (precision 0.30).
5. **Login vs new sign-up (S2b vs S2a).** 6 reviews the AI called "returning user login" were "new user sign-up OTP" to me.
6. By app, agreement is lowest for Moneyview (35% on stage), but that's only 20 reviews.

## 3. The numbers after correcting for label error (`gold_corrected_*.csv`)
**Method (multiple imputation).** From the unbiased 180 we know, for each AI label, how often I gave each label (e.g. when the AI says S6, I also says S6 about 6 times in 10). In each of 1,000 rounds we resample those 180 reviews, rebuild that table, and give every one of the 2,473 reviews a "human-like" label drawn from it. Then we redo every share and test. The spread across rounds covers both sampling error and label error. Assumption: my reading is the reference, and the error pattern is the same across apps.

| Measure | AI tags (before correction) | Corrected, mid (95% range) |
|---|---|---|
| Complaints about the sign-up funnel (S1-S5) | 46% | **37% (31-43%)** |
| Same, excluding OneCard | 26% | **25% (19-32%)** |
| No detail (S0) | 10% | 21% (16-26%) |
| Using the product (S6) | 35% | 26% (21-32%) |
| Support (S8) | 8% | 13% (9-18%) |
| Eligibility (S4) | 11% | 5% (2-8%) |

**Funnel share by app (corrected):** OneCard 45% (38-52), KreditBee 35% (23-46), Moneyview 30% (21-39), PowerUp 26% (19-34), Kissht 25% (16-36), Groww 16% (9-24). The lending apps are still above Groww, but **PowerUp and Kissht now overlap with the lending apps**, so the statistics step "lending far above investing" gap is smaller than it looked.

**the statistics step tests, redone:**
- **Apps differ in where users get stuck (chi-square): holds.** p < 0.001 in 100% of rounds (all apps) and 99% (excluding OneCard). The effect is smaller: Cramer's V 0.16 (0.13-0.18), down from 0.25. So it's a small-to-moderate effect, not moderate.
- **"An update made it worse" makes 1-star less likely: holds.** Odds ratio 0.58 (0.44-0.81) vs technical failure.
- **"No support response" leans towards 1-star: still borderline.** 1.34 (0.95-1.90).
- All other issue types: no clear effect, as on the statistics step.
- **Kissht before/after June 2026: unaffected.** It uses star ratings only, not tags.

## 4. What does NOT survive: "eligibility is the biggest wall for new users"
The full-tagging step/6 claim was that 45% of new-user sign-up complaints are about eligibility (S4). After correction the new-user mix is S2a sign-up OTP 36% (16-54), S1 20% (8-37), S3 KYC 20% (6-39), S5 13% (4-30), S4 8% (3-17). The ranges are very wide, because:
- the AI's "new user" tag barely beats chance against me (kappa 0.17); and
- I marked only 24 of the unbiased 180 as clearly "new". Most reviews simply don't say whether the person was still signing up (codebook rule 5: "loan rejected" with nothing else is "unclear"). That rule also pushes eligibility complaints out of the "new" bucket, so the corrected S4 share is probably an under-count.

**Honest reading:** reviews can't reliably tell us which stage new users get stuck at. They can tell us roughly how big the sign-up funnel is among complaints (a quarter to two-fifths) and which stages dominate it per app. For the rupee sizing, the walkthrough log (`walkthroughs/log.csv`) is the main friction evidence per step, and review shares are used only as ranges.

## 5. Re-tagging
Not done. The rule fixes below need someone to re-read the text, so re-tagging means another full AI pass over 2,173 reviews. The corrected estimates above already adjust for the AI's error pattern. The rules are recorded as codebook v3 for any future labelling.

**Codebook v3 rules (from the error patterns):**
7. **Existing only when the review says so** (past loans, months of use, "my card", "after the update"). "Can't log in" or "app won't open" alone → unclear.
8. **Main complaint decides support.** If the main grievance is that support didn't help, tag S8 even when another stage is mentioned.
9. **S4 needs an eligibility decision** (rejected, limit, offer). Complaints about loan terms or charges after approval are S6.
10. **Vague anger stays S0.** A named feature or step is needed for a stage; "worst app, fraud" is S0. (This tightens rule 6, where I and the AI read "one word is enough" differently.)

## Limitations (stated in every write-up)
- **One human labeller.** Agreement is AI vs me, not AI vs "the truth". No second human labeller was possible, so human-human agreement is unknown. My own reading may drift; the blind 60 vs random 120 gap hints at that.
- **No user interviews.** Reviews show what complainers say, not why most users drop off silently.
- Review data over-represents angry users and OneCard (61% of complaints).
- The correction assumes the AI's error pattern is the same for every app and over time.

## 6. The codebook-v3 re-tag step: full re-tag with codebook v3 (labeller E)
As a robustness check, a fresh AI labeller (E) re-tagged all 2,473 complaints with codebook v3. It worked blind to my labels and to labeller D (`data/labels_ai/labeller_E_all.csv`, scored by `src/gold_eval_E.py`, outputs `outputs/goldE_*.csv`).

| Unbiased 180, kappa (95% CI) | D (old) | E (v3) |
|---|---|---|
| Stage | 0.51 (0.43-0.60) | 0.55 (0.47-0.63) |
| Funnel yes/no | 0.55 (0.43-0.67) | 0.61 (0.49-0.73) |
| New vs existing | 0.31 (0.21-0.42) | 0.31 (0.20-0.42) |
| Random 120 only, stage | 0.57 | 0.62 |

- E is a little better on stage and funnel, but the ranges overlap. E is also slightly flattered: the v3 rules came from mistakes found in these same 260 reviews. New vs existing is still weak; the "existing" over-call fell from 60 to 48 but remains the main error.
- **Corrected numbers barely move.** Funnel share 37% (31-43%); excluding OneCard 25% (19-31%); apps still differ (p < 0.001 in 100% of rounds, V 0.165). The new-user stage mix is still too wide to use.
- **One change:** "an update made it worse" leading to fewer 1-star ratings is now borderline (odds ratio 0.64, 0.43-1.02; it was 0.58, 0.44-0.81 with D). Report it as suggestive, not proven.
- **Decision (8 Dec):** D stays the main tag set and E is a robustness check. E is not clearly better (the ranges overlap), and E is slightly flattered because v3 came from the same 260 reviews. Two independent AI passes give the same corrected numbers, which makes those numbers more trustworthy.
