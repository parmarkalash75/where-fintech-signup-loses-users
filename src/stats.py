"""Statistics on the complaint tags (pandas + numpy + matplotlib only, no scipy).

Inputs : outputs/final_tags.csv (tags only), data/processed/reviews_clean.csv (ratings,
         month, appVersion only; the text column is never read).
Outputs: outputs/stats_*.csv and outputs/stats_*.png (counts and tags only, no review text).

Tests
 1. Sign-up funnel share (S1-S5) and stage shares per app, with Wilson 95% intervals.
 2. Chi-square test of independence: app x stage group (+ Cramer's V, adjusted residuals),
    with and without OneCard.
 3. Logistic regression: does the issue type predict a 1-star (vs 2-3 star) complaint,
    holding the app fixed? Odds ratios with Wald 95% intervals.
 4. Kissht before/after June 2026: two-proportion z-test on 1-star share (all ratings),
    by period and by app version (2.6 vs 3.0), plus the same split for the other 5 apps
    as a placebo check.
"""
import math
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

OUT = "outputs/"
Z = 1.959964
FUNNEL = ["S1", "S2a", "S2b", "S3", "S4", "S5"]
GROUP = {"S0": "S0 no detail", "S1": "S1 app won't open", "S2a": "S2 OTP/login",
         "S2b": "S2 OTP/login", "S3": "S3-S5 KYC/eligibility/disbursal",
         "S4": "S3-S5 KYC/eligibility/disbursal", "S5": "S3-S5 KYC/eligibility/disbursal",
         "S6": "S6 using the product", "S7": "S7-S8 exit/support", "S8": "S7-S8 exit/support"}
ISSUE_NAMES = {"I1": "Technical failure", "I2": "Dead end", "I3": "Decision without a reason",
               "I4": "Too much asked / consent", "I5": "Cost and charges", "I6": "Slow or long",
               "I7": "No support response", "I8": "Unwanted change", "none": "No issue type"}


# ---------- small maths helpers (replace scipy) ----------
def wilson(k, n):
    if n == 0:
        return (np.nan, np.nan)
    p = k / n
    d = 1 + Z**2 / n
    c = (p + Z**2 / (2 * n)) / d
    h = Z * math.sqrt(p * (1 - p) / n + Z**2 / (4 * n * n)) / d
    return (max(0.0, c - h), min(1.0, c + h))


def chi2_sf(x, df):
    """P(chi-square_df > x) = regularised upper incomplete gamma Q(df/2, x/2)."""
    a, x = df / 2.0, x / 2.0
    if x <= 0:
        return 1.0
    gln = math.lgamma(a)
    if x < a + 1:  # series
        ap, s, d = a, 1.0 / a, 1.0 / a
        for _ in range(1000):
            ap += 1; d *= x / ap; s += d
            if abs(d) < abs(s) * 1e-14:
                break
        return max(0.0, 1 - s * math.exp(-x + a * math.log(x) - gln))
    b, c, d = x + 1 - a, 1e300, 1 / (x + 1 - a)  # continued fraction
    h = d
    for i in range(1, 1000):
        an = -i * (i - a); b += 2
        d = an * d + b; d = 1e-300 if abs(d) < 1e-300 else d
        c = b + an / c; c = 1e-300 if abs(c) < 1e-300 else c
        d = 1 / d; delta = d * c; h *= delta
        if abs(delta - 1) < 1e-14:
            break
    return math.exp(-x + a * math.log(x) - gln) * h


def norm_sf2(z):
    """Two-sided p-value for a z statistic."""
    return math.erfc(abs(z) / math.sqrt(2))


def two_prop_z(k1, n1, k2, n2):
    p1, p2, p = k1 / n1, k2 / n2, (k1 + k2) / (n1 + n2)
    se0 = math.sqrt(p * (1 - p) * (1 / n1 + 1 / n2))
    z = (p2 - p1) / se0 if se0 > 0 else np.nan
    se = math.sqrt(p1 * (1 - p1) / n1 + p2 * (1 - p2) / n2)
    d = p2 - p1
    return p1, p2, d, d - Z * se, d + Z * se, z, norm_sf2(z) if se0 > 0 else np.nan


def chi_square(tab):
    o = tab.values.astype(float)
    e = o.sum(1, keepdims=True) * o.sum(0, keepdims=True) / o.sum()
    x2 = ((o - e) ** 2 / e).sum()
    df = (o.shape[0] - 1) * (o.shape[1] - 1)
    n = o.sum()
    v = math.sqrt(x2 / (n * (min(o.shape) - 1)))
    r, c = o.sum(1, keepdims=True) / n, o.sum(0, keepdims=True) / n
    adj = (o - e) / np.sqrt(e * (1 - r) * (1 - c))
    return x2, df, chi2_sf(x2, df), v, e.min(), (e < 5).mean(), pd.DataFrame(adj, tab.index, tab.columns)


