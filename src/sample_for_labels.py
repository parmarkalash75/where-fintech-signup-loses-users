"""Draw the 300-review labelling sample and build the labelling spreadsheet.

Sample: NLP-ready reviews rated 1-3 stars, 50 per app (stratified so OneCard,
61% of complaints, doesn't drown out the smaller apps). Random seed 42.
The first 10 per app (60 total) are the BLIND set: label these without
looking at any suggested tags.

Writes data/labelling/label_sheet.xlsx (GITIGNORED: contains review text).
Only review IDs and tags ever leave this folder (data/labels_gold.csv).
"""
import pandas as pd
from openpyxl import load_workbook
from openpyxl.worksheet.datavalidation import DataValidation
from openpyxl.styles import Alignment, Font, PatternFill

SEED, PER_APP, BLIND_PER_APP = 42, 50, 10
STAGES = ["S0", "S1", "S2a", "S2b", "S3", "S4", "S5", "S6", "S7", "S8"]
ISSUES = ["none", "I1", "I2", "I3", "I4", "I5", "I6", "I7", "I8"]

df = pd.read_csv("data/processed/reviews_clean.csv")
ok = df["nlp_ready"].astype(str).str.lower().isin(["true", "1"])
base = df[ok & (df["score"] <= 3)]

parts = []
for app, g in base.groupby("app"):
    s = g.sample(n=min(PER_APP, len(g)), random_state=SEED).copy()
    s["set"] = ["blind"] * BLIND_PER_APP + ["check"] * (len(s) - BLIND_PER_APP)
    parts.append(s)
sample = pd.concat(parts)
# Blind set first, then the rest; shuffle within each so apps are mixed.
sample = pd.concat([
    sample[sample["set"] == "blind"].sample(frac=1, random_state=SEED),
    sample[sample["set"] == "check"].sample(frac=1, random_state=SEED),
])
sheet = sample[["reviewId", "set", "app", "score", "month", "text"]].copy()
sheet.insert(0, "row", range(1, len(sheet) + 1))
for c in ["suggested_stage", "suggested_issue", "stage", "issue_1", "issue_2",
          "new_or_existing", "confident", "note"]:
    sheet[c] = ""

out = "data/labelling/label_sheet.xlsx"
sheet.to_excel(out, index=False, sheet_name="labels")

wb = load_workbook(out)
ws = wb["labels"]
cols = {c.value: c.column_letter for c in ws[1]}
n = ws.max_row
def dv(options, col):
    v = DataValidation(type="list", formula1='"' + ",".join(options) + '"', allow_blank=True)
    ws.add_data_validation(v)
    v.add(f"{cols[col]}2:{cols[col]}{n}")
dv(STAGES, "stage"); dv(ISSUES, "issue_1"); dv(ISSUES, "issue_2")
dv(["new", "existing", "unclear"], "new_or_existing"); dv(["yes", "no"], "confident")
ws.column_dimensions[cols["text"]].width = 80
for r in ws.iter_rows(min_row=2):
    r[ws[1].index(next(c for c in ws[1] if c.value == "text"))].alignment = Alignment(wrap_text=True, vertical="top")
for c in ws[1]:
    c.font = Font(bold=True)
yellow = PatternFill("solid", fgColor="FFF2CC")
for col in ["stage", "issue_1", "issue_2", "new_or_existing", "confident"]:
    ws[f"{cols[col]}1"].fill = yellow
ws.freeze_panes = "B2"
wb.save(out)

print("sampled:", len(sheet))
print(sample.groupby(["app", "set"]).size().unstack())
