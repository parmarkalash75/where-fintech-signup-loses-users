# Rupee sizing, inputs and assumptions

Script: `src/sizing.py`. Outputs: `outputs/sizing_inputs.csv`, `sizing_scenarios.csv`, `sizing_montecarlo.csv`, `sizing_tornado_F1.csv`. Built 8 Dec 2026.

## What is being sized
A **digital personal-loan app** like Kissht, KreditBee or Moneyview. Investing apps (Groww, PowerUp) and the credit card (OneCard) earn money differently and are **not sized here**.

Everything is **per 1 lakh sign-up starts a month**. The model is a straight line, so a startup with 10,000 starts a month divides every rupee figure by 10. We don't know any app's real number of sign-up starts: apps don't publish it, so it can't be verified.

## Driver tree
```
Loans a year = sign-up starts x 12
             x finish sign-up (c_signup) x finish KYC (c_kyc)
             x approved (approve) x take the money (c_disb)

Contribution per loan = ticket x ( NIM x average balance x tenure      <- interest kept after cost of funds
                                 + processing fee
                                 - PD x LGD x EAD                      <- expected loss
                                 - variable running costs )

Value of a fix = extra loans it creates x contribution per loan
```
A user who already installed the app costs nothing extra to acquire, so marketing cost (CAC) is left out of the value of a fix. Repeat loans are also left out, so the figures are **on the low side** for lifetime value.

## The three fixes (from Days 2 to 7)
| Fix | What changes | Evidence it is a real problem | How it is sized |
|---|---|---|---|
| F1 Simpler sign-up | Let users type an email instead of forcing Google sign-in; show value before permission pop-ups; shorter first form | Walkthroughs: forced Google email at Kissht and Moneyview; OneCard sign-up abandoned at the email step; 2 pop-ups before any value at 4 of 6 apps. Reviews: S2a about 4% of complaints (2 to 7%) | Relative lift in c_signup |
| F2 KYC help | Clear PAN/document step, say why it is needed, allow a skip or save-and-return | Walkthroughs: PAN asked straight after OTP at PowerUp and KreditBee, no skip. Reviews: S3 about 3% of complaints (2 to 5%) | Relative lift in c_kyc |
| F3 Rejection with a reason | Say why the user was rejected and what to do next (fix income, smaller amount, try again in N days) | Walkthroughs: Moneyview's "not eligible" screen gave no reason or next step. Reviews: S4 about 5% of complaints (2 to 8%); "decision without a reason" (I3) is the second most common issue in the human labels | Share of rejected applicants who end up with a loan, with a higher default risk |

Complaint shares are label-error-corrected (labeller D, `outputs/gold_corrected_stage_shares.csv`, confirmed by labeller E). They show **that the problem exists**, not how many users drop off: complaints are not a sample of all users. So the size of each fix comes from the lift assumptions below, not from the review shares.

## Inputs (low / base / high)
"Verified" means the number comes from a public source I found; "partly" means a source exists but is weak or for a different measure; "no" means it is my assumption.

