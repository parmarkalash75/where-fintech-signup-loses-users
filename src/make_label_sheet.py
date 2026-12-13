"""Build my blind labelling sheet: 200 NEW complaint reviews (the human-audit step quality pass).

Usage (from the repo root):  python src/make_label_sheet.py

Picks 200 of the 2,473 complaint reviews that nobody has hand-labelled yet:
  - 120 RANDOM, stratified by app (gives an honest, unbiased AI-vs-human score)
  - 80 TARGETED where the AI was least sure (to find its error patterns):
      40 new-vs-existing: AI said "unclear" on a sign-up stage (20),
         or "existing" on an app-won't-open/login complaint (20)
      40 stage: AI said "no detail" (S0) but the word model saw a stage (20),
         or the two models disagree on sign-up yes/no, lowest confidence first (20)
All 300 reviews already labelled in the first labelling round (which include my blind 60) are excluded.
The 200 are shuffled together, so I can't tell random from targeted.

Outputs
  data/processed/label_sheet_200.xlsx  the sheet (contains review text: gitignored, NEVER commit)
  data/labels_200_key.csv              row number -> reviewId + pool (no text, no AI tags; safe to commit)
The AI tags are NOT in either file.
"""
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
SEED = 2026
STAGES = ["S0", "S1", "S2a", "S2b", "S3", "S4", "S5", "S6", "S7", "S8"]
ISSUES = ["none", "I1", "I2", "I3", "I4", "I5", "I6", "I7", "I8", "I9", "I10", "I11"]
FUNNEL = {"S1", "S2a", "S2b", "S3", "S4", "S5"}


def pick(pool, n, rng, taken, sort_by=None):
    pool = pool[~pool.reviewId.isin(taken)]
    if sort_by is not None:  # least sure first
        pool = pool.sort_values(sort_by).head(n)
    else:
        pool = pool.sample(n=min(n, len(pool)), random_state=rng.integers(1e9))
    return pool.reviewId.tolist()


def main():
    rng = np.random.default_rng(SEED)
    f = pd.read_csv(ROOT / "outputs/final_tags.csv")
    c = pd.read_csv(ROOT / "outputs/classified_tags.csv")
    gold = pd.read_csv(ROOT / "data/labels_gold.csv")
    m = f.merge(c[["reviewId", "stage_pred", "stage_conf", "funnel_pred", "funnel_conf"]], on="reviewId")
    m = m[(m.source == "llm_D") & ~m.reviewId.isin(gold.reviewId)]
    print(f"eligible (not yet hand-labelled): {len(m)}")

    taken, rows = set(), []
    # 1. random 120, stratified by app (proportional; at least 8 per app)
    share = m.app.value_counts(normalize=True)
    alloc = (share * 120).round().astype(int).clip(lower=8)
    alloc[alloc.idxmax()] += 120 - alloc.sum()
    for app, n in alloc.items():
        ids = pick(m[m.app == app], n, rng, taken)
        taken |= set(ids); rows += [(i, "random") for i in ids]

    # 2. targeted 80
    word_funnel = m.funnel_pred.eq("funnel")
    pools = [
        ("t_newexist_unclear", m[m.stage.isin(FUNNEL) & m.new_or_existing.eq("unclear")], 20, None),
        ("t_newexist_existing", m[m.stage.isin({"S1", "S2b"}) & m.new_or_existing.eq("existing")], 20, None),
        ("t_stage_S0", m[m.stage.eq("S0") & m.stage_pred.ne("S0")], 20, "stage_conf"),
        ("t_stage_funnel_split", m[m.funnel.ne(word_funnel)], 20, "funnel_conf"),
    ]
    for name, pool, n, sort_by in pools:
        ids = pick(pool, n, rng, taken, sort_by)
        taken |= set(ids); rows += [(i, name) for i in ids]

    key = pd.DataFrame(rows, columns=["reviewId", "pool"]).sample(frac=1, random_state=SEED).reset_index(drop=True)
    key.insert(0, "n", range(1, len(key) + 1))
    assert len(key) == 200 and key.reviewId.is_unique

    txt = pd.read_csv(ROOT / "data/processed/reviews_clean.csv", usecols=["reviewId", "app", "score", "text"])
    sheet = key.merge(txt, on="reviewId", how="left")
    assert sheet.text.notna().all(), "some reviews have no text"
    key.to_csv(ROOT / "data/labels_200_key.csv", index=False)
    write_xlsx(sheet, ROOT / "data/processed/label_sheet_200.xlsx")
    print(key.pool.value_counts().to_string())
    print("by app (all 200):"); print(sheet.app.value_counts().to_string())
    print("wrote data/processed/label_sheet_200.xlsx and data/labels_200_key.csv (no text printed)")


