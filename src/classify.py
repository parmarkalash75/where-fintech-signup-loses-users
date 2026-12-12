"""Train a simple classifier on the 300 labelled reviews and
use it to tag all 2,473 complaint reviews (NLP-ready, rated 1-3 stars).

Method: TF-IDF features (words + 2-word phrases, plus 3-5 letter chunks that cope
with typos and Hinglish spellings) fed into logistic regression. Classes are
weighted so rare stages are not ignored. Quality is checked with 5-fold
cross-validation: each review is predicted by a model that never saw it.

Three things are predicted:
  funnel   yes/no: is the complaint about sign-up/KYC (stages S1-S5)?
  stage    S0, S1, S2 (S2a+S2b merged: 13 examples), S3, S4, S5, S6, S7, S8
  issue    issue_1: none, I1-I8

For the 300 labelled reviews the vote label is kept (source = "label");
the other 2,173 get the model's guess (source = "model").

Privacy: never prints or writes review text. Outputs are tags, ids and counts:
  outputs/classify_cv_summary.csv     accuracy, macro-F1 vs simple baselines
  outputs/classify_cv_by_class.csv    precision / recall / F1 per class
  outputs/classify_cv_confusion_*.csv confusion matrices (counts)
  outputs/classified_tags.csv         one row per complaint review: tags + confidence
  outputs/classify_stage_counts.csv   stage counts by app (count and probability-sum)

Usage: python src/classify.py [reviews_clean.csv] [labels_gold.csv] [outputs_dir]
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.sparse import hstack
from sklearn.feature_extraction.text import ENGLISH_STOP_WORDS, TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, confusion_matrix, f1_score, precision_recall_fscore_support
from sklearn.model_selection import StratifiedKFold

IN = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("data/processed/reviews_clean.csv")
GOLD = Path(sys.argv[2]) if len(sys.argv) > 2 else Path("data/labels_gold.csv")
OUT = Path(sys.argv[3]) if len(sys.argv) > 3 else Path("outputs")
OUT.mkdir(exist_ok=True)
SEED = 42
FUNNEL = {"S1", "S2", "S3", "S4", "S5"}

# App names would let the model learn "which app" instead of "what went wrong".
# Sentiment words are KEPT here (unlike the topic-model step): they help spot S0 "pure anger" reviews.
APP_WORDS = "kissht kreditbee moneyview money view onecard card groww powerup".split()
STOP = list(ENGLISH_STOP_WORDS.union(APP_WORDS) - {"not", "no", "never", "without"})


def features(train_text, all_text):
    word = TfidfVectorizer(lowercase=True, stop_words=STOP, ngram_range=(1, 2), min_df=2, sublinear_tf=True)
    char = TfidfVectorizer(lowercase=True, analyzer="char_wb", ngram_range=(3, 5), min_df=2, sublinear_tf=True)
    word.fit(train_text)
    char.fit(train_text)
    return lambda t: hstack([word.transform(t), char.transform(t)]).tocsr()


def model():
    return LogisticRegression(C=4.0, class_weight="balanced", max_iter=5000)


def cross_validate(text, y, app):
    """Out-of-fold predictions; features are re-fitted inside each fold (no leakage)."""
    skf = StratifiedKFold(n_splits=5, shuffle=True, random_state=SEED)
    pred = np.empty(len(y), dtype=object)
    app_pred = np.empty(len(y), dtype=object)
    for tr, te in skf.split(text, y):
        f = features(text[tr], text)
        pred[te] = model().fit(f(text[tr]), y[tr]).predict(f(text[te]))
        # Baseline 2: guess each app's most common label (uses no text at all)
        mode = pd.Series(y[tr]).groupby(app[tr]).agg(lambda s: s.mode().iloc[0])
        overall = pd.Series(y[tr]).mode().iloc[0]
        app_pred[te] = [mode.get(a, overall) for a in app[te]]
    majority = pd.Series(y).mode().iloc[0]
    return pred, app_pred, majority


def main():
    df = pd.read_csv(IN)
    base = df[df["nlp_ready"] & (df["score"] <= 3)].copy().reset_index(drop=True)
    gold = pd.read_csv(GOLD)
    gold["stage"] = gold["stage"].replace({"S2a": "S2", "S2b": "S2"})
    gold["funnel"] = gold["stage"].isin(FUNNEL).map({True: "funnel", False: "post_signup"})
    gold = gold.merge(base[["reviewId", "text"]], on="reviewId", how="inner")

    targets = {
        "funnel": gold["stage"] != "uncertain",
        "stage": gold["stage"] != "uncertain",
        "issue": ~gold["issue_1"].isin(["uncertain"]),
    }
    col = {"funnel": "funnel", "stage": "stage", "issue": "issue_1"}

    summary, by_class = [], []
    preds = base[["reviewId", "app", "score", "month"]].copy()
    for name, keep in targets.items():
        g = gold[keep]
        text, y, app = g["text"].fillna("").values, g[col[name]].values, g["app"].values
        cv_pred, app_pred, majority = cross_validate(text, y, app)
        labels = sorted(set(y))
        summary.append({
            "target": name, "n_labelled": len(y), "n_classes": len(labels),
            "model_accuracy": round(accuracy_score(y, cv_pred), 3),
            "model_macro_f1": round(f1_score(y, cv_pred, average="macro"), 3),
            "baseline_majority_accuracy": round((y == majority).mean(), 3),
            "baseline_majority_label": majority,
            "baseline_app_only_accuracy": round(accuracy_score(y, app_pred), 3),
            "baseline_app_only_macro_f1": round(f1_score(y, app_pred, average="macro"), 3),
        })
        p, r, f, s = precision_recall_fscore_support(y, cv_pred, labels=labels, zero_division=0)
        by_class += [{"target": name, "class": c, "n_true": int(si), "precision": round(pi, 2),
                      "recall": round(ri, 2), "f1": round(fi, 2)} for c, pi, ri, fi, si in zip(labels, p, r, f, s)]
        cm = pd.DataFrame(confusion_matrix(y, cv_pred, labels=labels), index=[f"true_{c}" for c in labels],
                          columns=[f"pred_{c}" for c in labels])
        cm.to_csv(OUT / f"classify_cv_confusion_{name}.csv")

        # Final model: train on all labelled rows, tag every complaint review.
        f_all = features(text, base["text"])
        m = model().fit(f_all(text), y)
        proba = m.predict_proba(f_all(base["text"].fillna("").values))
        preds[f"{name}_pred"] = m.classes_[proba.argmax(1)]
        preds[f"{name}_conf"] = proba.max(1).round(3)
        for i, c in enumerate(m.classes_):
            if name in ("funnel", "stage"):
                preds[f"p_{name}_{c}"] = proba[:, i].round(4)

    # Labelled rows keep their vote label.
    lab = gold.set_index("reviewId")
    is_lab = preds["reviewId"].isin(lab.index)
    preds["source"] = np.where(is_lab, "label", "model")
    for name in targets:
        ok = is_lab & preds["reviewId"].map(lab[col[name]]).ne("uncertain")
        preds.loc[ok, f"{name}_pred"] = preds.loc[ok, "reviewId"].map(lab[col[name]])
    preds.to_csv(OUT / "classified_tags.csv", index=False)

    s = pd.DataFrame(summary)
    s.to_csv(OUT / "classify_cv_summary.csv", index=False)
    pd.DataFrame(by_class).to_csv(OUT / "classify_cv_by_class.csv", index=False)

    # Stage counts per app, two rough ways. Hard counts UNDER-count rare stages
    # (the model rarely guesses S3/S5). Probability sums OVER-count them (class
    # weighting pushes some probability onto rare stages for every review).
    # The truth is likely in between; the validation step corrects with the confusion matrix.
    stages = sorted(preds["stage_pred"].unique())
    cnt = pd.crosstab(preds["app"], preds["stage_pred"], margins=True, margins_name="all")
    psum = preds.groupby("app")[[f"p_stage_{c}" for c in stages if f"p_stage_{c}" in preds]].sum()
    psum.loc["all"] = psum.sum()
    psum.columns = [c.replace("p_stage_", "psum_") for c in psum.columns]
    out = cnt.join(psum.round(1))
    out["funnel_share_count"] = (preds.assign(f=preds["funnel_pred"] == "funnel").groupby("app")["f"].mean()
                                 .reindex(out.index)).fillna((preds["funnel_pred"] == "funnel").mean()).round(3)
    out.to_csv(OUT / "classify_stage_counts.csv")

    print(s.to_string(index=False))
    print()
    print(pd.DataFrame(by_class).to_string(index=False))
    print()
    print(out.to_string())
    # Low confidence: below 0.65 for the yes/no funnel model, below 0.5 for 9-way models.
    print("\nlow-confidence share, model rows only:")
    m_rows = preds[preds.source == "model"]
    for name in targets:
        cut = 0.65 if name == "funnel" else 0.5
        print(f"  {name} (conf < {cut}): {(m_rows[f'{name}_conf'] < cut).mean():.0%}")


if __name__ == "__main__":
    main()