| Input | Low | Base | High | Verified | Source or reason |
|---|---|---|---|---|---|
| c_signup: finish sign-up | 55% | 65% | 80% | partly | With c_kyc, gives start-to-KYC of about 42%, close to a blog benchmark of 40 to 45% ([productgrowth.in](https://productgrowth.in/insights/fintech/why-users-drop-off-before-kyc/)); its own source is not given |
| c_kyc: finish KYC | 55% | 65% | 75% | partly | Same blog: e-KYC step loses 30 to 40% (unverified) |
| approve: approved | 15% | 22% | 35% | partly | KreditBee: 8 crore applications underwritten, 1.8 crore borrowers, so about 22% ([Inc42](https://inc42.com/features/the-making-of-a-lending-tech-unicorn/)). Cumulative and not exactly an approval rate |
| c_disb: take the money | 60% | 75% | 90% | no | Assumption: mandate set-up, bank check, accepting the offer |
| ticket: average loan | ₹20,000 | ₹30,000 | ₹45,000 | yes | Kissht: ₹25,556 (9M FY26) and ₹31,808 (FY25) from the DRHP ([Value Research](https://www.valueresearchonline.com/stories/228445/onemi-technology-ipo-review-should-you-apply/), [INDmoney](https://www.indmoney.com/blog/ipo/kissht-ipo-details)); ₹43,377 in Q2 FY27 ([Inc42](https://inc42.com/buzz/kissht-q2-profit-doubles-to-₹125-cr-revenue-jumps-45-yoy/)) |
| NIM: net interest margin a year | 15% | 21% | 25% | yes | Kissht NIM about 21%, yield about 32%, borrowing cost 14 to 15% (IPO reviews of the DRHP/RHP, same sources). Whether this NIM includes fees is unclear |
| avg balance as share of ticket | 50% | 55% | 60% | maths | A loan paid back in equal EMIs has about half the ticket outstanding on average |
| tenure (years) | 0.75 | 1.0 | 1.5 | no | Assumption; I did not find Kissht's average tenure |
| processing fee | 2% | 3% | 5% | partly | Moneyview's welcome screen showed 2 to 5% (walkthrough log). Other apps not checked |
| PD: chance of default | 5% | 8% | 12% | partly | Cross-check: Kissht credit cost 6.8% to 9% of loans a year ([Inc42](https://inc42.com/buzz/kissht-q2-profit-doubles-to-₹125-cr-revenue-jumps-45-yoy/)); base expected loss = 4.4% of ticket, which matches about 8% a year on a balance that is about half the ticket |
| LGD: share lost after default | 75% | 85% | 95% | no | Assumption: unsecured, small loans, little recovered |
| EAD: share still owed at default | 50% | 65% | 80% | no | Assumption |
| variable running cost | 2% | 3% | 5% | no | Assumption: servicing, bureau pulls, KYC vendor, collections |
| F1 lift in c_signup | +2% | +5% | +10% | no | Vendor case studies claim up to 60% fewer drop-offs ([Decentro](https://decentro.tech/blog/pocketly-case-study/), [FinBox](https://finbox.in/blog/catch-drop-offs-before-they-happen-here-s-what-to-look-out-for)); vendors sell the fix, so cut heavily |
| F2 lift in c_kyc | +1% | +4% | +8% | no | As above |
| F3 rejected users who get a loan | 0.5% | 1.5% | 3% | no | Assumption |
| F3 extra risk (PD multiplier) | 1.0x | 1.2x | 1.5x | no | Assumption: people who were first rejected are riskier |

Lifts are **relative**: +5% on a 65% step means 65% becomes 68.25%.

**Could not verify:** KreditBee's own FY25 ticket size and NPA (search found none), any India-wide independent sign-up or KYC drop-off rate, loan tenure, and any app's sign-up volume.

## Results (per 1 lakh sign-up starts a month, per year)
Monte Carlo, 20,000 draws, each input drawn from a triangle between its low, base and high.

| | P10 | P50 | P90 |
|---|---|---|---|
| Baseline loans a year | 69,000 | 92,000 | 121,000 |
| Contribution per loan | ₹1,300 | ₹2,300 | ₹3,600 |
| **F1 Simpler sign-up** | ₹0.5 Cr | ₹1.1 Cr | ₹2.2 Cr |
| **F2 KYC help** | ₹0.4 Cr | ₹0.9 Cr | ₹1.7 Cr |
| **F3 Rejection with a reason** | ₹0.4 Cr | ₹0.9 Cr | ₹1.8 Cr |

- F1 is worth more than F3 in 68% of draws and more than F2 in 72%. The three are close: **no fix is a clear winner on rupees alone**, so the RICE step's RICE (effort and confidence) decides.
- All-low and all-high corners (every input at its worst or best at once) give ₹0.05 Cr to ₹14 Cr for F1. These are extremes, not likely outcomes, which is why the Monte Carlo is used.
- **Biggest driver** (F1 tornado, `outputs/sizing_tornado_F1.csv`): the lift itself (₹0.4 to 1.8 Cr), then tenure, approval rate and ticket size. The lift is the one number nobody can look up, and it is exactly what the A/B-design step A/B test would measure.
- Scale: a seed-stage lender with 10,000 starts a month gets one tenth: about ₹5 lakh to ₹22 lakh a year for F1.

## What is not counted
- Repeat loans from the same borrower (would raise all three).
- F3's other benefits, such as fewer support tickets. Better star ratings are not claimed: the statistics step found "decision without a reason" is not clearly linked to 1-star ratings (odds ratio 1.3, range 0.8 to 2.1, after label correction).
- Possible downsides: F1 or F2 may bring in lower-quality applicants; F3 may lead users to game the income field. The A/B test design must have default rate as a guardrail.
- Inputs are drawn independently. In reality ticket size and default risk move together, so the true range may be a bit wider.
