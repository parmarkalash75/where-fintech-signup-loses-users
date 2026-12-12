# Codebook v2: complaint tags (funnel stage x issue type)

Built on the topic-model step (7 Dec 2026) from topic modelling (`src/topics.py`, TF-IDF + NMF, K=16) on the 2,473 NLP-ready reviews rated 1-3 stars, plus the walkthrough step walkthrough seed tags. The labelling step tested it (v1.1 rules); the validation step made v2 (section at the end).

**Base for every number here:** NLP-ready 1-3 star reviews (n = 2,473), of which OneCard is 1,505 (61%). These are *not* shares of all users or all reviews.

## How to label a review
Give each review **one stage** (where in the journey it went wrong) and **one or two issue types** (what kind of problem). If a review is pure anger with no detail ("worst app"), tag `S0 / none`.

## Rules added in v1.1 (7 Dec, after the blind-60 comparison)
1. **Tag the stage where the problem started.** A short "loan rejected" review is S4, not S0. S0 only when there is no detail at all.
2. **"No reply from support" is issue I7 inside the starting stage.** Use S8 only when the review is mainly about support.
3. **new_or_existing = did they already have a working account before the problem?** New: stuck in sign-up, KYC or a first loan. Existing: was using the app, then hit the problem.

## Dimension 1: funnel stage
| Code | Stage | Include | Exclude | Model topics (K=16) | Keyword share* |
|---|---|---|---|---|---|
| S1 | Install and open | App won't open, crashes on launch, stuck loading | Crashes later, during a payment (use that stage) | T5, T7, T13 | 17% |
| S2a | **Sign-up: phone/OTP/email verification (new user)** | OTP not arriving, SIM-binding fails, can't verify mobile or email when creating an account | Existing user can't log in (S2b) | T11 | 16% (S2a+S2b together) |
| S2b | Login (returning user) | Can't log in to an account they already had | First-time sign-up (S2a) | T6, T11 | (above) |
| S3 | KYC and documents | PAN, Aadhaar, selfie, video KYC, DigiLocker failures or rejections | | (no clean topic; keyword-led) | 3% |
| S4 | Eligibility and offer | Loan rejected, "not eligible", low or no credit limit, offer withdrawn | | T3, T8 | 12% |
| S5 | Mandate and disbursal | e-NACH/autopay set-up, bank-account check, money not received | | (keyword-led) | 1% |
| S6 | Using the product: repay, charges, payments, features | EMI, hidden or high charges, payment fails, portfolio/statement errors, app update broke something | | T0, T4, T12, T14 | 18% |
| S7 | Account exit and data | Can't close/delete account, data deletion | | T2 | (in T2: 105 reviews) |
| S8 | Customer support (any stage) | No reply, ticket closed, no phone/chat option | | T1, T10, T15 | 22% |
| S0 | Not about a stage | Pure rating, no detail | | | |

*Share of the 2,473 complaint reviews whose text matches the stage's keywords (`outputs/stage_keyword_share.csv`). Rough: keywords overlap and miss paraphrases. The labelling step labels replace these.

**S1-S5 are the sign-up and KYC funnel this project is about. S6-S8 happen after sign-up.** They stay in the codebook so we can say what share of complaints are about sign-up at all.

## Dimension 2: issue type
| Code | Issue type | Meaning | the walkthrough step seed tag it covers |
|---|---|---|---|
| I1 | Technical failure | Something breaks: OTP never comes, crash, error screen, endless loading | OTP/login errors |
| I2 | Dead end | User is stuck with no way forward or back (e.g. email screen with no skip, no edit option) | Email dead ends |
| I3 | Decision without a reason | Rejected, limit cut, offer gone, and no explanation | Rejection without a reason |
| I4 | Too much asked / consent | Too many permissions, bundled consent, data the user doesn't want to give | Bundled consent |
| I5 | Cost and charges | High interest, hidden or processing fees, penalties | |
| I6 | Slow or long | Takes days, too many steps, waiting | |
| I7 | No support response | Can't reach a human, ticket ignored | |
| I8 | Unwanted change | A new update or redesign made things worse | |

## Paraphrased examples (made up to show the pattern; never real quotes)
- S2a / I1: "Says it sent an OTP but nothing arrives, so I can't make an account."
- S2a / I2: "Asks for email verification and there is no way to skip or change the email."
- S4 / I3: "Loan rejected straight away after I filled everything, no reason given."
- S6 / I5: "Processing fee and charges are much higher than shown at first."
- S8 / I7: "Raised a ticket a week ago, still no reply."

