"""Final tags for all 2,473 complaint reviews, from the LLM reading each review.

Why: the classifier step word model (src/classify.py) could not learn the rare sign-up
stages (KYC F1 0.00, mandate 0.17, OTP/login 0.44). So a fresh LLM session
read and tagged all 2,473 complaint reviews blind, using codebook v1.1, in
shuffled order (labeller "D", data/labels_ai/labeller_D_all.csv). The 300
already-labelled reviews were mixed in without their labels, as a hidden check.

Final tag = the 2-of-3 vote for the 300 labelled reviews, labeller D for the rest.

Needs only pandas (no review text, no scikit-learn), so it runs on the Mac.
Outputs (tags and counts only):
  outputs/final_label_agreement.csv   D vs vote, vs each labeller, vs my blind 60
  outputs/final_stage_shares.csv      share of complaints per stage, Wilson 95% interval
  outputs/final_funnel_by_app.csv     funnel share per app, Wilson 95% interval
  outputs/final_funnel_new_users.csv  where new users get stuck (stage counts)
  outputs/final_vs_word_model.csv     word model vs D on the 2,173 unlabelled reviews
  outputs/final_tags.csv              one row per review: id, app, score, stage, issue, new/existing, source
Usage: python src/final_labels.py
"""
from math import sqrt
from pathlib import Path

import pandas as pd

D = Path("data/labels_ai/labeller_D_all.csv")
GOLD = Path("data/labels_gold.csv")
WORD = Path("outputs/classified_tags.csv")
OUT = Path("outputs")
FUNNEL = ["S1", "S2a", "S2b", "S3", "S4", "S5"]


def kappa(a, b):
    """Cohen's kappa: agreement beyond what chance alone would give."""
    a, b = pd.Series(a).reset_index(drop=True), pd.Series(b).reset_index(drop=True)
    po = (a == b).mean()
    pa, pb = a.value_counts(normalize=True), b.value_counts(normalize=True)
    pe = sum(pa.get(c, 0) * pb.get(c, 0) for c in set(pa.index) | set(pb.index))
    return round((po - pe) / (1 - pe), 3)


def wilson(k, n, z=1.96):
    """95% interval for a share k/n that behaves well for small counts."""
    if n == 0:
        return (0.0, 0.0)
    p = k / n
    c = (p + z * z / (2 * n)) / (1 + z * z / n)
    h = z * sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return round(c - h, 3), round(c + h, 3)


