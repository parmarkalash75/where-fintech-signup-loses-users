"""Discover complaint themes in the cleaned reviews.

Method: TF-IDF (word and 2-word-phrase weights) + NMF (non-negative matrix
factorisation), which splits the reviews into K themes, each described by its
top keywords. Runs on NLP-ready reviews rated 1-3 stars (the complaints).

Privacy: this script never prints or writes review text. Outputs are only
keywords and counts:
  outputs/topics_k{K}_keywords.csv   top keywords per theme
  outputs/topics_by_app.csv          reviews per theme per app (chosen K)
  outputs/seed_tag_counts.csv        keyword counts for the walkthrough step seed tags

Usage: python src/topics.py [path/to/reviews_clean.csv] [outputs_dir]
"""
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.decomposition import NMF
from sklearn.feature_extraction.text import ENGLISH_STOP_WORDS, TfidfVectorizer

IN = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("data/processed/reviews_clean.csv")
OUT = Path(sys.argv[2]) if len(sys.argv) > 2 else Path("outputs")
OUT.mkdir(exist_ok=True)

K_TRY = [8, 12, 16]
K_CHOSEN = 16  # picked after reading the keyword lists
SEED = 42

# Words that carry no complaint meaning here: app names, filler, common Hinglish,
# And pure sentiment words ("worst", "bad"), which otherwise form themes of their
# Own that say how angry people are but not what went wrong (seen in run 1).
EXTRA_STOP = """
app apps application kissht kreditbee moneyview money view onecard card groww powerup
please pls plz guys dont don't didn't doesn't im i'm ive i've just really also even
hai hain ka ki ke ko se me mein mai main ho ye yeh kya kar karo raha rahi nahi
bhi to ek aur par tha thi hi na ne liye wala wali nhi mera mujhe aap
don didn doesn isn ve ll
worst bad good nice poor pathetic experience waste useless fake fraud
""".split()
STOP = list(ENGLISH_STOP_WORDS.union(EXTRA_STOP) - {"not", "no", "never", "without"})

# Seed tags: simple keyword patterns, used only to count mentions.
SEEDS = {
    "otp_login": r"\botp\b|log ?in|sign ?in|verification code",
    "email_deadend": r"\bemail\b|\bmail\b",
    "consent_permissions": r"permission|consent|contacts?\b|access to",
    "rejection_no_reason": r"reject|not eligible|ineligible|declined",
    "kyc_documents": r"\bkyc\b|aadhaa?r|\bpan\b|selfie|video kyc|document",
    "bank_mandate": r"mandate|e-?nach|autopay|bank account|penny",
}

# Funnel stage, by keyword (rough, for sizing the codebook; the labelling step labels properly).
STAGES = {
    "1_install_open": r"not opening|unable to open|can't open|cannot open|crash|stuck|loading|install",
    "2_signup_verify": r"\botp\b|sign ?up|register|log ?in|verif|mobile number|\bsim\b|email",
    "3_kyc_docs": r"\bkyc\b|aadhaa?r|\bpan\b|selfie|document|video kyc|digilocker",
    "4_eligibility_offer": r"reject|eligib|approv|credit limit|limit|offer|cibil|credit score",
    "5_mandate_disburse": r"mandate|nach|autopay|disburs|bank account|penny",
    "6_repay_charges": r"\bemi\b|charges|interest|fee|repay|late|penalty|payment",
    "7_support": r"customer care|support|no response|ticket|call|helpline",
}


def main():
    df = pd.read_csv(IN)
    df = df[df["nlp_ready"] & (df["score"] <= 3)].copy()
    text = df["text"].fillna("").str.lower()
    print(f"Complaint reviews (NLP-ready, 1-3 stars): {len(df)}")
    print(df.groupby("app").size().to_string())

    # Seed-tag counts (counts only).
    rows = []
    for tag, pat in SEEDS.items():
        hit = text.str.contains(pat, flags=re.I, regex=True)
        for app, g in hit.groupby(df["app"]):
            rows.append({"tag": tag, "app": app, "mentions": int(g.sum()), "base": len(g)})
        rows.append({"tag": tag, "app": "ALL", "mentions": int(hit.sum()), "base": len(hit)})
    pd.DataFrame(rows).to_csv(OUT / "seed_tag_counts.csv", index=False)

    st = pd.DataFrame({k: text.str.contains(p, flags=re.I, regex=True) for k, p in STAGES.items()})
    st["app"] = df["app"].values
    stage_tab = st.groupby("app").mean().T.round(3)
    stage_tab["ALL"] = st.drop(columns="app").mean().round(3)
    stage_tab.loc["base_n"] = list(st.groupby("app").size()) + [len(st)]
    stage_tab.to_csv(OUT / "stage_keyword_share.csv")
    print("\nShare of complaint reviews mentioning each stage (keyword match; can overlap):")
    print(stage_tab.to_string())

    vec = TfidfVectorizer(stop_words=STOP, ngram_range=(1, 2), min_df=5, max_df=0.4,
                          token_pattern=r"(?u)\b[a-z][a-z]+\b", sublinear_tf=True)
    X = vec.fit_transform(text)
    vocab = np.array(vec.get_feature_names_out())
    print(f"Vocabulary: {len(vocab)} words/phrases")

    for k in K_TRY:
        nmf = NMF(n_components=k, init="nndsvda", random_state=SEED, max_iter=500)
        W = nmf.fit_transform(X)
        H = nmf.components_
        top = [", ".join(vocab[np.argsort(h)[::-1][:12]]) for h in H]
        assign = W.argmax(axis=1)
        assign[W.max(axis=1) == 0] = -1  # review matched no theme
        sizes = pd.Series(assign).value_counts()
        kw = pd.DataFrame({"topic": range(k), "n_reviews": [int(sizes.get(t, 0)) for t in range(k)],
                           "top_keywords": top})
        kw.to_csv(OUT / f"topics_k{k}_keywords.csv", index=False)
        print(f"\n=== K={k} (unassigned: {int(sizes.get(-1, 0))}) ===")
        for _, r in kw.iterrows():
            print(f"T{r.topic:>2} n={r.n_reviews:>4}  {r.top_keywords}")
        if k == K_CHOSEN:
            df["topic"] = assign
            tab = pd.crosstab(df["topic"], df["app"], margins=True)
            tab.to_csv(OUT / "topics_by_app.csv")


if __name__ == "__main__":
    main()