GUIDE = [
    ("HOW TO FILL", "One row per review. Pick from the drop-downs in the yellow columns. ~30 seconds each. Don't overthink: first sensible reading wins."),
    ("", "stage = where in the journey it went wrong. issue = what kind of problem. new_or_existing = was this person still signing up?"),
    ("", "If a 1-3 star review is actually praise or neutral: positive = yes, stage S0, issue none."),
    ("", "Save often. You can stop and come back; blank rows are fine until you finish."),
    ("STAGE", ""),
    ("S0", "Not about a stage. ONLY when nothing at all is said about what went wrong ('worst app'). One word like 'rejected', 'OTP', 'KYC' is enough for a real stage."),
    ("S1", "Install/open: app won't open, crashes on launch, stuck loading."),
    ("S2a", "Sign-up verification, NEW user: OTP/SIM/email check fails while creating an account."),
    ("S2b", "Login, RETURNING user: can't get into an account they already had."),
    ("S3", "KYC/documents: PAN, Aadhaar, selfie, video KYC, DigiLocker. Also: portfolio/account linking that NEVER worked (first-time fetch)."),
    ("S4", "Eligibility/offer: rejected, not eligible, low or no limit, offer withdrawn."),
    ("S5", "Mandate/disbursal: e-NACH/autopay set-up, bank check, card or money not received."),
    ("S6", "Using the product: EMI, charges, payments, statements, features, update broke something, collections, spam. Linking that USED to work and stopped."),
    ("S7", "Exit/data: can't close or delete account, data deletion."),
    ("S8", "Customer support at any stage: no reply, ticket closed, no way to reach a human."),
    ("ISSUE", ""),
    ("none", "Pure anger, no detail (goes with S0)."),
    ("I1", "Technical failure: OTP never comes, crash, error screen, endless loading."),
    ("I2", "Dead end: stuck with no way forward or back (no skip, no edit)."),
    ("I3", "Decision without a reason: rejected / limit cut / offer gone, no explanation."),
    ("I4", "Too much asked / consent: too many permissions, bundled consent, unwanted data asks."),
    ("I5", "Cost and charges: high interest, hidden or processing fees, penalties."),
    ("I6", "Slow or long: takes days, too many steps, waiting."),
    ("I7", "No support response: can't reach a human, ticket ignored."),
    ("I8", "Unwanted change: an update or redesign made it worse."),
    ("I9", "Collections conduct: recovery agents calling family/contacts, threats, abuse."),
    ("I10", "Missing feature / request: nothing broke, wants a feature."),
    ("I11", "Unwanted contact: spam calls, SMS, ads (not about dues)."),
    ("NEW OR EXISTING", ""),
    ("new", "Still signing up / first use. 'Can't get the OTP to make my account.' 'Applied for my first loan, rejected.'"),
    ("existing", "Already a customer. 'Used the app for a year, now can't log in.' 'Repaid my last loan, now not eligible.'"),
    ("unclear", "Can't tell. 'Loan rejected' with nothing else -> unclear. Don't guess."),
]


def write_xlsx(sheet, path):
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Font, PatternFill
    from openpyxl.worksheet.datavalidation import DataValidation

    wb = Workbook()
    ws = wb.active
    ws.title = "label"
    head = ["n", "app", "stars", "review", "stage", "issue", "new_or_existing", "positive", "note (optional)"]
    ws.append(head)
    for r in sheet.itertuples():
        ws.append([r.n, r.app, int(r.score), r.text, None, None, None, None, None])
    yellow = PatternFill("solid", fgColor="FFF2CC")
    for cell in ws[1]:
        cell.font = Font(bold=True)
    for col, w in zip("ABCDEFGHI", [5, 10, 6, 80, 9, 8, 15, 9, 25]):
        ws.column_dimensions[col].width = w
    last = len(sheet) + 1
    for row in ws.iter_rows(min_row=2, max_row=last):
        row[3].alignment = Alignment(wrap_text=True, vertical="top")
        for c in row[4:8]:
            c.fill = yellow
    for col, opts in [("E", STAGES), ("F", ISSUES), ("G", ["new", "existing", "unclear"]), ("H", ["yes"])]:
        dv = DataValidation(type="list", formula1='"' + ",".join(opts) + '"', allow_blank=True)
        ws.add_data_validation(dv)
        dv.add(f"{col}2:{col}{last}")
    ws.freeze_panes = "E2"

    g = wb.create_sheet("codebook v2")
    for a, b in GUIDE:
        g.append([a, b])
    g.column_dimensions["A"].width = 18
    g.column_dimensions["B"].width = 120
    for row in g.iter_rows():
        row[0].font = Font(bold=True)
        row[1].alignment = Alignment(wrap_text=True)
    wb.save(path)


if __name__ == "__main__":
    main()
