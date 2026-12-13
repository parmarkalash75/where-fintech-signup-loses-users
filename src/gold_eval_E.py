"""Score the AI tags against my 260 human labels, and redo the validation and statistics numbers with label error.

Usage (from the repo root):  python3 src/gold_eval.py

Inputs (tags only are written out; review text is never read):
  data/processed/label_sheet_200.xlsx  my 200 labels (only the label columns are read)
  data/labels_200_key.csv              row n -> reviewId + pool (random / t_*)
  data/labels_gold.csv                 includes my blind 60 (human_* columns)
  data/labels_ai/labeller_E_all.csv    AI labeller D's tags for all 2,473
  outputs/final_tags.csv               final AI tags (vote for 298, D for the rest) + app + score

What it does
  1. Cleans the sheet (case, typos, "no" in positive -> blank) and saves data/labels_human_260.csv (tags only).
  2. Agreement, AI (D) vs me, with bootstrap 95% CIs. Headline set = "unbiased" = blind 60 + 120 random.
     The 80 targeted rows were chosen where the AI looked unsure, so they are reported separately.
  3. Error patterns: confusion matrices and the most common AI->human swaps (all 260).
  4. Label-error correction: from the unbiased set, P(human label | AI label). For each bootstrap round we
     resample that set, then give every one of the 2,473 reviews a "human-like" label drawn from that table
     (multiple imputation), and recompute: stage shares, funnel share overall and by app, new-user stage mix,
     the statistics step chi-square (app x stage) and the statistics step 1-star logistic regression.
     Kissht before/after (the statistics step section 4) uses star ratings only, so label error does not touch it.
Outputs: outputs/gold_*.csv (counts, kappas, shares; no text).
"""
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "outputs"
B = 1000
rng = np.random.default_rng(2026)
STAGES = ["S0", "S1", "S2a", "S2b", "S3", "S4", "S5", "S6", "S7", "S8"]
FUNNEL = ["S1", "S2a", "S2b", "S3", "S4", "S5"]
NOE = ["new", "existing", "unclear"]
GROUPS = {"S0": "S0", "S1": "S1", "S2a": "S2", "S2b": "S2", "S3": "S3-S5", "S4": "S3-S5", "S5": "S3-S5",
          "S6": "S6", "S7": "S7-S8", "S8": "S7-S8"}
NEWJ = ["new_S1", "new_S2a", "new_S3", "new_S4", "new_S5", "other"]


# ---------- small stats helpers ----------
def kappa(a, b):
    a, b = pd.Series(np.asarray(a)), pd.Series(np.asarray(b))
    cats = sorted(set(a) | set(b))
    po = (a.values == b.values).mean()
    pe = sum((a == c).mean() * (b == c).mean() for c in cats)
    return np.nan if pe == 1 else (po - pe) / (1 - pe)


def boot_ci(df, fn, b=B):
    vals = [fn(df.iloc[rng.integers(0, len(df), len(df))]) for _ in range(b)]
    return round(np.nanquantile(vals, 0.025), 3), round(np.nanquantile(vals, 0.975), 3)


def chi2_sf(x, df):
    """Upper tail of chi-square via Wilson-Hilferty (accurate enough for p-value bands)."""
    from math import erfc, sqrt
    z = ((x / df) ** (1 / 3) - (1 - 2 / (9 * df))) / sqrt(2 / (9 * df))
    return 0.5 * erfc(z / sqrt(2))


def chi_square(tab):
    o = tab.to_numpy(float)
    e = o.sum(1, keepdims=True) @ o.sum(0, keepdims=True) / o.sum()
    x = ((o - e) ** 2 / np.where(e == 0, 1, e)).sum()
    df = (o.shape[0] - 1) * (o.shape[1] - 1)
    v = np.sqrt(x / (o.sum() * (min(o.shape) - 1)))
    return x, df, chi2_sf(x, df), v


def logit(X, y, iters=50, ridge=1e-4):
    beta = np.zeros(X.shape[1])
    for _ in range(iters):
        p = 1 / (1 + np.exp(-X @ beta))
        w = p * (1 - p)
        H = X.T @ (X * w[:, None]) + ridge * np.eye(X.shape[1])
        step = np.linalg.solve(H, X.T @ (y - p) - ridge * beta)
        beta += step
        if np.abs(step).max() < 1e-8:
            break
    return beta


# ---------- 1. read and clean the human labels ----------
def clean_code(x, allowed):
    if pd.isna(x):
        return np.nan
    s = str(x).strip().replace(" ", "")
    s = s.split(",")[0].split("/")[0]
    fix = {a.lower(): a for a in allowed}
    if s.isdigit() and f"i{s}" in fix:
        s = f"I{s}"
    return fix.get(s.lower(), "INVALID:" + s)