def main():
    d = pd.read_csv(D)
    g = pd.read_csv(GOLD)

    # 1. How reliable is labeller D? Compare on the 300 it tagged blind.
    m = g.merge(d[["reviewId", "stage", "issue_1", "new_or_existing"]], on="reviewId", suffixes=("_v", "_d"))
    m = m[m["stage_v"] != "uncertain"]
    h = m[m["human_stage"].notna()]
    fun = lambda s: s.isin(FUNNEL)
    mi = m[m["issue_1_v"] != "uncertain"]
    agree = [
        ("D vs vote", "stage", len(m), kappa(m.stage_v, m.stage_d), round((m.stage_v == m.stage_d).mean(), 3)),
        ("D vs vote", "funnel yes/no", len(m), kappa(fun(m.stage_v), fun(m.stage_d)), round((fun(m.stage_v) == fun(m.stage_d)).mean(), 3)),
        ("D vs vote", "issue_1", len(mi), kappa(mi.issue_1_v, mi.issue_1_d), round((mi.issue_1_v == mi.issue_1_d).mean(), 3)),
        ("D vs vote", "new_or_existing", len(m), kappa(m.new_or_existing_v, m.new_or_existing_d), round((m.new_or_existing_v == m.new_or_existing_d).mean(), 3)),
    ] + [(f"D vs labeller {L}", "stage", len(m), kappa(m[f"stage_{L}"], m.stage_d), round((m[f"stage_{L}"] == m.stage_d).mean(), 3)) for L in "ABC"] + [
        ("D vs me blind 60", "stage", len(h), kappa(h.human_stage, h.stage_d), round((h.human_stage == h.stage_d).mean(), 3)),
        ("vote vs me blind 60", "stage", len(h), kappa(h.human_stage, h.stage_v), round((h.human_stage == h.stage_v).mean(), 3)),
    ]
    pd.DataFrame(agree, columns=["comparison", "tag", "n", "kappa", "raw_agreement"]).to_csv(OUT / "final_label_agreement.csv", index=False)

    # 2. Final tags: vote where we have it, D elsewhere.
    f = d.copy()
    f["source"] = "llm_D"
    v = g.set_index("reviewId")
    lab = f["reviewId"].isin(v.index) & f["reviewId"].map(v["stage"]).ne("uncertain")
    for c in ["stage", "issue_1", "new_or_existing"]:
        f.loc[lab, c] = f.loc[lab, "reviewId"].map(v[c])
    f.loc[lab, "source"] = "vote_3_labellers"
    f["funnel"] = f["stage"].isin(FUNNEL)
    f.to_csv(OUT / "final_tags.csv", index=False)

    n = len(f)
    rows = []
    for s, k in f["stage"].value_counts().sort_index().items():
        lo, hi = wilson(k, n)
        rows.append({"stage": s, "count": k, "share": round(k / n, 3), "ci95_low": lo, "ci95_high": hi})
        k_ex = int((f[f.app != "onecard"]["stage"] == s).sum()); n_ex = int((f.app != "onecard").sum())
        rows[-1].update({"share_excl_onecard": round(k_ex / n_ex, 3)})
    k = int(f.funnel.sum()); lo, hi = wilson(k, n)
    rows.append({"stage": "FUNNEL S1-S5", "count": k, "share": round(k / n, 3), "ci95_low": lo, "ci95_high": hi,
                 "share_excl_onecard": round(f[f.app != "onecard"].funnel.mean(), 3)})
    pd.DataFrame(rows).to_csv(OUT / "final_stage_shares.csv", index=False)

    rows = []
    for app, a in f.groupby("app"):
        k, na = int(a.funnel.sum()), len(a)
        lo, hi = wilson(k, na)
        top = a[a.funnel]["stage"].value_counts()
        rows.append({"app": app, "n": na, "funnel": k, "funnel_share": round(k / na, 3), "ci95_low": lo, "ci95_high": hi,
                     "top_funnel_stage": top.index[0] if len(top) else "", "top_stage_count": int(top.iloc[0]) if len(top) else 0,
                     **{s: int((a.stage == s).sum()) for s in FUNNEL}})
    pd.DataFrame(rows).to_csv(OUT / "final_funnel_by_app.csv", index=False)

    nu = f[f.new_or_existing == "new"]
    t = pd.crosstab(nu["stage"], nu["app"], margins=True, margins_name="all")
    t.to_csv(OUT / "final_funnel_new_users.csv")

    if WORD.exists():
        w = pd.read_csv(WORD)
        w = w[w.source == "model"].merge(d[["reviewId", "stage"]], on="reviewId")
        d2 = w["stage"].replace({"S2a": "S2", "S2b": "S2"})
        pd.DataFrame([
            {"tag": "stage (S2 merged)", "n": len(w), "kappa": kappa(d2, w.stage_pred), "raw_agreement": round((d2 == w.stage_pred).mean(), 3)},
            {"tag": "funnel yes/no", "n": len(w), "kappa": kappa(w.stage.isin(FUNNEL), w.funnel_pred == "funnel"),
             "raw_agreement": round((w.stage.isin(FUNNEL) == (w.funnel_pred == "funnel")).mean(), 3)},
        ]).to_csv(OUT / "final_vs_word_model.csv", index=False)

    for p in ["final_label_agreement", "final_stage_shares", "final_funnel_by_app", "final_funnel_new_users", "final_vs_word_model"]:
        print(f"\n== {p}\n" + pd.read_csv(OUT / f"{p}.csv").to_string(index=False))


if __name__ == "__main__":
    main()
