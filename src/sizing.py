"""Rupee sizing of three sign-up fixes for a digital personal-loan app.

No review text is read. Inputs are public figures (cited in docs/assumptions.md) and
stated assumptions. Every input has a low / base / high value.

Driver tree (per year, for an app with STARTS sign-up starts a month):
  loans        = starts x 12 x c_signup x c_kyc x approve x c_disb
  contribution = ticket x (nim x avg_balance x tenure + fee - PD x LGD x EAD - opex)
  value of fix = extra loans from the fix x contribution per loan

The three fixes (evidence: walkthroughs/log.csv and outputs/gold_corrected_stage_shares.csv):
  F1 Simpler sign-up form  -> relative lift in c_signup (forced Google email, pop-ups first, long forms)
  F2 KYC help              -> relative lift in c_kyc (PAN/document step)
  F3 Rejection with reason -> a share of rejected applicants fix their input or take a
                              smaller offer and get a loan (assumed riskier: PD x risk_mult)

Outputs: outputs/sizing_inputs.csv, sizing_scenarios.csv, sizing_montecarlo.csv,
         sizing_tornado_F1.csv
"""
import numpy as np
import pandas as pd

OUT = "outputs/"
STARTS = 100_000          # sign-up starts a month: results scale in a straight line
N = 20_000                # Monte Carlo draws
rng = np.random.default_rng(8)

# Name: (low, base, high, verified?, short source)
INPUTS = {
    # funnel
    "c_signup":   (0.55, 0.65, 0.80, "partly", "Assumption; signup-to-KYC about 40-45% in a blog benchmark (unverified)"),
    "c_kyc":      (0.55, 0.65, 0.75, "partly", "Assumption; e-KYC step drop 30-40% in the same blog (unverified)"),
    "approve":    (0.15, 0.22, 0.35, "partly", "KreditBee: 8 Cr applications, 1.8 Cr borrowers (cumulative, Inc42)"),
    "c_disb":     (0.60, 0.75, 0.90, "no",     "Assumption: approved users who set up mandate and take the money"),
    # loan economics
    "ticket":     (20_000, 30_000, 45_000, "yes", "Kissht DRHP/results: Rs 25.6k (9M FY26), 31.8k (FY25), 43.4k (Q2 FY27)"),
    "nim":        (0.15, 0.21, 0.25, "yes", "Kissht NIM about 21% (IPO reviews of DRHP/RHP)"),
    "avg_bal":    (0.50, 0.55, 0.60, "maths", "Average balance of an amortising loan is about half the ticket"),
    "tenure":     (0.75, 1.00, 1.50, "no",  "Assumption: loan life in years"),
    "fee":        (0.02, 0.03, 0.05, "partly", "Moneyview welcome screen showed 2-5% processing fee (walkthrough)"),
    "pd":         (0.05, 0.08, 0.12, "partly", "Cross-checked: Kissht credit cost 6.8-9% of AUM a year"),
    "lgd":        (0.75, 0.85, 0.95, "no",  "Assumption: unsecured, little recovered"),
    "ead":        (0.50, 0.65, 0.80, "no",  "Assumption: share of ticket still owed at default"),
    "opex":       (0.02, 0.03, 0.05, "no",  "Assumption: servicing, bureau, KYC vendor, collections, % of ticket"),
    # fixes
    "lift_F1":    (0.02, 0.05, 0.10, "no", "Assumption; vendor claims of up to 60% fewer drop-offs discounted heavily"),
    "lift_F2":    (0.01, 0.04, 0.08, "no", "Assumption; vendor claims discounted heavily"),
    "recover_F3": (0.005, 0.015, 0.03, "no", "Assumption: share of rejected applicants who get a loan after a clear reason"),
    "risk_F3":    (1.0, 1.2, 1.5, "no", "Assumption: recovered borrowers are riskier (PD multiplier)"),
}


def contribution(v, pd_mult=1.0):
    t = v["ticket"]
    margin = v["nim"] * v["avg_bal"] * v["tenure"] + v["fee"]
    loss = np.minimum(v["pd"] * pd_mult, 1.0) * v["lgd"] * v["ead"]
    return t * (margin - loss - v["opex"])


