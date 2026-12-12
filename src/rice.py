"""RICE ranking of the three sign-up fixes, with a sensitivity check.

RICE score = Reach x Impact x Confidence / Effort
  Reach      users a month who see the changed screen (per 1 lakh sign-up starts a month)
  Impact     extra rupees a year per user reached (from the sizing step money model)
             -> Reach x Impact x 12 = the sizing step rupee value of the fix
  Confidence how sure we are the fix works as sized (a judgement, 0-100%)
  Effort     person-weeks to build and ship (a stated guess)
Score unit: Rs lakh a year, confidence-adjusted, per person-week of effort.

No review text is read. Rupee draws reuse src/sizing.py (same inputs, same seed).
Run from the repo root: PYTHONPATH=src python3 src/rice.py
Outputs: outputs/rice_scores.csv, outputs/rice_sensitivity.csv
"""
import numpy as np
import pandas as pd
from sizing import INPUTS, N, STARTS, model, pick

OUT = "outputs/"
FIXES = ["F1 Simpler sign-up", "F2 KYC help", "F3 Rejection with reason"]
# (low, base, high) for the two judgement inputs. Reasons are in outputs/prd.md section 2.
CONF = {FIXES[0]: (0.40, 0.50, 0.60), FIXES[1]: (0.30, 0.40, 0.50), FIXES[2]: (0.20, 0.30, 0.40)}
EFFORT = {FIXES[0]: (2, 3, 5), FIXES[1]: (3, 4, 7), FIXES[2]: (5, 8, 12)}


def reach(v):
    """Users a month who see the changed screen."""
    acc = STARTS * v["c_signup"]
    return {FIXES[0]: np.full_like(acc, STARTS, dtype=float), FIXES[1]: acc,
            FIXES[2]: acc * v["c_kyc"] * (1 - v["approve"])}


def score(rs, c, e):
    return rs / 1e5 * c / e   # Rs lakh/yr x confidence / person-weeks


if __name__ == "__main__":
    rng = np.random.default_rng(8)
    draws = {k: rng.triangular(lo, b, hi, N) for k, (lo, b, hi, *_) in INPUTS.items()}
    _, _, ex = model(draws)
    rs = {f: ex[f][1] for f in FIXES}
    r = reach(draws)
    _, _, ex_b = model(pick(1))
    r_b = reach(pick(1))

    # 1. Table at middle values (median rupees, base confidence and effort)
    rows = []
    for f in FIXES:
        rs_med = np.median(rs[f])
        reach_med = np.median(r[f])
        c, e = CONF[f][1], EFFORT[f][1]
        rows.append([f, round(reach_med), round(rs_med / (reach_med * 12), 1),
                     round(rs_med / 1e7, 2), c, e, round(score(rs_med, c, e), 1)])
    tab = pd.DataFrame(rows, columns=["fix", "reach_users_a_month", "impact_rs_per_user_reached",
                                      "rs_cr_a_year_median", "confidence", "effort_person_weeks",
                                      "rice_score_lakh_per_pw"])
    tab["rank"] = tab["rice_score_lakh_per_pw"].rank(ascending=False).astype(int)
    tab.to_csv(OUT + "rice_scores.csv", index=False)

    # 2. Sensitivity: draw confidence and effort too, alongside the sizing step rupee draws
    conf = {f: rng.triangular(*CONF[f], N) for f in FIXES}
    eff = {f: rng.triangular(*EFFORT[f], N) for f in FIXES}

    def first_share(c, e):
        s = np.vstack([score(rs[f], c[f], e[f]) for f in FIXES])
        win = s.argmax(axis=0)
        return [round((win == i).mean(), 3) for i in range(3)]

    ones = {f: np.ones(N) for f in FIXES}
    mid_c = {f: np.full(N, CONF[f][1]) for f in FIXES}
    sens = [
        ["full RICE (rupees, confidence, effort all uncertain)", *first_share(conf, eff)],
        ["same confidence for all three", *first_share(ones, eff)],
        ["same effort for all three", *first_share(conf, ones)],
        ["rupees only (the sizing step)", *first_share(ones, ones)],
        ["F1 effort at its worst (5 pw), F3 at its best (5 pw)", *first_share(
            mid_c, {FIXES[0]: np.full(N, 5), FIXES[1]: np.full(N, EFFORT[FIXES[1]][1]),
                    FIXES[2]: np.full(N, 5)})],
        ["F1 confidence 30%, F2 and F3 50%", *first_share(
            {FIXES[0]: np.full(N, .3), FIXES[1]: np.full(N, .5), FIXES[2]: np.full(N, .5)}, eff)],
    ]
    # Break-even: how many person-weeks F1 could take before F2 (the runner-up) catches up,
    # at median rupees and base confidence
    t = tab.set_index("fix")
    s2 = t.loc[FIXES[1], "rice_score_lakh_per_pw"]
    be = np.median(rs[FIXES[0]]) / 1e5 * CONF[FIXES[0]][1] / s2
    sens.append([f"break-even: F1 stays first up to {be:.0f} person-weeks (base guess 3)",
                 np.nan, np.nan, np.nan])
    sd = pd.DataFrame(sens, columns=["scenario", "F1 first", "F2 first", "F3 first"])
    sd.to_csv(OUT + "rice_sensitivity.csv", index=False)

    print(tab.to_string(index=False)); print(); print(sd.to_string(index=False))
