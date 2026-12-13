"""
scrape_reviews.py: pull Google Play reviews for the case-study apps.

What it does (plain English)
----------------------------
1. For each app, it asks the Play Store for reviews, newest first, 200 at a time.
2. It keeps going back in time until it passes the 12-month cutoff.
3. While it pages, it keeps a fair random sample of up to PER_MONTH reviews for
   each calendar month ("reservoir sampling"). That gives every month an equal
   chance to be represented, so one noisy month (e.g. a bad app update) cannot
   swamp the data. This is the "stratified by app and month" part.
4. It saves one CSV per app to data/raw/ (gitignored: raw text is NEVER committed)
   and a counts-only summary to data/processed/scrape_summary.csv (safe to commit).

Privacy: reviewer names and profile pictures are dropped at collection time;
we only keep what the analysis needs.

How to run (on your Mac, from the project folder)
-------------------------------------------------
    pip install google-play-scraper==1.2.7 pandas
    python src/scrape_reviews.py --test           # 1 page per app, ~1 minute: checks everything works
    python src/scrape_reviews.py                  # full run, all apps
    python src/scrape_reviews.py --apps kissht    # one app only

A finished app is skipped on re-run (its CSV already exists), so a crash halfway
does not mean starting over. Use --force to re-scrape.
"""

import argparse
import random
import time
from collections import defaultdict
from datetime import datetime, timedelta
from pathlib import Path

import pandas as pd
from google_play_scraper import Sort, reviews

# ---------------------------------------------------------------------------
# Settings: change these, not the code below
# ---------------------------------------------------------------------------
APPS = {
    # short name: (Play Store app ID, category)
    "kissht":      ("com.fastbanking",              "lending"),     # verified 6 Dec by scraping
    "kreditbee":   ("com.kreditbee.android",        "lending"),
    "moneyview":   ("com.whizdm.moneyview.loans",   "lending"),
    "powerup":     ("money.powerup.uni.invest.app", "investing"),   # verified 6 Dec by scraping
    "groww":       ("com.nextbillion.groww",        "investing"),
    "onecard":     ("com.creditcard.onecard",       "credit_card"),
}

MONTHS_BACK = 12          # how far back to collect
PER_MONTH = 200           # max reviews kept per app per month (12 x 200 = 2,400 per app)
LANG, COUNTRY = "en", "in"  # "en" also returns Hinglish written in English letters
PAGE_SIZE = 200           # Play Store's max per request
PAUSE_SECONDS = 1.0       # be polite to the server between requests
MAX_PAGES = 2000          # safety stop per app (= up to 400k reviews read)
SEED = 42                 # fixed random seed, so the sample is reproducible

ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT / "data" / "raw"
PROCESSED_DIR = ROOT / "data" / "processed"

KEEP_COLUMNS = ["reviewId", "content", "score", "thumbsUpCount",
                "reviewCreatedVersion", "at", "appVersion", "repliedAt"]


def scrape_app(name, app_id, category, cutoff, test=False):
    """Page through one app's reviews (newest first) and return a month-stratified sample."""
    rng = random.Random(f"{SEED}-{name}")
    reservoirs = defaultdict(list)   # "2026-03" -> list of kept reviews
    seen_per_month = defaultdict(int)
    seen_ids = set()
    token, pages, total_read = None, 0, 0

    while pages < (1 if test else MAX_PAGES):
        for attempt in range(3):     # retry a failed request up to 3 times
            try:
                batch, token = reviews(app_id, lang=LANG, country=COUNTRY,
                                       sort=Sort.NEWEST, count=PAGE_SIZE,
                                       continuation_token=token)
                break
            except Exception as err:  # network hiccup or Play Store throttling
                print(f"  {name}: request failed ({err}); retry {attempt + 1}/3")
                time.sleep(5 * (attempt + 1))
        else:
            print(f"  {name}: giving up after 3 failed retries; saving what we have")
            break

        pages += 1
        if not batch:
            break

        reached_cutoff = False
        for r in batch:
            total_read += 1
            if r["at"] < cutoff:
                reached_cutoff = True
                continue
            if r["reviewId"] in seen_ids:   # duplicates can appear across pages
                continue
            seen_ids.add(r["reviewId"])

            month = r["at"].strftime("%Y-%m")
            seen_per_month[month] += 1
            row = {k: r.get(k) for k in KEEP_COLUMNS}
            row["has_reply"] = r.get("replyContent") is not None

            # Reservoir sampling: every review in this month ends up with
            # an equal chance of being kept, however many there are.
            res = reservoirs[month]
            if len(res) < PER_MONTH:
                res.append(row)
            else:
                j = rng.randrange(seen_per_month[month])
                if j < PER_MONTH:
                    res[j] = row

        oldest = batch[-1]["at"].date()
        print(f"  {name}: page {pages}, read {total_read:,}, oldest so far {oldest}")
        if reached_cutoff or token is None:
            break
        time.sleep(PAUSE_SECONDS)

    rows = [row for month_rows in reservoirs.values() for row in month_rows]
    df = pd.DataFrame(rows, columns=KEEP_COLUMNS + ["has_reply"])
    df.insert(0, "app", name)
    df.insert(1, "app_id", app_id)
    df.insert(2, "category", category)
    df["month"] = pd.to_datetime(df["at"]).dt.strftime("%Y-%m")

    summary = pd.DataFrame({
        "app": name,
        "month": sorted(seen_per_month),
        "reviews_seen": [seen_per_month[m] for m in sorted(seen_per_month)],
        "reviews_kept": [len(reservoirs[m]) for m in sorted(seen_per_month)],
    })
    return df, summary


def main():
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--apps", nargs="+", choices=APPS, default=list(APPS),
                        help="which apps to scrape (default: all)")
    parser.add_argument("--test", action="store_true",
                        help="fetch only 1 page per app and save nothing")
    parser.add_argument("--force", action="store_true",
                        help="re-scrape apps that already have a CSV")
    args = parser.parse_args()

    RAW_DIR.mkdir(parents=True, exist_ok=True)
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    cutoff = datetime.now() - timedelta(days=round(MONTHS_BACK * 30.44))
    print(f"Collecting reviews from {cutoff.date()} onward, up to {PER_MONTH} per app per month.")

    summaries = []
    for name in args.apps:
        app_id, category = APPS[name]
        out = RAW_DIR / f"{name}.csv"
        if out.exists() and not args.force and not args.test:
            print(f"{name}: {out.name} already exists, skipping (use --force to redo)")
            continue

        print(f"{name} ({app_id})")
        df, summary = scrape_app(name, app_id, category, cutoff, test=args.test)
        if args.test:
            print(f"  TEST OK: {len(df)} reviews in first page sample; nothing saved.\n")
            continue
        df.to_csv(out, index=False)
        summaries.append(summary)
        print(f"  saved {len(df):,} reviews to data/raw/{out.name}\n")

    if summaries:
        summary_path = PROCESSED_DIR / "scrape_summary.csv"
        new = pd.concat(summaries)
        if summary_path.exists():   # keep rows for apps not scraped this time
            old = pd.read_csv(summary_path)
            new = pd.concat([old[~old["app"].isin(new["app"])], new])
        new.to_csv(summary_path, index=False)
        print(f"Counts-only summary written to data/processed/{summary_path.name}")
        print(new.groupby("app")[["reviews_seen", "reviews_kept"]].sum())


if __name__ == "__main__":
    main()
