"""Build data/labels_gold.csv (tags only, NO review text).

Sources:
- my blind labels for rows 1-60 (from the gitignored label sheet).
- the LLM's suggested tags for all 300 (data/labelling/llm_suggestions.csv).
Rules agreed 7 Dec (codebook v1.1): stage = where the problem started; I7 inside
the stage, S8 only when the review is mainly about support; new_or_existing =
did they have a working account before the problem.
I chose not to hand-check rows 61-300, so final tags are the LLM's for all
300. `source` records who decided each row. My raw blind tags are kept so
the agreement score (kappa) can be reproduced.
"""
import pandas as pd

s = pd.read_excel("data/labelling/label_sheet.xlsx")
c = pd.read_csv("data/labelling/llm_suggestions.csv").fillna("")
d = s[["row", "reviewId", "set", "app", "score", "stage", "issue_1", "issue_2",
       "new_or_existing", "confident"]].merge(c, on=["row", "reviewId"])
d = d.rename(columns={"stage": "human_stage", "issue_1": "human_issue_1",
                      "issue_2": "human_issue_2", "new_or_existing": "human_new_or_existing",
                      "confident": "human_confident"})
d["human_stage"] = d["human_stage"].astype(str).str.strip().replace({"s0": "S0", "nan": ""})
d["stage"], d["issue_1"], d["issue_2"] = d.c_stage, d.c_i1, d.c_i2
d["new_or_existing"], d["note"] = d.c_ne, d.c_note
blind = d["set"] == "blind"
d["source"] = "llm_only"
d.loc[blind & (d.human_stage == d.stage), "source"] = "both_agree"
d.loc[blind & (d.human_stage != d.stage), "source"] = "llm_under_agreed_rules"
d["funnel"] = d.stage.isin(["S1", "S2a", "S2b", "S3", "S4", "S5"])
cols = ["reviewId", "app", "score", "set", "stage", "issue_1", "issue_2",
        "new_or_existing", "funnel", "note", "source", "human_stage",
        "human_issue_1", "human_issue_2", "human_new_or_existing", "human_confident"]
d[cols].fillna("").to_csv("data/labels_gold.csv", index=False)

# Counts only (sample is 50 per app, so these are NOT population shares).
out = []
out.append(d.stage.value_counts().rename("n").to_frame())
pd.crosstab(d.app, d.stage).to_csv("outputs/labels_stage_by_app.csv")
pd.crosstab(d.stage, d.new_or_existing).to_csv("outputs/labels_stage_by_user.csv")
d.stage.value_counts().to_csv("outputs/labels_stage_counts.csv")
d.issue_1.value_counts().to_csv("outputs/labels_issue_counts.csv")
d.note[d.note != ""].value_counts().to_csv("outputs/labels_codebook_gaps.csv")
print(d.source.value_counts().to_dict())
print(d.stage.value_counts().to_dict())
print(pd.crosstab(d.app, d.stage))
print(pd.crosstab(d.stage, d.new_or_existing))
print(d.issue_1.value_counts().to_dict())
print(d.note[d.note != ""].value_counts().to_dict())
