"""Label-quality fix: triangulate three independent AI labellers.

A = LLM run 1, B and C = two fresh LLM sessions that saw only the
codebook v1.1 and the reviews (C read them in reverse order). Tags only in
data/labels_ai/. Steps:
1. Majority vote (2 of 3); all-3-disagree -> "uncertain".
2. Pairwise Cohen's kappa between labellers.
3. Check each labeller and the vote against my 60 blind labels on
   questions the v1.1 rules did not change (funnel yes/no, any detail yes/no).
4. Keyword cross-check (the topic-model step regexes, independent method) on the same 300.
5. Headline findings: kept only if they hold for A, B, C and the vote, and the
   bootstrap 95% interval (2,000 resamples) agrees.
Reads review text locally (gitignored) for step 4; prints/writes counts only.
"""
import re
from collections import Counter
import numpy as np
import pandas as pd

rng = np.random.default_rng(42)
FUN = ["S1", "S2a", "S2b", "S3", "S4", "S5"]
L = {k: pd.read_csv(f"data/labels_ai/labeller_{k}.csv").fillna("").set_index("row") for k in "ABC"}
sheet = pd.read_excel("data/labelling/label_sheet.xlsx").set_index("row")
d = sheet[["reviewId", "set", "app", "score"]].copy()
for k in "ABC":
    for col, short in [("stage", ""), ("issue_1", "_i"), ("new_or_existing", "_n")]:
        d[k + short] = L[k][col]

def vote(row, cols):
    c = Counter(row[x] for x in cols).most_common(1)[0]
    return c[0] if c[1] >= 2 else "uncertain"
d["stage"] = d.apply(vote, axis=1, cols=["A", "B", "C"])
d["issue_1"] = d.apply(vote, axis=1, cols=["A_i", "B_i", "C_i"])
d["new_or_existing"] = d.apply(vote, axis=1, cols=["A_n", "B_n", "C_n"])
d["agree_all3"] = (d.A == d.B) & (d.B == d.C)
d["stage_n"] = d["new_or_existing"]  # alias so the vote can be scored like A/B/C

def kappa(a, b):
    a, b = list(a), list(b); n = len(a)
    po = sum(x == y for x, y in zip(a, b)) / n
    ca, cb = Counter(a), Counter(b)
    pe = sum(ca[t] * cb[t] for t in ca) / n / n
    return po, (po - pe) / (1 - pe) if pe < 1 else 1.0

rows = []
for x, y in [("A", "B"), ("A", "C"), ("B", "C")]:
    for dim, s in [("stage", ""), ("issue_1", "_i"), ("new_or_existing", "_n")]:
        po, k = kappa(d[x + s], d[y + s]); rows.append([f"{x}-{y}", dim, round(po, 3), round(k, 3)])
    po, k = kappa(d[x].isin(FUN), d[y].isin(FUN)); rows.append([f"{x}-{y}", "funnel_yes_no", round(po, 3), round(k, 3)])
pair = pd.DataFrame(rows, columns=["pair", "dimension", "agreement", "kappa"])
pair.to_csv("outputs/labels_ai_pairwise_kappa.csv", index=False)

# Vs my blind 60
g = pd.read_csv("data/labels_gold.csv").set_index("reviewId")
b = d[d["set"] == "blind"].copy()
b["K"] = b.reviewId.map(g.human_stage).astype(str).str.strip().replace({"s0": "S0"})
hr = []
for k in ["A", "B", "C", "stage"]:
    for dim, f in [("funnel_yes_no", lambda s: s.isin(FUN)), ("has_detail_(not_S0)", lambda s: s != "S0"),
                   ("stage_10_codes", lambda s: s)]:
        po, kk = kappa(f(b["K"]), f(b[k])); hr.append([("vote" if k == "stage" else k), dim, round(po, 3), round(kk, 3)])
human = pd.DataFrame(hr, columns=["labeller", "dimension_vs_human_60", "agreement", "kappa"])
human.to_csv("outputs/labels_ai_vs_human60.csv", index=False)

# Keyword cross-check (independent method)
text = sheet["text"].fillna("").astype(str).str.lower()
kw = {"signup_verify": r"\botp\b|sign ?up|register|log ?in|verif|mobile number|\bsim\b|email",
      "eligibility": r"reject|eligib|approv|credit limit|limit|offer|cibil|credit score",
      "kyc": r"\bkyc\b|aadhaa?r|\bpan\b|selfie|document|video kyc|digilocker"}
kwh = pd.DataFrame({k: text.str.contains(p, flags=re.I, regex=True) for k, p in kw.items()})
kwh.index = d.index

# Findings
def share(mask): return mask.mean()
def boot(fn, n=2000):
    idx = np.arange(len(d)); out = []
    for _ in range(n):
        s = d.iloc[rng.choice(idx, len(idx))]; out.append(fn(s))
    return np.percentile(out, [2.5, 97.5])