def model(v):
    yearly = STARTS * 12
    accounts = yearly * v["c_signup"]
    kyc = accounts * v["c_kyc"]
    approved = kyc * v["approve"]
    loans = approved * v["c_disb"]
    rejected = kyc - approved
    cpl = contribution(v)
    extra = {
        "F1 Simpler sign-up": (loans * v["lift_F1"], cpl),
        "F2 KYC help": (loans * v["lift_F2"], cpl),
        "F3 Rejection with reason": (rejected * v["recover_F3"] * v["c_disb"], contribution(v, v["risk_F3"])),
    }
    return loans, cpl, {k: (n, n * c) for k, (n, c) in extra.items()}


def pick(i):
    return {k: val[i] for k, val in INPUTS.items()}


if __name__ == "__main__":
    pd.DataFrame([(k, *v) for k, v in INPUTS.items()],
                 columns=["input", "low", "base", "high", "verified", "source"]
                 ).to_csv(OUT + "sizing_inputs.csv", index=False)

    # 1. Deterministic scenarios (all-low and all-high are extreme corners, not likely cases)
    rows = []
    for name, i in [("all_low", 0), ("base", 1), ("all_high", 2)]:
        loans, cpl, ex = model(pick(i))
        for fix, (n, rs) in ex.items():
            rows.append([name, fix, round(loans), round(cpl), round(n), round(rs / 1e7, 2)])
    sc = pd.DataFrame(rows, columns=["scenario", "fix", "baseline_loans_yr",
                                     "contribution_per_loan_rs", "extra_loans_yr", "extra_rs_cr_yr"])
    sc.to_csv(OUT + "sizing_scenarios.csv", index=False)

    # 2. Monte Carlo: each input drawn from a triangular(low, base, high), independently
    draws = {k: rng.triangular(lo, b, hi, N) for k, (lo, b, hi, *_ ) in INPUTS.items()}
    loans, cpl, ex = model(draws)
    mc = [["baseline loans/yr", *np.percentile(loans, [10, 50, 90])],
          ["contribution per loan (Rs)", *np.percentile(cpl, [10, 50, 90])],
          ["share of draws with loss-making loans", (cpl < 0).mean(), np.nan, np.nan]]
    for fix, (n, rs) in ex.items():
        mc.append([f"{fix}: extra loans/yr", *np.percentile(n, [10, 50, 90])])
        mc.append([f"{fix}: Rs crore/yr", *np.percentile(rs / 1e7, [10, 50, 90])])
    f1, f2, f3 = (ex[k][1] for k in ex)
    mc.append(["P(F1 beats F3)", (f1 > f3).mean(), np.nan, np.nan])
    mc.append(["P(F1 beats F2)", (f1 > f2).mean(), np.nan, np.nan])
    mcd = pd.DataFrame(mc, columns=["metric", "P10", "P50", "P90"]).round(3)
    mcd.to_csv(OUT + "sizing_montecarlo.csv", index=False)

    # 3. Tornado for F1: swap one input at a time to low / high, others at base
    base = pick(1)
    b_rs = model(base)[2]["F1 Simpler sign-up"][1]
    tor = []
    for k in INPUTS:
        if k in ("lift_F2", "recover_F3", "risk_F3"):
            continue
        lo = model({**base, k: INPUTS[k][0]})[2]["F1 Simpler sign-up"][1]
        hi = model({**base, k: INPUTS[k][2]})[2]["F1 Simpler sign-up"][1]
        tor.append([k, round(lo / 1e7, 2), round(hi / 1e7, 2), round(abs(hi - lo) / 1e7, 2)])
    tord = pd.DataFrame(tor, columns=["input", "rs_cr_at_low", "rs_cr_at_high", "swing"]
                        ).sort_values("swing", ascending=False)
    tord.to_csv(OUT + "sizing_tornado_F1.csv", index=False)

    print(sc.to_string(index=False)); print(); print(mcd.to_string(index=False))
    print(f"\nF1 base Rs {b_rs/1e7:.2f} Cr/yr"); print(tord.head(6).to_string(index=False))
