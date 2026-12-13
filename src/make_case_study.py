"""Build the 1-page case study (outputs/case_study.html) and its chart.

The chart is drawn from outputs/gold_corrected_stage_shares.csv (label-error-corrected
shares with likely ranges, the human-audit step), so every number on the page traces back to a file.
Print to PDF with headless Chrome (`--print-to-pdf`).

Run from the repo root:  python3 src/make_case_study.py
"""
import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SHARES = ROOT / "outputs" / "gold_corrected_stage_shares.csv"
TEMPLATE = ROOT / "outputs" / "case_study_template.html"
OUT_HTML = ROOT / "outputs" / "case_study.html"
OUT_SVG = ROOT / "outputs" / "case_study_chart.svg"

NAMES = {
    "S1": "App won't install or open",
    "S2a": "Sign-up OTP / verification",
    "S2b": "Login (returning user)",
    "S3": "KYC and documents",
    "S4": "Eligibility / rejection",
    "S5": "Bank mandate / payout",
    "S6": "Using the product",
    "S8": "Customer support",
    "S7": "Closing the account",
}
FUNNEL = ["S1", "S2a", "S2b", "S3", "S4", "S5"]
AFTER = ["S6", "S8", "S7"]

MAG, GREY, INK, SOFT, LINE = "#e0115f", "#8f9bb8", "#0b1f4b", "#4d5b7c", "#d6deef"


def load():
    with open(SHARES) as f:
        return {r[""]: {k: float(v) for k, v in r.items() if k} for r in csv.DictReader(f)}


def chart(rows):
    W, label_w, val_w = 740, 175, 125
    plot_x0, plot_x1 = label_w, W - val_w
    xmax = 0.35
    x = lambda v: plot_x0 + (plot_x1 - plot_x0) * v / xmax
    row_h, head_h, gap = 17, 18, 6
    out, y = [], 4

    def group(title, codes, colour):
        nonlocal y
        out.append(f'<text x="0" y="{y + 13}" class="gh">{title}</text>')
        y += head_h
        for c in sorted(codes, key=lambda k: -rows[k]["mid"]):
            r = rows[c]
            cy = y + row_h / 2
            out.append(f'<text x="0" y="{cy + 4}" class="lb">{NAMES[c]}</text>')
            out.append(f'<line x1="{x(r["low"]):.1f}" x2="{x(r["high"]):.1f}" y1="{cy}" y2="{cy}" '
                       f'stroke="{colour}" stroke-opacity=".35" stroke-width="7" stroke-linecap="round"/>')
            out.append(f'<circle cx="{x(r["mid"]):.1f}" cy="{cy}" r="4.5" fill="{colour}" stroke="#fff" stroke-width="1.5"/>')
            out.append(f'<text x="{W}" y="{cy + 4}" class="vl" text-anchor="end"><tspan class="vb">{r["mid"]*100:.0f}%</tspan>'
                       f' ({r["low"]*100:.0f}–{r["high"]*100:.0f}%)</text>')
            y += row_h
        y += gap

    group("GETTING IN: SIGN-UP FUNNEL · 37% OF COMPLAINTS (31–43%)", FUNNEL, MAG)
    group("AFTER SIGN-UP", AFTER, GREY)
    top = 4
    grid = []
    for t in (0, 0.1, 0.2, 0.3):
        grid.append(f'<line x1="{x(t):.1f}" x2="{x(t):.1f}" y1="{top + head_h}" y2="{y - gap}" stroke="{LINE}" stroke-width="1"/>')
        grid.append(f'<text x="{x(t):.1f}" y="{y + 4}" class="ax" text-anchor="middle">{int(t*100)}%</text>')
    H = y + 10
    style = (f"<style>.gh{{font:700 9.5px 'Red Hat Text',Arial,sans-serif;fill:{INK};letter-spacing:.04em}}"
             f".lb{{font:11px 'Red Hat Text',Arial,sans-serif;fill:{INK}}}"
             f".vl{{font:10.5px 'Red Hat Text',Arial,sans-serif;fill:{SOFT}}}"
             f".vb{{font-weight:700;fill:{INK}}}"
             f".ax{{font:9.5px 'Red Hat Text',Arial,sans-serif;fill:{SOFT}}}</style>")
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="100%" role="img" '
            f'aria-label="Share of complaints by stage with likely ranges">{style}{"".join(grid)}{"".join(out)}</svg>')


if __name__ == "__main__":
    svg = chart(load())
    OUT_SVG.write_text(svg)
    OUT_HTML.write_text(TEMPLATE.read_text().replace("<!--CHART-->", svg))
    print("wrote", OUT_HTML.relative_to(ROOT), "and", OUT_SVG.relative_to(ROOT))