def logit(X, y, iters=50):
    """Logistic regression by Newton-Raphson (IRLS). Returns coef, standard errors."""
    b = np.zeros(X.shape[1])
    for _ in range(iters):
        p = 1 / (1 + np.exp(-X @ b))
        W = p * (1 - p)
        H = X.T @ (X * W[:, None])
        step = np.linalg.solve(H, X.T @ (y - p))
        b += step
        if np.abs(step).max() < 1e-10:
            break
    p = 1 / (1 + np.exp(-X @ b))
    H = X.T @ (X * (p * (1 - p))[:, None])
    se = np.sqrt(np.diag(np.linalg.inv(H)))
    ll = (y * np.log(p) + (1 - y) * np.log(1 - p)).sum()
    return b, se, ll


# ---------- data ----------
tags = pd.read_csv("outputs/final_tags.csv")
apps = tags.app.value_counts().index.tolist()

# ---------- 1. shares per app with Wilson intervals ----------
rows = []
for app, g in list(tags.groupby("app")) + [("all apps", tags), ("all excl onecard", tags[tags.app != "onecard"])]:
    n = len(g)
    for stage in ["FUNNEL S1-S5"] + sorted(tags.stage.unique()):
        k = g.stage.isin(FUNNEL).sum() if stage == "FUNNEL S1-S5" else (g.stage == stage).sum()
        lo, hi = wilson(k, n)
        rows.append([app, stage, k, n, round(k / n, 3), round(lo, 3), round(hi, 3)])
shares = pd.DataFrame(rows, columns=["app", "stage", "count", "n", "share", "wilson_low", "wilson_high"])
shares.to_csv(OUT + "stats_stage_by_app.csv", index=False)
fun = shares[shares.stage == "FUNNEL S1-S5"].set_index("app")
print("\n1. Funnel share by app (Wilson 95%)\n", fun[["count", "n", "share", "wilson_low", "wilson_high"]].to_string())

# ---------- 2. chi-square app x stage group ----------
tags["group"] = tags.stage.map(GROUP)
chi_rows, resid_out = [], []
for label, g in [("all 6 apps", tags), ("excl onecard", tags[tags.app != "onecard"])]:
    g = g[g.group.notna()]
    tab = pd.crosstab(g.app, g.group)
    x2, df, p, v, emin, frac5, adj = chi_square(tab)
    chi_rows.append([label, len(g), tab.shape[0], tab.shape[1], round(x2, 1), df, f"{p:.2e}", round(v, 3), round(emin, 1), round(frac5, 2)])
    a = adj.round(1).reset_index().melt(id_vars="app", var_name="group", value_name="adj_residual")
    a.insert(0, "table", label)
    resid_out.append(a)
    print(f"\n2. Chi-square ({label}): X2={x2:.1f}, df={df}, p={p:.2e}, Cramer's V={v:.3f}, min expected={emin:.1f}")
    print(adj.round(1).to_string())
pd.DataFrame(chi_rows, columns=["table", "n", "rows_apps", "cols_groups", "chi2", "df", "p_value",
                                "cramers_v", "min_expected", "share_cells_expected_lt5"]).to_csv(OUT + "stats_chi_square.csv", index=False)
pd.concat(resid_out).to_csv(OUT + "stats_chi_square_residuals.csv", index=False)

# ---------- 3. logistic regression: issue -> 1-star ----------
d = tags[tags.issue_1 != "uncertain"].copy()
d["one_star"] = (d.score == 1).astype(float)
ref_issue, ref_app = "I1", "onecard"
issues = [i for i in sorted(d.issue_1.unique()) if i != ref_issue]
app_levels = [a for a in sorted(d.app.unique()) if a != ref_app]
X = np.column_stack([np.ones(len(d))] + [(d.issue_1 == i).values for i in issues]
                    + [(d.app == a).values for a in app_levels]).astype(float)
