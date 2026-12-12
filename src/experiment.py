"""A/B test design numbers for Fix 1 (simpler sign-up). Designed, not run.

Run from the repo root:  python3 src/experiment.py
Uses only the Python standard library (no scipy needed).

Writes:
  outputs/experiment_sample_size.csv   people needed and days to run, for several lifts and baselines
  outputs/experiment_guardrails.csv    what the default-rate guardrail needs, and the break-even rise in defaults
  outputs/experiment_srm_example.csv   the worked SRM (sample ratio mismatch) example

All inputs are assumptions from docs/assumptions.md (the sizing step) unless marked otherwise.
"""
import csv
import math
from statistics import NormalDist

Z = NormalDist().inv_cdf
ALPHA = 0.05          # 5% chance of a false alarm (calling a lift that isn't there)
POWER = 0.80          # 80% chance of catching a real lift of the planned size

# Base funnel (docs/assumptions.md)
C_SIGNUP = {"low": 0.55, "base": 0.65, "high": 0.80}
C_KYC, APPROVE, C_DISB = 0.65, 0.22, 0.75
LOANS_PER_START = C_SIGNUP["base"] * C_KYC * APPROVE * C_DISB   # about 7.0%

TRAFFIC = {"1 lakh starts a month": 100_000, "10,000 starts a month (seed startup)": 10_000}
DAYS_PER_MONTH = 30.4


def n_per_arm(p1, p2, alpha=ALPHA, power=POWER, two_sided=True):
    """People needed in EACH group to tell p1 from p2 (normal approximation)."""
    za = Z(1 - alpha / 2) if two_sided else Z(1 - alpha)
    zb = Z(power)
    var = p1 * (1 - p1) + p2 * (1 - p2)
    return math.ceil((za + zb) ** 2 * var / (p2 - p1) ** 2)


def run_days(total_people, monthly):
    raw = total_people / (monthly / DAYS_PER_MONTH)
    # Always run whole weeks, and at least 2, so weekdays and weekends are both covered.
    weeks = max(2, math.ceil(raw / 7))
    return raw, weeks


def main():
    rows = []
    # 1) Primary metric: sign-up completion rate
    for base_name, p in C_SIGNUP.items():
        for rel in (0.02, 0.05, 0.10):
            p2 = p * (1 + rel)
            n = n_per_arm(p, p2)
            for tname, monthly in TRAFFIC.items():
                raw, weeks = run_days(2 * n, monthly)
                rows.append({
                    "metric": "sign-up completion rate",
                    "baseline": f"{base_name} {p:.0%}",
                    "relative_lift": f"{rel:.0%}",
                    "from_to": f"{p:.2%} -> {p2:.2%}",
                    "absolute_gap_pts": round((p2 - p) * 100, 2),
                    "people_per_group": n,
                    "people_total": 2 * n,
                    "traffic": tname,
                    "days_of_traffic": round(raw, 1),
                    "plan_weeks": weeks,
                })
    # 2) Secondary: loans per sign-up start (does the gain survive KYC and approval?)
    for rel in (0.05, 0.10):
        p, p2 = LOANS_PER_START, LOANS_PER_START * (1 + rel)
        n = n_per_arm(p, p2)
        for tname, monthly in TRAFFIC.items():
            raw, weeks = run_days(2 * n, monthly)
            rows.append({
                "metric": "loans per sign-up start",
                "baseline": f"base {p:.2%}",
                "relative_lift": f"{rel:.0%}",
                "from_to": f"{p:.2%} -> {p2:.2%}",
                "absolute_gap_pts": round((p2 - p) * 100, 2),
                "people_per_group": n,
                "people_total": 2 * n,
                "traffic": tname,
                "days_of_traffic": round(raw, 1),
                "plan_weeks": weeks,
            })
    with open("outputs/experiment_sample_size.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)

    # 3) Guardrail: early default (first-EMI bounce). Base rate is an assumption (unverified).
    g = []
    for bounce in (0.08, 0.10, 0.15):
        for margin in (0.02, 0.03):
            # Non-inferiority: one-sided test that the new flow is not worse by more than `margin`.
            za, zb = Z(1 - ALPHA), Z(POWER)
            loans = math.ceil((za + zb) ** 2 * 2 * bounce * (1 - bounce) / margin ** 2)
            starts = math.ceil(loans / LOANS_PER_START)
            for tname, monthly in TRAFFIC.items():
                g.append({
                    "first_emi_bounce_base": f"{bounce:.0%}",
                    "allowed_rise_pts": round(margin * 100, 1),
                    "loans_per_group": loans,
                    "signup_starts_per_group": starts,
                    "traffic": tname,
                    "months_of_traffic_both_groups": round(2 * starts / monthly, 1),
                    "plus_wait_for_first_emi_months": 1.5,
                })
    # Break-even: how much riskier can loans get before the fix loses money? (the sizing step base inputs)
    ticket, lgd, ead = 30_000, 0.85, 0.65
    contrib = 2_306                       # the sizing step median contribution per loan (Rs)
    base_loans = 91_713                   # the sizing step median baseline loans a year, per 1 lakh starts a month
    lift = 0.05
    extra = base_loans * lift
    gain = extra * contrib
    loss_per_pd_point = ticket * lgd * ead / 100   # extra expected loss per loan per +1 point of PD
    be_all = gain / ((base_loans + extra) * loss_per_pd_point)
    be_extra_only = contrib / loss_per_pd_point
    g.append({"first_emi_bounce_base": "BREAK-EVEN (the sizing step base, +5% lift)",
              "allowed_rise_pts": f"all new loans: +{be_all:.2f} PD pts; only the extra loans: +{be_extra_only:.1f} PD pts",
              "loans_per_group": "", "signup_starts_per_group": "", "traffic": "",
              "months_of_traffic_both_groups": f"gain Rs {gain/1e7:.2f} Cr a year",
              "plus_wait_for_first_emi_months": ""})
    with open("outputs/experiment_guardrails.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(g[0]))
        w.writeheader()
        w.writerows(g)

    # 4) SRM worked example: planned 50/50, saw 20,350 vs 19,650
    a, b = 20_350, 19_650
    exp = (a + b) / 2
    chi = (a - exp) ** 2 / exp + (b - exp) ** 2 / exp
    pval = 2 * (1 - NormalDist().cdf(math.sqrt(chi)))   # chi-square with 1 degree of freedom
    with open("outputs/experiment_srm_example.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["group_A", "group_B", "expected_each", "chi_square", "p_value", "flag_if_below"])
        w.writerow([a, b, exp, round(chi, 2), f"{pval:.5f}", 0.001])

    # Console summary
    print(f"Loans per sign-up start (base): {LOANS_PER_START:.2%}")
    for r in rows:
        if r["baseline"].startswith("base") or r["metric"] != "sign-up completion rate":
            print(f"{r['metric']:26} {r['baseline']:10} lift {r['relative_lift']:>4} "
                  f"n/group {r['people_per_group']:>7,}  {r['traffic'][:22]:22} "
                  f"{r['days_of_traffic']:>6} days -> {r['plan_weeks']} weeks")
    for x in g:
        print(x)
    print(f"SRM example: chi-square {chi:.2f}, p = {pval:.5f}")


if __name__ == "__main__":
    main()
