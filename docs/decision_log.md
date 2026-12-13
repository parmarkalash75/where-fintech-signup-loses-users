# Decision log

Format: date | decision | alternatives considered | why | consequence

**6 Dec 2026 | Use 6 apps: 3 lending (Kissht, KreditBee, Moneyview), 2 investing (PowerUp, Groww), 1 credit card (OneCard).**
Alternatives: Navi, Fibe, Upstox, INDmoney, slice. Why: big review volumes, fully digital sign-up/KYC, and PowerUp/Groww give a small-vs-large investing comparison. Consequence: findings come from large apps; the small target startups are the audience, not the data source.

**6 Dec 2026 | Stratified random sample: max 200 reviews per app per calendar month, via reservoir sampling.**
Alternatives: take the newest N reviews (biased to recent weeks); take everything (100k+ per big app, too slow to label and dominated by spikes). Why: every month gets equal weight, so one bad month or app update can't swamp the data, and within a month every review has an equal chance. Consequence: big apps are under-sampled relative to their real volume. Per-app/month counts are kept so we can re-weight later if needed.

**6 Dec 2026 | Language = "en" only.**
Why: Hinglish written in English letters comes through under "en". Consequence: reviews written in Devanagari are excluded; this is a known limitation (likely skews toward urban, English-comfortable users).

**6 Dec 2026 | Drop reviewer names and profile images at collection time.**
Why: data minimisation; the analysis never needs them. Raw text stays in data/raw/ (gitignored).

**7 Dec 2026 | Window touches 13 calendar months (6 Dec 2025 to 6 Dec 2026), so full apps have 2,600 not 2,400.**
The first and last months are partial. Decision: handle on the cleaning step (either drop the two partial months for month-level trend analysis, or keep them and flag them).

**7 Dec 2026 | Kissht's "reviews read" count is missing from data/processed/scrape_summary.csv. Not re-scraping.**
Why it happened: the first run was cut off (Mac session interrupted) after Kissht was saved but before the summary was written; the rerun skipped the finished app. The 2,600 sampled reviews are complete (200 in each of 13 months, checked). Only the volume figure is lost (~270,000 from the log). Re-scraping costs ~50 min for a number the analysis doesn't use.

**7 Dec 2026 | Friction index v1 weights: fields 1, documents 3, OTP/wait 2 + wait/10, permission 2, +1 per screen.**
Judgement weights, checked with a sensitivity test (documents 2/5, permissions 0/4): the top (Moneyview) and bottom (OneCard) don't move, but the middle four do. v2 will add a failure/dead-end term because OneCard scored lowest and was the only one abandoned.

**7 Dec 2026 | Walkthrough caveats kept in the data, not hidden.** 5 apps on iPhone (permission friction is under-counted versus Android). Groww was done on a family member's Android account. Moneyview went past the stop point; the stop rule was tightened. OneCard screenshots were blocked.

**7 Dec 2026 | partial months are kept and flagged, not dropped.**
Dec 2025 (25 days) stays in all analysis; Dec 2026 (5 days) is excluded from month-level trends only. Samples within a month are random, so a partial month is still a fair sample of that month.

**7 Dec 2026 | copy-paste duplicates count for ratings, not for NLP.**
48% of reviews repeat text already seen in the same app. Each is still a real rating, so they stay in rating stats; they are excluded from topic modelling.

**7 Dec 2026 | NLP-ready = English/Hinglish, not duplicate, 4+ words (5,605 reviews).**
The cut-off is a judgement call; may relax to 3 words on the topic-model step if short complaints matter. The text set skews negative (81% of 1-2 star vs 26% of 5-star are NLP-ready), so every % must name its base.

**7 Dec 2026 | rule-based language and personal-data scrubbing, no extra packages.**
Transparent and needs only pandas. Known gaps: names without a lead-in phrase are not caught; Hinglish tag likely under-counts.

**7 Dec 2026 | Groww walkthrough details confirmed.** Device: OnePlus (Android). The family member whose account was used agreed to its use in this project. Screenshots stay private.
**7 Dec 2026 | topic model = TF-IDF + NMF, not BERTopic or LDA.**
No heavy dependencies, keywords are transparent, and NMF suits short reviews better than LDA. Topics only draft the codebook; the labelling step hand labels decide.

