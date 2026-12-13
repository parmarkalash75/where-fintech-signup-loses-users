"""Clean the scraped Play Store reviews.

Plain-English summary
---------------------
Input : data/raw/<app>.csv (15,097 reviews, never committed).
Output: data/processed/reviews_clean.csv  (scrubbed text, NEVER committed: gitignored)
        data/processed/cleaning_counts.csv (counts only, safe to commit)
        data/processed/pii_counts.csv      (how many personal-data items were masked, counts only)
        outputs/ratings_by_month.csv       (average stars and % 1-star by app and month)
        outputs/ratings_by_month.png       (chart of the above)

Steps
 1. Remove true duplicates (same review ID) and empty reviews.
 2. Flag copy-paste text duplicates inside an app ("good app", "nice"). They stay in the
    rating numbers (each is a real person's star rating) but are left out of topic modelling,
    where 300 copies of "nice app" would drown out the real complaints.
 3. Language: reviews were scraped with lang="en", which already includes Hinglish written in
    English letters. We keep English and Hinglish, and set aside text that is mostly another
    script (e.g. Devanagari) or has no letters at all (emoji only).
 4. Scrub personal data: emails, phone numbers, PAN, Aadhaar-like numbers, UPI IDs, @handles, long
    (8+ digit) account/loan numbers, links, and names after "my name is" / "mera naam". Each is replaced
    by a tag like [PHONE]. Rule-based, so it can miss things.
 5. Flag partial months: the window is 7 Dec 2025 to 5 Dec 2026, so Dec 2025 (25 days) and
    Dec 2026 (5 days) are partial. Partial-month samples are still random, but Dec 2026 is too
    short to call a trend, so it is left out of the ratings chart.
 6. Mark which reviews are ready for NLP: English/Hinglish, not a text duplicate, 4+ words.

Run: python3 src/clean.py
"""
import glob
import re
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw"
PROC = ROOT / "data" / "processed"
OUT = ROOT / "outputs"

# Common Hindi words written in English letters. Two or more hits = Hinglish.
HINGLISH = set("""
hai hain nahi nahin nhi kya kyu kyun kyon bahut bhut bohot accha acha achha bekar bakwas
mera meri mere mujhe mujh hum humne maine aap apna apne kar karo karna kiya kiye raha rahi
rhe hota hoti hua hui gaya gayi diya liya ho jata jati sab kuch koi kab kaise kaisa paisa
paise lekin aur bhi wala wali wale tha thi the se ko ka ki ke par pe toh to yeh ye woh wo
""".split())
# "to", "the", "se", "ko"... are ambiguous with English, so they never count on their own.
AMBIGUOUS = {"to", "the", "ho", "ye", "se", "ko", "ka", "ki", "ke", "par", "pe", "kar", "hum", "aur"}
STRONG_HINGLISH = HINGLISH - AMBIGUOUS

