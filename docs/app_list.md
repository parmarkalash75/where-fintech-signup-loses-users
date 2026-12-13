# App list (confirmed 6-7 Dec 2026)

| Short name | App | Play Store ID | Category | Why it's in |
|---|---|---|---|---|
| kissht | Kissht | com.fastbanking | Lending (credit line / personal loan) | Large instant-credit app; ~1.5M reviews; fully digital KYC |
| kreditbee | KreditBee | com.kreditbee.android | Lending (personal loan) | Big instant-loan app for young salaried users |
| moneyview | Moneyview | com.whizdm.moneyview.loans | Lending (personal loan) | Different credit model; lets us compare three lenders |
| powerup | PowerUp Money | money.powerup.uni.invest.app | Investing (mutual funds / advice) | On the target list; small, early-stage |
| groww | Groww | com.nextbillion.groww | Investing (stocks, MFs) | Largest investing app; demat + KYC benchmark for PowerUp |
| onecard | OneCard | com.creditcard.onecard | Credit card | App-first card; covers the "credit/other" slot |

**How IDs were confirmed:** Kissht and PowerUp by a test scrape on 6 Dec. The other four were matched to their official listings by web search, then confirmed when `scrape_reviews.py --test` returned 200 reviews for every app on 6 Dec 2026.

## What we collected (scrape finished 7 Dec 2026, 12:00 am IST)
Window: 6 Dec 2025 to 6 Dec 2026, language "en" (includes Hinglish in Latin script), country India.
Stratified random sample: up to 200 reviews per app per calendar month (reservoir sampling).

| App | Reviews kept | Reviews read in window |
|---|---|---|
| Kissht | 2,600 | ~270,000 (estimated from run log; exact count lost, see decision log) |
| KreditBee | 2,600 | 104,121 |
| Moneyview | 2,600 | 117,682 |
| Groww | 2,600 | 61,091 |
| OneCard | 2,452 | 4,506 |
| PowerUp | 2,245 | 5,554 |
| **Total** | **15,097** | |

Months under the 200 cap: OneCard Nov 2026 (197), Dec 2026 (55); PowerUp Dec 2025 (108), Jan 2026 (160), Oct 2026 (173), Dec 2026 (4).
Review-volume spikes to investigate: Groww Jan 2026 (~3x usual), PowerUp Feb 2026 (~3x usual).