**7 Dec 2026 | model only 1-3 star reviews and drop pure sentiment words ("worst", "bad").**
We want what went wrong, not how angry people are. The first run gave pure-anger themes.

**7 Dec 2026 | K=16 themes.**
The most nameable, distinct themes of K=8/12/16 (it splits login/SIM verification from crashes and account closure).

**7 Dec 2026 | codebook splits S2a (new sign-up) from S2b (returning login).**
Only S2a is sign-up drop-off, and keywords can't tell them apart, so hand-labelling must.

**7 Dec 2026 | blind 60, then the LLM tags the rest.**
I labelled 60 reviews blind so human-vs-LLM agreement (kappa) is honest; the LLM pre-tagged all 300. Faster than 300 by hand, more defensible than checking the LLM's tags only.

**7 Dec 2026 | three codebook rules (v1.1).**
Blind-60 kappa was 0.40 on stage and 0.17 on new/existing, mostly from different readings of the codebook. Rules: tag the starting stage; I7 inside that stage, S8 only when mainly about support; new_or_existing = had a working account before.

**7 Dec 2026 | I did not hand-check rows 61-300.**
My call, to save time. Final labels are the LLM's for all 300; `source` column records it. The validation step must describe the gold set as LLM-labelled with a 60-review human audit, not fully hand-labelled.

**7 Dec 2026 | no further hand-labelling.**
I declined a second blind check. Label quality will be shown instead by an LLM test-retest on 50 reviews (the validation step), the existing 60 human blind labels, and wider rupee ranges on the sizing step.

**7 Dec 2026 | triangulate labels with three AI labellers (I chose the full fix).**
No more hand-labelling, so two fresh LLM sessions labelled all 300 blind; final = 2-of-3 vote. Findings reported only if they hold for every labeller, the vote and a bootstrap 95% interval. Two earlier claims from the labelling round did not survive and were withdrawn (OTP/login mostly returning users; S4 mostly repeat borrowers).

**7 Dec 2026 | classifier = TF-IDF + logistic regression, no LLM-labelling of all 2,473.**
Cheap (no extra LLM cost), transparent and fast. 5-fold CV: funnel yes/no 80% (baseline 66%), stage 62% (baseline 41%), issue 60% (baseline 28%). S2a and S2b merged into S2 (13 examples). Model counts are used for funnel share and S1/S4/S6 only; S2, S3 and S5 (F1 0.44, 0.00, 0.17) are reported from the 300 labels instead. Labelled rows keep their vote label.

**7 Dec 2026 | The LLM tags all 2,473 complaints; these replace the word model as the main labels.**
The word model could not learn the rare funnel stages (KYC, mandate, OTP), which are the point of the project. One fresh LLM session tagged all 2,473 in shuffled order, with the 300 voted reviews hidden inside as an audit. It agreed with the vote at kappa 0.87 on stage (0.91 on funnel yes/no). Final = vote for the 300, labeller D for the rest. The word model stays in the repo as a baseline (kappa 0.48 vs D). Human agreement is still ~0.4, so findings stay directional.

**7 Dec 2026 | report ranges corrected for label error, not point estimates.**
Labeller D vs the vote: F1 0.67-1.00 per stage, 0.94 funnel yes/no. Vs my blind 60: kappa 0.43 stage, 0.17 new/existing. So shares were corrected with D's confusion matrix and bootstrapped (2,000 resamples of reviews and check rows). Funnel share reported as roughly 30-50% (AI reading 42-49%, human-reading scenario 19-43%). New users: eligibility biggest wall overall (45%, 29-51% with label error); excl. OneCard KYC and eligibility tie. S2b > S2a withdrawn again.

**7 Dec 2026 | codebook v2 without re-tagging.**
Added I9 collections, I10 feature request, I11 unwanted contact, a positive flag, a portfolio-fetch rule and new-vs-existing examples. All gap reviews sit outside the funnel, so existing tags stay; PowerUp fetch could lift PowerUp's funnel share from ~20% to ~25% (keyword count, not re-read). Saves usage.

**7 Dec 2026 | the planned LLM test-retest on 50 reviews is dropped.**
Labeller D re-tagging the 300 blind (kappa 0.87 vs the vote) already measures AI consistency, so a separate test-retest would add cost without new information.
