"""Validate the final complaint tags and put honest error bars on the findings.

Inputs (tags only, no review text):
  outputs/final_tags.csv        final tag per review (vote for 298, labeller D for 2,175)
  data/labels_gold.csv          3-labeller vote for 300 reviews + my blind 60
  data/labels_ai/labeller_D_all.csv   labeller D's blind tags for all 2,473

What it does, in plain English:
  1. Scores labeller D against the 3-labeller vote on the 298 hidden-check reviews:
     precision, recall and F1 per stage / issue / new-vs-existing, plus the confusion matrix.
  2. Looks at where my blind 60 disagree with the AI labels, and how much of it is
     "no detail (S0) vs a stage" (a codebook-rule issue fixed in v1.1).
  3. Corrects the stage shares for D's known mistakes (using the confusion matrix) and
     bootstraps a 95% interval that includes both sampling error and label error.
  4. Does the same for the headline "where do new users get stuck" shares.
  5. Human-reading scenario: what the funnel share would be if every AI funnel tag were
     re-read the way I read the blind 60.

Needs pandas + numpy only. Runs on the Mac: python src/validate.py
"""
from math import sqrt
from pathlib import Path

import numpy as np
import pandas as pd

OUT = Path("outputs")
FUNNEL = ["S1", "S2a", "S2b", "S3", "S4", "S5"]
STAGES = ["S0", "S1", "S2a", "S2b", "S3", "S4", "S5", "S6", "S7", "S8"]
NEW_STAGES = ["S2a", "S3", "S4", "S5", "other"]
B = 2000
rng = np.random.default_rng(42)


def kappa(a, b):
    a, b = pd.Series(a).reset_index(drop=True), pd.Series(b).reset_index(drop=True)
    po = (a == b).mean()
    pa, pb = a.value_counts(normalize=True), b.value_counts(normalize=True)
    pe = sum(pa.get(c, 0) * pb.get(c, 0) for c in set(pa.index) | set(pb.index))
    return round((po - pe) / (1 - pe), 3) if pe < 1 else float("nan")


def wilson(k, n, z=1.96):
    if n == 0:
        return (0.0, 0.0)
    p = k / n
    c = (p + z * z / (2 * n)) / (1 + z * z / n)
    h = z * sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return round(c - h, 3), round(c + h, 3)


def prf(truth, pred, dim):
    rows = []
    for c in sorted(set(truth) | set(pred)):
        tp = ((pred == c) & (truth == c)).sum()
        p = tp / max((pred == c).sum(), 1)
        r = tp / max((truth == c).sum(), 1)
        f = 2 * p * r / (p + r) if p + r else 0.0
        rows.append((dim, c, int((truth == c).sum()), int((pred == c).sum()), round(p, 2), round(r, 2), round(f, 2)))
    return rows


def correct(d_labels, cal_d, cal_v, classes):
    """Expected true counts: each D label i is split by P(vote = j | D = i) from the calibration set."""
    ct = pd.crosstab(np.asarray(cal_d), np.asarray(cal_v)).reindex(index=classes, columns=classes, fill_value=0)
    m = ct.div(ct.sum(axis=1), axis=0)
    for c in classes:  # a D class never seen in calibration: trust it as is
        if ct.loc[c].sum() == 0:
            m.loc[c] = 0.0
            m.loc[c, c] = 1.0
    n_d = d_labels.value_counts().reindex(classes, fill_value=0)
    return n_d @ m