F = []
def add(name, per_lab, boot_fn, rule, kw_note):
    vals = {k: per_lab(d, k) for k in ["A", "B", "C", "stage"]}
    lo, hi = boot(lambda s: boot_fn(s))
    F.append([name] + [round(vals[k], 3) for k in ["A", "B", "C", "stage"]] + [round(lo, 3), round(hi, 3), rule(vals, lo, hi), kw_note])

add("S2a (new-user phone/OTP/email sign-up) share of 300 is under 5%",
    lambda s, k: share(s[k] == "S2a"), lambda s: share(s.stage == "S2a"),
    lambda v, lo, hi: all(x < 0.05 for x in v.values()) and hi < 0.05,
    f"keywords: {kwh.signup_verify.sum()} of 300 mention OTP/login/verify words")
add("Sign-up verification complaints are mostly existing users (S2b > S2a)",
    lambda s, k: (s[k] == "S2b").sum() - (s[k] == "S2a").sum(),
    lambda s: (s.stage == "S2b").sum() - (s.stage == "S2a").sum(),
    lambda v, lo, hi: all(x > 0 for x in v.values()) and lo > 0, "keywords can't tell new from existing")
add("Eligibility (S4) is the largest sign-up-funnel stage",
    lambda s, k: (s[k] == "S4").sum() - max((s[k] == x).sum() for x in FUN if x != "S4"),
    lambda s: (s.stage == "S4").sum() - max((s.stage == x).sum() for x in FUN if x != "S4"),
    lambda v, lo, hi: all(x > 0 for x in v.values()) and lo > 0,
    f"keywords: eligibility words {kwh.eligibility.sum()} vs verify {kwh.signup_verify.sum()} vs KYC {kwh.kyc.sum()}")
add("About a third of complaints are in the sign-up funnel (S1-S5), 25-45%",
    lambda s, k: share(s[k].isin(FUN)), lambda s: share(s.stage.isin(FUN)),
    lambda v, lo, hi: all(0.25 <= x <= 0.45 for x in v.values()) and lo >= 0.25 and hi <= 0.45, "")
add("New users who get stuck: eligibility (S4) beats KYC (S3)",
    lambda s, k: ((s[k] == "S4") & (s[k + "_n"] == "new")).sum() - ((s[k] == "S3") & (s[k + "_n"] == "new")).sum(),
    lambda s: ((s.stage == "S4") & (s.new_or_existing == "new")).sum() - ((s.stage == "S3") & (s.new_or_existing == "new")).sum(),
    lambda v, lo, hi: all(x > 0 for x in v.values()) and lo > 0, "")
add("S4 complaints are mostly existing (repeat) borrowers",
    lambda s, k: share(s.loc[s[k] == "S4", k + "_n"] == "existing") if (s[k] == "S4").any() else 0,
    lambda s: share(s.loc[s.stage == "S4", "new_or_existing"] == "existing") if (s.stage == "S4").any() else 0,
    lambda v, lo, hi: all(x > 0.5 for x in v.values()) and lo > 0.5, "")
add("OneCard is most of 'app won't open' (S1)",
    lambda s, k: share(s.loc[s[k] == "S1", "app"] == "onecard"),
    lambda s: share(s.loc[s.stage == "S1", "app"] == "onecard"),
    lambda v, lo, hi: all(x > 0.5 for x in v.values()) and lo > 0.5, "")
fd = pd.DataFrame(F, columns=["finding", "A", "B", "C", "vote", "ci95_low", "ci95_high", "survives", "keyword_check"])
fd.to_csv("outputs/labels_findings_robustness.csv", index=False)

# Final labels file (tags only)
gold = pd.read_csv("data/labels_gold.csv")
m = d.set_index("reviewId")
gold["stage"] = gold.reviewId.map(m.stage); gold["issue_1"] = gold.reviewId.map(m.issue_1)
gold["new_or_existing"] = gold.reviewId.map(m.new_or_existing)
gold["agree_all3"] = gold.reviewId.map(m.agree_all3)
for k in "ABC": gold["stage_" + k] = gold.reviewId.map(m[k])
gold["funnel"] = gold.stage.isin(FUN)
gold["source"] = np.where(gold.agree_all3, "3_of_3_ai", np.where(gold.stage == "uncertain", "uncertain", "2_of_3_ai"))
gold.to_csv("data/labels_gold.csv", index=False)

pd.set_option("display.width", 250); pd.set_option("display.max_colwidth", 70)
print(pair.pivot(index="pair", columns="dimension", values="kappa"))
print(human.pivot(index="labeller", columns="dimension_vs_human_60", values="kappa"))
print(fd.to_string(index=False))
print("all3 agree:", d.agree_all3.sum(), " uncertain stage:", (d.stage == "uncertain").sum())
print("vote stage counts:", d.stage.value_counts().to_dict())
print(pd.crosstab(d.stage, d.new_or_existing))