names = ["intercept"] + [f"issue {i}" for i in issues] + [f"app {a}" for a in app_levels]
b, se, ll = logit(X, d.one_star.values)
b0, _, ll0 = logit(X[:, :1], d.one_star.values)
_, _, ll_app = logit(np.column_stack([X[:, :1], X[:, 1 + len(issues):]]), d.one_star.values)
lr_issue = 2 * (ll - ll_app)  # likelihood-ratio test: do issue types add anything beyond app?
p_issue = chi2_sf(lr_issue, len(issues))
mcfadden = 1 - ll / ll0
lr = pd.DataFrame({"term": names, "coef": b, "se": se})
lr["odds_ratio"] = np.exp(lr.coef)
lr["or_low"] = np.exp(lr.coef - Z * lr.se)
lr["or_high"] = np.exp(lr.coef + Z * lr.se)
lr["p_value"] = [norm_sf2(c / s) for c, s in zip(lr.coef, lr.se)]
desc = []
for t in names:
    code = t.split(" ", 1)[-1]
    if t.startswith("issue"):
        g = d[d.issue_1 == code]
        lo, hi = wilson(g.one_star.sum(), len(g))
        desc.append([ISSUE_NAMES.get(code, code), len(g), round(g.one_star.mean(), 3), round(lo, 3), round(hi, 3)])
    elif t.startswith("app"):
        g = d[d.app == code]
        desc.append([code, len(g), round(g.one_star.mean(), 3), np.nan, np.nan])
    else:
        g = d[d.issue_1 == ref_issue]
        lo, hi = wilson(g.one_star.sum(), len(g))
        desc.append([f"baseline: {ISSUE_NAMES[ref_issue]}, {ref_app}", len(g), round(g.one_star.mean(), 3), round(lo, 3), round(hi, 3)])
lr = pd.concat([lr, pd.DataFrame(desc, columns=["label", "n", "raw_one_star_share", "raw_wilson_low", "raw_wilson_high"])], axis=1)
lr = lr.round({"coef": 3, "se": 3, "odds_ratio": 2, "or_low": 2, "or_high": 2})
lr["p_value"] = lr.p_value.map(lambda x: f"{x:.3g}")
lr.to_csv(OUT + "stats_logit_one_star.csv", index=False)
pd.DataFrame([["n", len(d)], ["one_star_share", round(d.one_star.mean(), 3)], ["mcfadden_r2", round(mcfadden, 3)],
              ["lr_test_issue_types_chi2", round(lr_issue, 1)], ["lr_test_df", len(issues)], ["lr_test_p", f"{p_issue:.2e}"],
              ["reference_issue", ref_issue], ["reference_app", ref_app]],
             columns=["metric", "value"]).to_csv(OUT + "stats_logit_summary.csv", index=False)
print(f"\n3. Logistic regression (1-star vs 2-3 star), n={len(d)}, McFadden R2={mcfadden:.3f}, "
      f"issue types add beyond app: LR chi2={lr_issue:.1f} df={len(issues)} p={p_issue:.2e}")
print(lr[["term", "label", "n", "raw_one_star_share", "odds_ratio", "or_low", "or_high", "p_value"]].to_string())

# ---------- 4. Kissht before/after June 2026 ----------
r = pd.read_csv("data/processed/reviews_clean.csv", usecols=["app", "month", "score", "appVersion", "partial_month"])
r = r[~r.partial_month]  # full months only: Jan-Nov 2026
r["period"] = np.where(r.month < "2026-06", "before (Jan-May 2026)", "after (Jun-Nov 2026)")
r["one"] = r.score == 1
krows = []
for app, g in r.groupby("app"):
    b_, a_ = g[g.period.str.startswith("before")], g[g.period.str.startswith("after")]
    p1, p2, dd, lo, hi, z, p = two_prop_z(b_.one.sum(), len(b_), a_.one.sum(), len(a_))
    krows.append([app, "period", int(b_.one.sum()), len(b_), int(a_.one.sum()), len(a_), round(p1, 3), round(p2, 3),
                  round(dd, 3), round(lo, 3), round(hi, 3), round(z, 2), f"{p:.2e}"])
k = pd.read_csv("data/processed/reviews_clean.csv", usecols=["app", "month", "score", "appVersion"])
k = k[k.app == "kissht"].copy()
k["ver"] = k.appVersion.astype(str).str.extract(r"^(\d+\.\d+)")[0]
v26, v30 = k[k.ver == "2.6"], k[k.ver == "3.0"]
p1, p2, dd, lo, hi, z, p = two_prop_z((v26.score == 1).sum(), len(v26), (v30.score == 1).sum(), len(v30))
krows.append(["kissht", "version 2.6 -> 3.0", int((v26.score == 1).sum()), len(v26), int((v30.score == 1).sum()), len(v30),
              round(p1, 3), round(p2, 3), round(dd, 3), round(lo, 3), round(hi, 3), round(z, 2), f"{p:.2e}"])