## Themes the model found (K=16, top keywords, reviews mostly assigned)
| Topic | Plain-English theme | Biggest app |
|---|---|---|
| T0 | Feature "not working" for days | OneCard |
| T1 | No response, no option, ticket/email | OneCard |
| T2 | Close/delete account, bank account, FD | Groww, OneCard |
| T3 | Loan rejected, EMI, personal loan offers | KreditBee, Moneyview, Kissht |
| T4 | An in-app error message ("error / service / reserve"): exact wording can't be verified without reading reviews by hand | OneCard |
| T5, T7, T13 | App not opening, crashing, tried clearing cache/reinstalling | OneCard |
| T6 | "Not able to" log in / open / pay / see portfolio | OneCard, PowerUp |
| T8 | Credit limit and credit score | OneCard |
| T9 | Takes a long time, slow process | spread |
| T10, T15 | Customer support / customer care | OneCard |
| T11 | Login and mobile-number/SIM verification | OneCard, PowerUp |
| T12 | New update / UI change made it worse | OneCard, Groww |
| T14 | High or hidden charges | Groww, OneCard, Moneyview |

## Open questions for the labelling step
- S2a vs S2b (new sign-up vs returning login) can't be separated by keywords. Hand-labelling must decide it, and it matters: only S2a is sign-up drop-off.
- OneCard is 61% of the base. The labelling step's 300-review sample should be stratified by app (about 50 each) so smaller apps are not drowned out.

## Gaps found on the labelling step (to fix in v2, the validation step)
Recovery-agent harassment (10 of 300), feature requests (9), PowerUp portfolio-fetch step (8, sign-up or not?), spam calls/marketing (6+), positive reviews rated 1-3 (8). Currently tagged S6/S0 with a note in `data/labels_gold.csv`. **Fixed in v2 below.**

## Changes in v2 (the validation step, 7 Dec 2026)
Made from the labelling step gaps list and the validation step validation (`docs/validation.md`). Existing tags were **not** re-done: every gap review sits outside the funnel (S0, S6, S8), so funnel shares don't change. Use v2 for any new labelling.

**New issue codes**
| Code | Issue type | Meaning | Usual stage |
|---|---|---|---|
| I9 | Collections conduct | Recovery agents calling family/contacts, threats, abusive calls about dues | S6 |
| I10 | Missing feature / request | Nothing broke; user wants a feature that isn't there | S6 |
| I11 | Unwanted contact | Spam calls, SMS or ads from the app, not about dues | S6, or S0 if that's all it says |

**New flag:** `positive = yes` when a 1-3 star review is actually praise or neutral. Tag stage S0, issue none.

**New rules**
4. **Portfolio fetch / account linking (PowerUp and similar):** if the user has never seen their portfolio in the app, the failed fetch is onboarding: tag S3 (data/document step) and new. If it used to work and stopped, tag S6 and existing.
5. **New vs existing, worked examples** (human agreement on this tag was only kappa 0.17):
   - "Can't get the OTP to make my account" → new.
   - "Applied for my first loan, rejected" → new.
   - "Used the app for a year, now it won't let me log in" → existing.
   - "Repaid my last loan on time, now not eligible" → existing.
   - "Loan rejected" with nothing else → unclear (don't guess).
6. **S0 only when nothing at all is said about what went wrong.** A single word like "rejected", "OTP" or "KYC" is enough for a stage (this restates rule 1; most human-AI disagreements were S0 vs a stage).

## Changes in v3 (the human-audit step, 8 Dec 2026)
These come from the AI-vs-I error patterns (docs/gold_validation.md, section 2). Use them for any new labelling. Existing tags were not redone; the correction handles their error.
7. **Existing only when the review says so** (past loans, months of use, "my card", "after the update"). "Can't log in" or "app won't open" alone → unclear.
8. **Main complaint decides support.** If the main grievance is that support didn't help, tag S8 even when another stage is mentioned.
9. **S4 needs an eligibility decision** (rejected, limit, offer). Complaints about loan terms or charges after approval are S6.
10. **Vague anger stays S0.** A named feature or step is needed for a stage; "worst app, fraud" is S0.