def load_human():
    # The sheet holds review text and is never committed; without it, use the saved tags-only copy.
    if not (ROOT / "data/processed/label_sheet_200.xlsx").exists():
        return pd.read_csv(ROOT / "data/labels_human_260.csv")
    sh = pd.read_excel(ROOT / "data/processed/label_sheet_200.xlsx", sheet_name="label",
                       usecols=["n", "stage", "issue", "new_or_existing", "positive"])
    key = pd.read_csv(ROOT / "data/labels_200_key.csv")
    h = key.merge(sh, on="n")
    issues = ["none"] + [f"I{i}" for i in range(1, 12)]
    h["h_stage"] = h.stage.map(lambda x: clean_code(x, STAGES))
    h["h_issue"] = h.issue.map(lambda x: clean_code(x, issues)).astype(object)
    noe = h.new_or_existing.astype(str).str.strip().str.lower()
    noe = noe.replace({"not a user anymore": "existing", "nan": np.nan})
    h["h_noe"] = noe.where(noe.isin(NOE) | noe.isna(), "INVALID:" + noe)
    h["h_positive"] = h.positive.astype(str).str.strip().str.lower().eq("yes")
    h.loc[h.h_stage.eq("S0") & h.h_issue.isna(), "h_issue"] = "none"
    bad = h[h[["h_stage", "h_issue", "h_noe"]].astype(str).apply(lambda c: c.str.startswith("INVALID")).any(axis=1)
            | h[["h_stage", "h_noe"]].isna().any(axis=1)]
    if len(bad):
        print("rows needing a look (n):", bad.n.tolist())
    h = h.drop(index=bad.index)
    h["set"] = h.pool
    h = h[["reviewId", "set", "h_stage", "h_issue", "h_noe", "h_positive"]]

    g = pd.read_csv(ROOT / "data/labels_gold.csv")
    icol = next((c for c in ["human_issue_1", "human_issue"] if c in g.columns), None)
    g60 = g[g.human_stage.notna()].copy()
    g60 = pd.DataFrame({"reviewId": g60.reviewId, "set": "blind60", "h_stage": g60.human_stage,
                        "h_issue": g60[icol] if icol else np.nan, "h_noe": g60.human_new_or_existing,
                        "h_positive": False})
    hum = pd.concat([g60, h], ignore_index=True)
    hum.to_csv(ROOT / "data/labels_human_260.csv", index=False)
    print("human labels:", hum.set.value_counts().to_dict())
    return hum