def main():
    f = pd.read_csv(OUT / "final_tags.csv")
    g = pd.read_csv("data/labels_gold.csv")
    d = pd.read_csv("data/labels_ai/labeller_D_all.csv")
    cal = g.merge(d[["reviewId", "stage", "issue_1", "new_or_existing"]], on="reviewId", suffixes=("_v", "_d"))
    cal = cal[cal.stage_v != "uncertain"].reset_index(drop=True)

    # 1. Precision / recall / F1 of D against the vote
    rows = prf(cal.stage_v, cal.stage_d, "stage")
    rows += prf(cal.stage_v.isin(FUNNEL).map({True: "funnel", False: "post_signup"}),
                cal.stage_d.isin(FUNNEL).map({True: "funnel", False: "post_signup"}), "funnel")
    ci = cal[cal.issue_1_v != "uncertain"]
    rows += prf(ci.issue_1_v, ci.issue_1_d, "issue_1")
    rows += prf(cal.new_or_existing_v, cal.new_or_existing_d, "new_or_existing")
    pd.DataFrame(rows, columns=["dimension", "class", "n_vote", "n_D", "precision", "recall", "f1"]).to_csv(
        OUT / "validation_by_class.csv", index=False)
    pd.crosstab(cal.stage_v.rename("vote"), cal.stage_d.rename("D")).to_csv(OUT / "validation_confusion_stage.csv")

    # 2. My blind 60 vs the AI vote
    h = g[g.human_stage.notna() & (g.stage != "uncertain")]
    both_detail = h[(h.stage != "S0") & (h.human_stage != "S0")]
    kf = lambda s: s.isin(FUNNEL)
    hum = [
        ("stage, all", len(h), kappa(h.stage, h.human_stage), round((h.stage == h.human_stage).mean(), 3)),
        ("stage, both gave a detail stage (no S0)", len(both_detail), kappa(both_detail.stage, both_detail.human_stage),
         round((both_detail.stage == both_detail.human_stage).mean(), 3)),
        ("funnel yes/no", len(h), kappa(kf(h.stage), kf(h.human_stage)), round((kf(h.stage) == kf(h.human_stage)).mean(), 3)),
        ("new_or_existing", len(h), kappa(h.new_or_existing, h.human_new_or_existing),
         round((h.new_or_existing == h.human_new_or_existing).mean(), 3)),
        ("disagreements that are S0 vs a stage", int((h.stage != h.human_stage).sum()),
         int(((h.stage != h.human_stage) & ((h.stage == "S0") | (h.human_stage == "S0"))).sum()), None),
    ]
    pd.DataFrame(hum, columns=["check", "n", "kappa_or_count", "raw_agreement"]).to_csv(OUT / "validation_human60.csv", index=False)
    pd.crosstab(h.stage.rename("vote"), h.human_stage.rename("human")).to_csv(OUT / "validation_confusion_human60.csv")

    # 3. Corrected stage shares with a bootstrap that includes label error
    dpart = f[f.source == "llm_D"].stage
    vpart = f[f.source != "llm_D"].stage
    N = len(f)

    def est(dl, vl, cd, cv):
        tot = correct(dl, cd, cv, STAGES) + vl.value_counts().reindex(STAGES, fill_value=0)
        return tot / tot.sum()

    point = est(dpart, vpart, cal.stage_d, cal.stage_v)
    boots = []
    for _ in range(B):
        ic = rng.integers(0, len(cal), len(cal))
        idx = rng.integers(0, N, N)
        s = f.iloc[idx].reset_index(drop=True)
        boots.append(est(s[s.source == "llm_D"].stage, s[s.source != "llm_D"].stage,
                         cal.stage_d.iloc[ic].to_numpy(), cal.stage_v.iloc[ic].to_numpy()))
    bt = pd.DataFrame(boots)
    raw = f.stage.value_counts().reindex(STAGES, fill_value=0)
    res = []
    for s in STAGES:
        lo, hi = wilson(raw[s], N)
        res.append((s, int(raw[s]), round(raw[s] / N, 3), lo, hi, round(point[s], 3),
                    round(bt[s].quantile(0.025), 3), round(bt[s].quantile(0.975), 3)))
    fr = bt[FUNNEL].sum(axis=1)
    lo, hi = wilson(raw[FUNNEL].sum(), N)
    res.append(("FUNNEL S1-S5", int(raw[FUNNEL].sum()), round(raw[FUNNEL].sum() / N, 3), lo, hi,
                round(point[FUNNEL].sum(), 3), round(fr.quantile(0.025), 3), round(fr.quantile(0.975), 3)))
    pd.DataFrame(res, columns=["stage", "count", "raw_share", "wilson_low", "wilson_high", "corrected_share",
                               "boot_low", "boot_high"]).to_csv(OUT / "validation_corrected_shares.csv", index=False)

    # 4. New users: where they get stuck. Sampling interval (Wilson) + label-error bootstrap
    #    (resample the 298 check rows; a review counts as "new user at stage X" only if D and the vote
    #    agree that often, i.e. we scale each D new-user stage count by D's precision for that stage+new tag)
    def new_mix(df):
        nu = df[df.new_or_existing == "new"]
        st = nu.stage.where(nu.stage.isin(NEW_STAGES[:-1]), "other")
        return st.value_counts().reindex(NEW_STAGES, fill_value=0)

    def prec_new(c):
        out = {}
        for s in NEW_STAGES[:-1]:
            pred = (c.stage_d == s) & (c.new_or_existing_d == "new")
            ok = pred & (c.stage_v == s) & (c.new_or_existing_v == "new")
            out[s] = ok.sum() / pred.sum() if pred.sum() else np.nan
        return out

    newrows = []
    for label, sub in [("all apps", f), ("excl OneCard", f[f.app != "onecard"])]:
        mix = new_mix(sub)
        n_new = int(mix.sum())
        pr = prec_new(cal)
        bs = []
        for _ in range(B):
            c = cal.iloc[rng.integers(0, len(cal), len(cal))].reset_index(drop=True)
            p = prec_new(c)
            s = sub.iloc[rng.integers(0, len(sub), len(sub))].reset_index(drop=True)
            m = new_mix(s).astype(float)
            for k in NEW_STAGES[:-1]:
                if not np.isnan(p[k]):
                    dshare = ((s.source == "llm_D") & (s.stage == k) & (s.new_or_existing == "new")).sum()
                    m[k] = m[k] - dshare + dshare * p[k]
            bs.append(m / m.sum())
        bs = pd.DataFrame(bs)
        for s in NEW_STAGES:
            lo, hi = wilson(mix[s], n_new)
            newrows.append((label, s, int(mix[s]), n_new, round(mix[s] / n_new, 3), lo, hi,
                            round(pr.get(s, np.nan), 2) if s in pr else None,
                            round(bs[s].quantile(0.025), 3), round(bs[s].quantile(0.975), 3)))
    pd.DataFrame(newrows, columns=["group", "stage", "count", "n_new", "share", "wilson_low", "wilson_high",
                                   "D_precision_new_at_stage", "boot_low_label_error", "boot_high_label_error"]).to_csv(
        OUT / "validation_new_user_shares.csv", index=False)

    # 5. Human-reading scenario for the funnel share
    hv = kf(h.stage).to_numpy()
    hk = kf(h.human_stage).to_numpy()
    def scen(hv, hk):
        p_ff = hk[hv].mean() if hv.sum() else np.nan      # I say funnel | AI says funnel
        p_nf = hk[~hv].mean() if (~hv).sum() else np.nan  # I say funnel | AI says not
        share = kf(f.stage).mean()
        return share * p_ff + (1 - share) * p_nf, p_ff, p_nf
    sp, pff, pnf = scen(hv, hk)
    sb = [scen(hv[i], hk[i])[0] for i in (rng.integers(0, len(hv), len(hv)) for _ in range(B))]
    pd.DataFrame([("AI tags (final)", round(kf(f.stage).mean(), 3), None, None),
                  ("re-read like my blind 60", round(sp, 3), round(np.nanquantile(sb, 0.025), 3),
                   round(np.nanquantile(sb, 0.975), 3))],
                 columns=["reading", "funnel_share", "boot_low", "boot_high"]).assign(
        note=f"P(human funnel | AI funnel)={pff:.2f}, P(human funnel | AI not)={pnf:.2f}, n={len(h)}").to_csv(
        OUT / "validation_funnel_human_scenario.csv", index=False)


if __name__ == "__main__":
    main()
