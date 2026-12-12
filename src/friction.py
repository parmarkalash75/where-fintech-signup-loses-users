"""Friction index v1 for the walkthrough step sign-up walkthroughs.

Per screen:  fields + W_DOC*documents + 2*(OTP or wait shown) + wait_seconds/10 + 2*(permission ask)
Per app:     sum over screens up to and including the stop point, plus the number of screens.
Sensitivity: re-score with the document weight at 2 and 5 (base 3) and the permission weight at 0 and 4
(base 2), and check whether the app ranking changes.
Reads walkthroughs/log.csv; writes outputs/friction_by_step.csv and outputs/friction_by_app.csv.
"""
import pandas as pd

log = pd.read_csv("walkthroughs/log.csv")


def score(df, w_doc=3, w_perm=2):
    s = (df.fields_count
         + w_doc * df.documents_asked
         + 2 * (df.otp_or_wait != "none")
         + df.wait_seconds / 10
         + w_perm * (df.stage == "permissions"))
    return s.round(1)


def by_app(df, **w):
    out = []
    for app, g in df.groupby("app", sort=False):
        g = g.sort_values("step_no")
        stop = g.index[g.stopped_here == "yes"]
        g = g.loc[: stop[0]] if len(stop) else g
        out.append({"app": app, "screens": len(g),
                    "index": round(score(g, **w).sum() + len(g), 1),
                    "time_s": int(g.time_on_step_seconds.sum())})
    return pd.DataFrame(out)


log["friction_v1"] = score(log)
log[["app", "step_no", "screen_name", "stage", "friction_v1"]].to_csv("outputs/friction_by_step.csv", index=False)

base = by_app(log)
for name, w in {"doc_x2": dict(w_doc=2), "doc_x5": dict(w_doc=5),
                "perm_x0": dict(w_perm=0), "perm_x4": dict(w_perm=4)}.items():
    base[name] = by_app(log, **w)["index"].values
base = base.sort_values("index", ascending=False)
base["rank"] = range(1, len(base) + 1)
for c in ["doc_x2", "doc_x5", "perm_x0", "perm_x4"]:
    base[c + "_rank"] = base[c].rank(ascending=False, method="min").astype(int)
base.to_csv("outputs/friction_by_app.csv", index=False)
print(base.to_string(index=False))
print("\nTop 3 screens by friction:")
print(log.nlargest(5, "friction_v1")[["app", "screen_name", "friction_v1"]].to_string(index=False))
print("\nFriction by stage (sum across apps):")
print(log.groupby("stage").friction_v1.sum().sort_values(ascending=False).to_string())