# ---------- main ----------
def main():
    hum = load_human()
    d = pd.read_csv(ROOT / "data/labels_ai/labeller_E_all.csv")[["reviewId", "stage", "issue_1", "new_or_existing"]]
    d.columns = ["reviewId", "a_stage", "a_issue", "a_noe"]
    f = pd.read_csv(OUT / "final_tags.csv")
    gs = hum.merge(d, on="reviewId").merge(f[["reviewId", "app", "score"]], on="reviewId")
    gs = gs[gs.a_stage.isin(STAGES) & gs.h_stage.isin(STAGES)].reset_index(drop=True)
    gs["unbiased"] = gs.set.isin(["blind60", "random"])
    for p in ["a", "h"]:
        gs[f"{p}_funnel"] = gs[f"{p}_stage"].isin(FUNNEL)
        gs[f"{p}_newfunnel"] = gs[f"{p}_funnel"] & gs[f"{p}_noe"].eq("new")
        gs[f"{p}_group"] = gs[f"{p}_stage"].map(GROUPS)

    # 2. agreement with CIs
    checks = [("stage (10 classes)", "stage"), ("stage group (6, as in the statistics step)", "group"),
              ("funnel yes/no", "funnel"), ("new_or_existing", "noe"), ("new user in funnel yes/no", "newfunnel"),
              ("issue", "issue")]
    rows = []
    for setname, sub in [("unbiased (blind60 + random120)", gs[gs.unbiased]), ("blind60 only", gs[gs.set == "blind60"]),
                         ("random120 only", gs[gs.set == "random"]), ("targeted80", gs[~gs.unbiased]), ("all 260", gs)]:
        for label, col in checks:
            s = sub[sub[f"h_{col}"].notna() & sub[f"a_{col}"].notna()] if col == "issue" else sub
            if len(s) < 10:
                continue
            k = kappa(s[f"a_{col}"], s[f"h_{col}"])
            raw = (s[f"a_{col}"].values == s[f"h_{col}"].values).mean()
            lo, hi = boot_ci(s, lambda x: kappa(x[f"a_{col}"], x[f"h_{col}"]))
            rows.append((setname, label, len(s), round(k, 3), lo, hi, round(raw, 3)))
    agree = pd.DataFrame(rows, columns=["set", "tag", "n", "kappa", "ci_low", "ci_high", "raw_agreement"])
    agree.to_csv(OUT / "goldE_agreement.csv", index=False)
    print(agree.to_string(index=False))

    # per-class precision/recall on the unbiased set
    u = gs[gs.unbiased]
    pr = []
    for col, classes in [("stage", STAGES), ("noe", NOE), ("funnel", [True])]:
        for c in classes:
            tp = ((u[f"a_{col}"] == c) & (u[f"h_{col}"] == c)).sum()
            na, nh = (u[f"a_{col}"] == c).sum(), (u[f"h_{col}"] == c).sum()
            pr.append((col, c, nh, na, round(tp / na, 2) if na else np.nan, round(tp / nh, 2) if nh else np.nan))
    pd.DataFrame(pr, columns=["tag", "class", "n_human", "n_ai", "precision", "recall"]).to_csv(
        OUT / "goldE_by_class.csv", index=False)

    # 3. error patterns (all 260)
    pd.crosstab(gs.a_stage.rename("AI"), gs.h_stage.rename("Human")).to_csv(OUT / "goldE_confusion_stage.csv")
    pd.crosstab(gs.a_noe.rename("AI"), gs.h_noe.rename("Human")).to_csv(OUT / "goldE_confusion_noe.csv")
    swaps = (gs[gs.a_stage != gs.h_stage].groupby(["a_stage", "h_stage"]).size().rename("n").reset_index()
             .sort_values("n", ascending=False))
    nswaps = (gs[gs.a_noe != gs.h_noe].groupby(["a_noe", "h_noe"]).size().rename("n").reset_index()
              .sort_values("n", ascending=False))
    pd.concat([swaps.assign(tag="stage").rename(columns={"a_stage": "ai", "h_stage": "human"}),
               nswaps.assign(tag="new_or_existing").rename(columns={"a_noe": "ai", "h_noe": "human"})]).to_csv(
        OUT / "goldE_error_patterns.csv", index=False)
    by_app = gs.groupby("app").apply(lambda x: pd.Series({"n": len(x), "stage_agree": (x.a_stage == x.h_stage).mean(),
                                                         "funnel_agree": (x.a_funnel == x.h_funnel).mean()}))
    by_app.round(3).to_csv(OUT / "goldE_agreement_by_app.csv")
    print(swaps.head(10).to_string(index=False)); print(nswaps.head(6).to_string(index=False))

    # 4. label-error correction by multiple imputation
    full = d.merge(f[["reviewId", "app", "score"]], on="reviewId")
    full = full[full.a_stage.isin(STAGES)].reset_index(drop=True)
    full["a_j"] = np.where(full.a_stage.isin(FUNNEL) & full.a_noe.eq("new") & full.a_stage.ne("S2b"),
                           "new_" + full.a_stage, "other")
    u = u.copy()
    u["a_j"] = np.where(u.a_stage.isin(FUNNEL) & u.a_noe.eq("new") & u.a_stage.ne("S2b"), "new_" + u.a_stage, "other")
    u["h_j"] = np.where(u.h_stage.isin(FUNNEL) & u.h_noe.eq("new") & u.h_stage.ne("S2b"), "new_" + u.h_stage, "other")
    u["a_j"] = u.a_j.where(u.a_j.isin(NEWJ), "other"); u["h_j"] = u.h_j.where(u.h_j.isin(NEWJ), "other")
    full["a_j"] = full.a_j.where(full.a_j.isin(NEWJ), "other")
    ISS = ["none", "I1", "I2", "I3", "I4", "I5", "I6", "I7", "I8", "other"]
    iss = lambda s: s.where(s.isin(ISS[:-1]), "other")
    full["a_iss"] = iss(full.a_issue)
    has_issue = u.h_issue.notna().sum() >= 100

    def table(cal_a, cal_h, classes):
        ct = pd.crosstab(np.asarray(cal_a), np.asarray(cal_h)).reindex(index=classes, columns=classes, fill_value=0)
        ct = ct + np.eye(len(classes))  # weak prior: one pseudo-count of "AI was right" per class
        return ct.div(ct.sum(axis=1), axis=0).to_numpy()

    def impute(a, P, classes):
        idx = pd.Series(range(len(classes)), index=classes)[a].to_numpy()
        cum = P.cumsum(1)[idx]
        r = rng.random(len(a))[:, None]
        return np.array(classes)[(r > cum).sum(1).clip(max=len(classes) - 1)]

    apps = sorted(full.app.unique())
    X_app = pd.get_dummies(full.app).drop(columns="onecard").astype(float)
    res = {k: [] for k in ["stage", "funnel_app", "newmix", "chi_all", "chi_x1", "or"]}
    for _ in range(B):
        c = u.iloc[rng.integers(0, len(u), len(u))]
        st = impute(full.a_stage.to_numpy(), table(c.a_stage, c.h_stage, STAGES), STAGES)
        j = impute(full.a_j.to_numpy(), table(c.a_j, c.h_j, NEWJ), NEWJ)
        res["stage"].append(pd.Series(st).value_counts(normalize=True).reindex(STAGES, fill_value=0))
        fa = pd.Series(np.isin(st, FUNNEL)).groupby(full.app).mean()
        fa["ALL"] = np.isin(st, FUNNEL).mean()
        fa["ALL excl onecard"] = np.isin(st, FUNNEL)[full.app.ne("onecard")].mean()
        res["funnel_app"].append(fa)
        nm = pd.Series(j[j != "other"]).value_counts(normalize=True).reindex(NEWJ[:-1], fill_value=0)
        nm["n_new_users"] = (j != "other").sum()
        res["newmix"].append(nm)
        grp = pd.Series(st).map(GROUPS)
        x, df, p, v = chi_square(pd.crosstab(full.app, grp))
        res["chi_all"].append((x, p, v))
        m = full.app.ne("onecard").to_numpy()
        x, df, p, v = chi_square(pd.crosstab(full.app[m], grp[m]))
        res["chi_x1"].append((x, p, v))
        if has_issue:
            c2 = c[c.h_issue.notna()]
            ii = impute(full.a_iss.to_numpy(), table(iss(c2.a_issue), iss(c2.h_issue), ISS), ISS)
            Xi = pd.get_dummies(pd.Categorical(ii, categories=ISS)).drop(columns="I1").astype(float)
            X = np.column_stack([np.ones(len(full)), Xi.to_numpy(), X_app.to_numpy()])
            beta = logit(X, full.score.eq(1).to_numpy(float))
            res["or"].append(pd.Series(np.exp(beta[1:1 + Xi.shape[1]]), index=Xi.columns))

    q = lambda df: df.quantile([0.025, 0.5, 0.975]).T.round(3).set_axis(["low", "mid", "high"], axis=1)
    raw_stage = full.a_stage.value_counts(normalize=True).reindex(STAGES, fill_value=0).round(3)
    q(pd.DataFrame(res["stage"])).assign(ai_raw=raw_stage).to_csv(OUT / "goldE_corrected_stage_shares.csv")
    raw_f = pd.Series(full.a_stage.isin(FUNNEL)).groupby(full.app).mean()
    raw_f["ALL"] = full.a_stage.isin(FUNNEL).mean()
    raw_f["ALL excl onecard"] = full.a_stage.isin(FUNNEL)[full.app.ne("onecard")].mean()
    fq = q(pd.DataFrame(res["funnel_app"])).assign(ai_raw=raw_f.round(3))
    fq.to_csv(OUT / "goldE_corrected_funnel_by_app.csv")
    q(pd.DataFrame(res["newmix"])).to_csv(OUT / "goldE_corrected_new_user_mix.csv")
    chi = []
    for name, vals in [("all 6 apps", res["chi_all"]), ("excl OneCard", res["chi_x1"])]:
        a = np.array(vals)
        chi.append((name, *np.quantile(a[:, 0], [0.025, 0.5, 0.975]).round(1), *np.quantile(a[:, 2], [0.025, 0.5, 0.975]).round(3),
                    round((a[:, 1] < 0.001).mean(), 3)))
    pd.DataFrame(chi, columns=["table", "chi2_low", "chi2_mid", "chi2_high", "V_low", "V_mid", "V_high",
                               "share_of_rounds_p_below_0.001"]).to_csv(OUT / "goldE_corrected_chi_square.csv", index=False)
    if res["or"]:
        q(pd.DataFrame(res["or"])).to_csv(OUT / "goldE_corrected_logit_odds_ratios.csv")
    print(fq.to_string()); print(pd.DataFrame(chi).to_string())
    print("wrote outputs/goldE_*.csv and data/labels_human_260.csv (tags only)")


if __name__ == "__main__":
    main()