PII_PATTERNS = [
    # order matters: email and UPI before plain numbers
    ("EMAIL", re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")),
    ("UPI", re.compile(r"\b[\w.-]{2,}@(?:ok\w+|ybl|ibl|axl|paytm|upi|apl|icici|sbi|hdfcbank|axisbank|kotak|yesbank|freecharge|jio|airtel|fbl|naviaxis|superyes)\b", re.I)),
    ("URL", re.compile(r"(?:https?://|www\.)\S+", re.I)),
    ("PAN", re.compile(r"\b[A-Z]{5}[0-9]{4}[A-Z]\b", re.I)),
    ("AADHAAR", re.compile(r"\b\d{4}[ -]?\d{4}[ -]?\d{4}\b")),
    ("PHONE", re.compile(r"(?:\+?91[ -]?)?\b[6-9]\d{4}[ -]?\d{5}\b")),
    ("ACCOUNT_NO", re.compile(r"\b[A-Z]{0,4}\d{8,18}\b", re.I)),
    ("HANDLE", re.compile(r"(?<!\w)@\w+")),
]
# Names: only after a lead-in phrase. Errs towards masking too much, which is the safe direction.
NAME_PAT = re.compile(r"\b(my name is|my name|mera naam|mera name|i am mr\.?|i am mrs\.?|i am ms\.?|this is mr\.?)\s+([a-z]+(?:\s[a-z]+)?)", re.I)


def scrub(text, counter):
    for tag, pat in PII_PATTERNS:
        text, n = pat.subn(f"[{tag}]", text)
        counter[tag] = counter.get(tag, 0) + n
    text, n = NAME_PAT.subn(lambda mt: f"{mt.group(1)} [NAME]", text)
    counter["NAME"] = counter.get("NAME", 0) + n
    return text


def language(text):
    letters = [c for c in text if c.isalpha()]
    if len(letters) < 2:
        return "no_text"
    latin = sum(1 for c in letters if c.isascii())
    if latin / len(letters) < 0.5:
        return "other_script"
    words = re.findall(r"[a-z]+", text.lower())
    strong = sum(1 for w in words if w in STRONG_HINGLISH)
    any_hit = sum(1 for w in words if w in HINGLISH)
    if strong >= 1 and any_hit >= 2:
        return "hinglish"
    return "english"


def main():
    df = pd.concat([pd.read_csv(f) for f in sorted(glob.glob(str(RAW / "*.csv")))], ignore_index=True)
    steps = [("raw reviews", len(df))]

    df = df.drop_duplicates("reviewId")
    steps.append(("after removing duplicate review IDs", len(df)))
    df["content"] = df["content"].fillna("").astype(str).str.strip()
    df = df[df["content"] != ""]
    steps.append(("after removing empty reviews", len(df)))

    # personal data first, so nothing downstream ever sees it
    counter = {}
    df["text"] = [scrub(t, counter) for t in df["content"]]
    df = df.drop(columns=["content"])
    df["had_pii"] = df["text"].str.contains(r"\[(?:EMAIL|UPI|URL|PAN|AADHAAR|PHONE|ACCOUNT_NO|HANDLE|NAME)\]")

    df["lang"] = df["text"].map(language)
    norm = df["text"].str.lower().str.replace(r"[^a-z0-9 ]", "", regex=True).str.split().str.join(" ")
    df["is_text_dup"] = df.assign(n=norm).duplicated(["app", "n"])
    df["n_words"] = df["text"].str.split().str.len()

    df["date"] = pd.to_datetime(df["at"])
    df["partial_month"] = df["month"].isin(["2025-12", "2026-12"])
    df["nlp_ready"] = df["lang"].isin(["english", "hinglish"]) & ~df["is_text_dup"] & (df["n_words"] >= 4)

    keep = ["app", "category", "reviewId", "month", "date", "score", "thumbsUpCount", "appVersion",
            "has_reply", "text", "lang", "n_words", "is_text_dup", "had_pii", "partial_month", "nlp_ready"]
    df = df[keep].sort_values(["app", "date"])
    PROC.mkdir(parents=True, exist_ok=True)
    df.to_csv(PROC / "reviews_clean.csv", index=False)

    # ---- counts only (safe to commit) ----
    steps += [
        ("of which English", int((df.lang == "english").sum())),
        ("of which Hinglish", int((df.lang == "hinglish").sum())),
        ("of which other script (set aside)", int((df.lang == "other_script").sum())),
        ("of which no letters, e.g. emoji only (set aside)", int((df.lang == "no_text").sum())),
        ("copy-paste text duplicates within an app (kept for ratings, not NLP)", int(df.is_text_dup.sum())),
        ("under 4 words (kept for ratings, not NLP)", int((df.n_words < 4).sum())),
        ("reviews with any personal data masked", int(df.had_pii.sum())),
        ("NLP-ready reviews", int(df.nlp_ready.sum())),
    ]
    pd.DataFrame(steps, columns=["step", "reviews"]).to_csv(PROC / "cleaning_counts.csv", index=False)
    pd.DataFrame(sorted(counter.items()), columns=["pii_type", "items_masked"]).to_csv(PROC / "pii_counts.csv", index=False)

    by_app = df.groupby("app").agg(
        reviews=("reviewId", "size"),
        nlp_ready=("nlp_ready", "sum"),
        hinglish_share=("lang", lambda s: round((s == "hinglish").mean(), 3)),
        text_dup_share=("is_text_dup", lambda s: round(s.mean(), 3)),
        median_words=("n_words", "median"),
        mean_stars=("score", lambda s: round(s.mean(), 2)),
        one_star_share=("score", lambda s: round((s == 1).mean(), 3)),
    )
    by_app.to_csv(PROC / "cleaning_by_app.csv")

    # ---- first look: ratings over time ----
    m = df.groupby(["app", "month"]).agg(
        reviews=("score", "size"),
        mean_stars=("score", "mean"),
        one_star_share=("score", lambda s: (s == 1).mean()),
    ).round(3).reset_index()
    m["partial_month"] = m["month"].isin(["2025-12", "2026-12"])
    OUT.mkdir(exist_ok=True)
    m.to_csv(OUT / "ratings_by_month.csv", index=False)

    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    plot = m[m["month"] != "2026-12"]
    fig, ax = plt.subplots(figsize=(10, 5.5))
    for app, g in plot.groupby("app"):
        ax.plot(g["month"], g["one_star_share"] * 100, marker="o", ms=3, lw=1.8, label=app)
    ax.set_ylabel("% of sampled reviews that are 1-star")
    ax.set_title("Share of 1-star reviews by month (up to 200 random reviews per app-month)\n"
                 "Dec 2025 is a partial month; Dec 2026 (5 days) left out", fontsize=11)
    ax.set_ylim(0, 100)
    ax.legend(frameon=False, loc="upper left", bbox_to_anchor=(1.0, 1.0))
    ax.grid(axis="y", alpha=0.3)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    plt.xticks(rotation=45, ha="right")
    fig.tight_layout()
    fig.savefig(OUT / "ratings_by_month.png", dpi=150)

    print(pd.DataFrame(steps, columns=["step", "reviews"]).to_string(index=False))
    print()
    print(pd.DataFrame(sorted(counter.items()), columns=["pii_type", "items_masked"]).to_string(index=False))
    print()
    print(by_app.to_string())


if __name__ == "__main__":
    main()