jul = k[k.month == "2026-07"]
for ver in ["2.6", "3.0"]:
    g = jul[jul.ver == ver]
    print(f"   Kissht July 2026, version {ver}: {int((g.score == 1).sum())} one-star of {len(g)}")
kz = pd.DataFrame(krows, columns=["app", "comparison", "one_star_before", "n_before", "one_star_after", "n_after",
                                  "share_before", "share_after", "change", "change_ci_low", "change_ci_high", "z", "p_value"])
kz.to_csv(OUT + "stats_kissht_ztest.csv", index=False)
print("\n4. 1-star share before vs after June 2026 (two-proportion z-test)\n", kz.to_string())
km = k.groupby("month").agg(n=("score", "size"), one=("score", lambda s: int((s == 1).sum())),
                            v26=("ver", lambda s: int((s == "2.6").sum())), v30=("ver", lambda s: int((s == "3.0").sum())),
                            ver_missing=("ver", lambda s: int(s.isna().sum()))).reset_index()
km["share"] = (km.one / km.n).round(3)
km[["wilson_low", "wilson_high"]] = [list(np.round(wilson(o, n), 3)) for o, n in zip(km.one, km.n)]
km.to_csv(OUT + "stats_kissht_monthly.csv", index=False)

# ---------- figures ----------
INK, INK2, BLUE, GRID = "#191919", "#666666", "#257de0", "#e5e5e5"
plt.rcParams.update({"font.size": 10, "axes.edgecolor": GRID, "axes.labelcolor": INK2,
                     "xtick.color": INK2, "ytick.color": INK2, "axes.spines.top": False, "axes.spines.right": False})

f = fun.drop(index=["all excl onecard"]).sort_values("share")
fig, ax = plt.subplots(figsize=(7, 3.6), dpi=150)
yy = np.arange(len(f))
ax.errorbar(f.share * 100, yy, xerr=[(f.share - f.wilson_low) * 100, (f.wilson_high - f.share) * 100],
            fmt="o", color=BLUE, ecolor=BLUE, elinewidth=2, capsize=0, markersize=7)
for y, (app, row) in zip(yy, f.iterrows()):
    ax.text(row.wilson_high * 100 + 1.5, y, f"{row.share * 100:.0f}%  (n={int(row.n)})", va="center", color=INK, fontsize=9)
ax.set_yticks(yy, [a if a != "all apps" else "All 6 apps" for a in f.index])
ax.set_xlim(0, 100); ax.set_xlabel("Share of complaints about sign-up/KYC (stages S1-S5), %")
ax.grid(axis="x", color=GRID); ax.set_axisbelow(True)
ax.set_title("Sign-up funnel complaints by app, with 95% Wilson intervals", loc="left", color=INK, fontsize=11)
fig.text(0.01, 0.01, "AI-labelled tags; the human-reading check puts the all-app share nearer 30% (the validation step).", color=INK2, fontsize=8)
fig.tight_layout(rect=(0, 0.04, 1, 1)); fig.savefig(OUT + "stats_funnel_by_app.png"); plt.close(fig)

fig, ax = plt.subplots(figsize=(7, 3.6), dpi=150)
x = np.arange(len(km))
ax.errorbar(x, km.share * 100, yerr=[(km.share - km.wilson_low) * 100, (km.wilson_high - km.share) * 100],
            fmt="-o", color=BLUE, ecolor=BLUE, elinewidth=1.2, linewidth=2, capsize=0, markersize=5)
ax.axvline(x[list(km.month).index("2026-06")] - 0.5, color=INK2, linestyle="--", linewidth=1)
ax.text(x[list(km.month).index("2026-06")] - 0.3, 18, "drop starts in June on v2.6.4; v3.0 arrives in July", color=INK2, fontsize=8)
ax.set_xticks(x, [m[2:] for m in km.month], rotation=0, fontsize=8)
ax.set_ylim(0, 22); ax.set_ylabel("1-star share of all reviews, %")
ax.grid(axis="y", color=GRID); ax.set_axisbelow(True)
ax.set_title("Kissht: 1-star share by month, with 95% Wilson intervals", loc="left", color=INK, fontsize=11)
fig.text(0.01, 0.01, "200 reviews per month; Dec 2025 and Dec 2026 are partial months.", color=INK2, fontsize=8)
fig.tight_layout(rect=(0, 0.04, 1, 1)); fig.savefig(OUT + "stats_kissht_monthly.png"); plt.close(fig)
print("\nWrote outputs/stats_*.csv and outputs/stats_*.png")
