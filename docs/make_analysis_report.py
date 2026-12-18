"""Build docs/ANALYSIS-REPORT.docx: one Word document that describes every analysis
made in this project, with figures and a plain account of what was done.

Run:   python docs/make_analysis_report.py
       python docs/make_analysis_report.py --out my_report.docx

Needs matplotlib and python-docx (pip install matplotlib python-docx).

The existing charts are read from docs/images/. Four extra charts (shot quality,
first-generation machine learning, shrinkage) are drawn here and written to
docs/images/analysis-report/. The numbers in those four charts and in the text are the
ones printed by the scripts and saved in analysis/SHOT-QUALITY.md,
ml_analysis/METRICS-SUMMARY.md, docs/BEST-RESULTS.md and analysis/project_report.txt.
"""
import argparse
import os
import re

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

HERE = os.path.dirname(os.path.abspath(__file__))
IMAGES = os.path.join(HERE, "images")
WORK = os.path.join(IMAGES, "work-report")
EXTRA = os.path.join(IMAGES, "analysis-report")
DEFAULT_OUT = os.path.join(HERE, "ANALYSIS-REPORT.docx")

NAVY = "#102a43"
RED = "#c0392b"
GREEN = "#2e8b57"
GREY = "#7f8c8d"
GOLD = "#d4a017"


# ---------------------------------------------------------------------------
# four extra charts
# ---------------------------------------------------------------------------
def style(ax):
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    ax.grid(axis="y", alpha=0.25)


def save(fig, name):
    os.makedirs(EXTRA, exist_ok=True)
    path = os.path.join(EXTRA, name)
    fig.savefig(path, dpi=150, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    return path


def chart_shot_quality():
    """Two panels: value by zone, and the defender-distance effect with its margin."""
    fig, (a, b) = plt.subplots(1, 2, figsize=(11, 4.2))
    zones = ["Rim\n(554)", "Corner 3\n(99)", "Above-break 3\n(414)", "2-pt jumper\n(255)"]
    pps = [1.188, 1.030, 1.007, 0.745]
    a.bar(zones, pps, color=[GREEN, GREY, GREY, RED])
    a.axhline(1.034, color=NAVY, ls="--", lw=1)
    a.text(3.45, 1.045, "all shots 1.034", ha="right", fontsize=8, color=NAVY)
    for i, v in enumerate(pps):
        a.text(i, v + 0.015, "%.3f" % v, ha="center", fontsize=9)
    a.set_ylim(0, 1.4)
    a.set_ylabel("points per shot")
    a.set_title("Where the shot is taken (1,322 shots)", fontsize=10)
    style(a)

    labels = ["< 2 ft\n(199)", "2-4 ft\n(510)", "4-6 ft\n(331)", "6-10 ft\n(212)", "10+ ft\n(70)"]
    effect = [-0.168, -0.051, 0.045, 0.127, 0.251]
    margin = [0.142, 0.094, 0.130, 0.178, 0.294]
    colours = [RED if v < 0 else GREEN for v in effect]
    b.bar(labels, effect, yerr=margin, color=colours, capsize=4)
    b.axhline(0, color="black", lw=0.8)
    b.set_ylabel("points per shot vs same-location baseline")
    b.set_title("Closest defender distance (bars: 95% margin)", fontsize=10)
    style(b)
    fig.tight_layout()
    return save(fig, "a1-shot-quality.png")


def chart_first_generation_ml():
    """Shot models and pick models against their own reference lines."""
    fig, (a, b) = plt.subplots(1, 2, figsize=(11, 4.2))
    names = ["Gradient\nboosting", "Logistic\nregression", "Vendor\nshotQuality"]
    auc = [0.582, 0.641, 0.696]
    err = [0.055, 0.054, 0.051]
    a.bar(names, auc, yerr=err, capsize=4, color=[GREY, GREY, GREEN])
    a.axhline(0.5, color=RED, ls="--", lw=1)
    a.text(2.45, 0.505, "no skill 0.50", ha="right", fontsize=8, color=RED)
    for i, v in enumerate(auc):
        a.text(i, 0.46, "%.3f" % v, ha="center", color="white", fontsize=9, fontweight="bold")
    a.set_ylim(0.4, 0.8)
    a.set_ylabel("AUC on 430 held-out shots")
    a.set_title("Will the shot go in? (our models vs the vendor)", fontsize=10)
    style(a)

    names2 = ["Logistic", "Gradient\nboosting", "Neural net\ntiny", "Neural net\ndeeper", "Random\nforest"]
    auc2 = [0.465, 0.465, 0.463, 0.468, 0.490]
    b.axhspan(0.46, 0.54, color=GREY, alpha=0.25)
    b.text(4.45, 0.532, "no-skill band 0.46-0.54", ha="right", fontsize=8, color="#444444")
    b.bar(names2, auc2, color=GREY)
    for i, v in enumerate(auc2):
        b.text(i, v + 0.004, "%.3f" % v, ha="center", fontsize=9)
    b.set_ylim(0.40, 0.60)
    b.set_ylabel("AUC (5-fold, unseen picks)")
    b.set_title("How does a pick end? (823 picks)", fontsize=10)
    style(b)
    fig.tight_layout()
    return save(fig, "a2-first-generation-ml.png")


def chart_shrinkage():
    """Raw effect against the shrunk effect under different noise assumptions."""
    fig, ax = plt.subplots(figsize=(7.5, 4.2))
    labels = ["Raw\n(project.py)", "Shrunk\nnoise x0.60", "Shrunk\nnoise x0.75",
              "Shrunk\nnoise x1.00\n(default)", "Shrunk\nnoise x1.25+"]
    values = [-0.238, -0.156, -0.128, -0.070, -0.024]
    colours = [RED, GREY, GREY, GREEN, GREY]
    ax.bar(labels, values, color=colours)
    ax.errorbar([3], [-0.070], yerr=[[0.077], [0.078]], color="black", capsize=5, lw=1.2)
    ax.axhline(0, color="black", lw=0.8)
    for i, v in enumerate(values):
        ax.text(i, v - 0.014, "%.3f" % v, ha="center", va="top", fontsize=9)
    ax.set_ylim(-0.30, 0.03)
    ax.set_ylabel("switch effect, points per pick")
    ax.set_title("Huertas against a switch: the effect shrinks once noise is removed", fontsize=10)
    style(ax)
    fig.tight_layout()
    return save(fig, "a3-shrinkage.png")


# ---------------------------------------------------------------------------
# Word helpers
# ---------------------------------------------------------------------------
class Doc:
    def __init__(self):
        self.d = Document()
        self.fig = 0
        sec = self.d.sections[0]
        sec.left_margin = sec.right_margin = Cm(2.2)
        sec.top_margin = sec.bottom_margin = Cm(2.0)
        normal = self.d.styles["Normal"]
        normal.font.name = "Calibri"
        normal.font.size = Pt(10.5)

    def heading(self, text, level=1):
        return self.d.add_heading(text, level=level)

    def _runs(self, par, text, size=None, italic=False):
        text = text.replace("`", "")
        for i, part in enumerate(re.split(r"\*\*", text)):
            if not part:
                continue
            run = par.add_run(part)
            run.bold = i % 2 == 1
            run.italic = italic
            if size:
                run.font.size = Pt(size)

    def para(self, text, italic=False, size=None, space_after=6):
        p = self.d.add_paragraph()
        self._runs(p, text, size, italic)
        p.paragraph_format.space_after = Pt(space_after)
        return p

    def bullets(self, items, numbered=False):
        style = "List Number" if numbered else "List Bullet"
        for item in items:
            p = self.d.add_paragraph(style=style)
            self._runs(p, item)
            p.paragraph_format.space_after = Pt(2)

    def code(self, text):
        p = self.d.add_paragraph()
        run = p.add_run(text)
        run.font.name = "Consolas"
        run.font.size = Pt(9)
        p.paragraph_format.left_indent = Cm(0.6)
        p.paragraph_format.space_after = Pt(6)

    def table(self, header, rows, widths=None, size=9):
        t = self.d.add_table(rows=1, cols=len(header))
        t.style = "Table Grid"
        t.alignment = WD_TABLE_ALIGNMENT.CENTER
        for i, text in enumerate(header):
            cell = t.rows[0].cells[i]
            cell.text = ""
            run = cell.paragraphs[0].add_run(text)
            run.bold = True
            run.font.size = Pt(size)
            run.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
            shade = OxmlElement("w:shd")
            shade.set(qn("w:val"), "clear")
            shade.set(qn("w:color"), "auto")
            shade.set(qn("w:fill"), "102A43")
            cell._tc.get_or_add_tcPr().append(shade)
        for row in rows:
            cells = t.add_row().cells
            for i, text in enumerate(row):
                cells[i].text = ""
                self._runs(cells[i].paragraphs[0], str(text), size)
        if widths:
            for row in t.rows:
                for i, w in enumerate(widths):
                    row.cells[i].width = Cm(w)
        self.d.add_paragraph().paragraph_format.space_after = Pt(4)

    def image(self, path, caption, width_cm=16.0):
        if not os.path.exists(path):
            self.para("[figure missing: %s]" % os.path.basename(path), italic=True)
            return
        self.fig += 1
        p = self.d.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.add_run().add_picture(path, width=Cm(width_cm))
        c = self.d.add_paragraph()
        c.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = c.add_run("Figure %d. %s" % (self.fig, caption))
        run.italic = True
        run.font.size = Pt(9)
        c.paragraph_format.space_after = Pt(10)

    def page_break(self):
        self.d.add_page_break()

    def save(self, path):
        self.d.save(path)


# ---------------------------------------------------------------------------
# the document
# ---------------------------------------------------------------------------
def build(path):
    a1 = chart_shot_quality()
    a2 = chart_first_generation_ml()
    a3 = chart_shrinkage()

    r = Doc()
    title = r.d.add_heading("Every Analysis in This Project", level=0)
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    sub = r.d.add_paragraph()
    sub.alignment = WD_ALIGN_PARAGRAPH.CENTER
    sub.add_run("How to Stop the Best Pick-and-Roll Player in Spain\n"
                "Liga ACB 2025-2026, SkillCorner Open Data (Basketball)").italic = True

    # ---- 0. overview ------------------------------------------------------
    r.heading("1. What is in this document", 1)
    r.para("This document describes each analysis made in the project: the question it asked, "
           "what was done, the figure that shows the result, and how far the result can be trusted. "
           "The analyses build on each other. The first one explored the whole dataset and led to the "
           "main study. The later ones checked, widened and tested that study.")
    r.table(
        ["#", "Analysis", "Script", "Question"],
        [
            ["A1", "First pass over the dataset", "analysis/analyze.py", "Can the data be trusted, and how does the league play?"],
            ["A2", "Main study of Marcelinho Huertas", "analysis/project.py", "Does his output depend on how the screen is defended?"],
            ["A3", "Noise removal (shrinkage)", "ml_analysis/ml_project.py", "How much of the effect is small-sample luck?"],
            ["A4", "Scouting cards and role boards", "analysis/scouting.py", "Can the same method rank every player fairly?"],
            ["A5", "What makes a shot better", "analysis/shot_quality.py", "Which features go with a made shot?"],
            ["A6", "First machine-learning models", "ml_analysis/*.py", "Can a model predict a shot or a pick outcome?"],
            ["A7", "Stricter machine-learning models", "ml_analysis/improved_models.py", "Do richer inputs and a stricter test change that?"],
        ],
        widths=[1.0, 5.0, 4.8, 6.0],
    )
    r.para("**Data.** SkillCorner Open Data (Basketball), Liga ACB 2025-2026. Three layers are used: "
           "season aggregates for 293 of 327 games (shots, drives, picks), event data for 10 fully tracked "
           "games (about 72,000 records) and raw tracking at 25 frames per second for those 10 games. "
           "The data is not part of the repository.")
    r.image(os.path.join(WORK, "w1-system-pipeline.png"),
            "How the three data layers feed the scripts and the reports.")

    # ---- A1 ---------------------------------------------------------------
    r.page_break()
    r.heading("2. A1 - First pass over the dataset", 1)
    r.para("**Script:** `analysis/analyze.py`. **Saved output:** `analysis/report.txt`. "
           "**Run time:** about 4 seconds.", size=10)
    r.heading("What was done", 2)
    r.bullets([
        "Read the season shot table (321 player-team rows) and removed the 5 traded-player 'total' rows, "
        "so league sums are not counted twice.",
        "Converted everything to **points per shot (PPS)**, because a percentage cannot compare a two with a three.",
        "Loaded the 10 event files (20 event families) and rebuilt every final score from raw shots and free throws.",
        "Checked whether the vendor's `shotQuality` rating is calibrated, by sorting shots into ten groups.",
        "Streamed one 25 fps tracking file to measure position accuracy and the physical load of each player.",
    ])
    r.heading("What it found", 2)
    r.table(
        ["Result", "Number"],
        [
            ["Shots analysed", "38,029 (season aggregates)"],
            ["Most valuable zone", "restricted area, 1.355 PPS"],
            ["Least valuable zone", "mid-range, 0.811 PPS"],
            ["Open against closely guarded", "1.373 against 0.970 PPS (an open look is worth about 0.40 points more)"],
            ["Best and worst shot type", "dunk 1.667, floater 0.535 PPS"],
            ["`shotQuality` calibration", "made rate rises from 19.6% (lowest tenth) to 82.6% (highest tenth)"],
            ["Final scores rebuilt from events", "10 of 10 exact"],
            ["Tracking error", "0.84 ft when the player was detected, 4.36 ft when the position was estimated"],
        ],
        widths=[5.5, 11.0],
    )
    r.image(os.path.join(IMAGES, "07-league-shot-value.png"),
            "League-wide value of a shot by court zone, against how often each shot is taken.")
    r.para("**How far to trust it.** The zone and contest figures come from the full season tables. "
           "The shot-type and tracking figures come from 10 games. This pass is descriptive: it found "
           "the subject and made the data trustworthy, but it tests no hypothesis.")

    # ---- A2 ---------------------------------------------------------------
    r.page_break()
    r.heading("3. A2 - The main study: Marcelinho Huertas", 1)
    r.para("**Script:** `analysis/project.py`. **Saved output:** `analysis/project_report.txt` (582 lines). "
           "**Write-up:** `analysis/REPORT.md`. **Run time:** 3 to 12 seconds, standard library only.", size=10)
    r.heading("The question", 2)
    r.para("If you had to play Lenovo Tenerife next week, how would you defend Huertas? "
           "The data records whether each screen was defended **over**, **under**, **switch**, ice or blitz, "
           "which makes this testable.")
    r.heading("What was done", 2)
    r.bullets([
        "**Chose the subject from the data, not first.** Of 314 player-team rows, Huertas leads the 26 handlers "
        "with 250+ direct picks in both volume (664) and efficiency (0.914 points per pick; peer average 0.715).",
        "**Wrote the hypotheses and decision rule before the result.** H1: his output depends on the coverage. "
        "H0: it does not. Reject H0 if best minus worst coverage exceeds **0.150** points per pick.",
        "**Audited the data.** Duplicate ids, traded-player rows, grain and coverage totals were checked "
        "(99.99% of picks accounted for). All 10 final scores rebuilt exactly.",
        "**Ran the test** on the three coverages with at least 20 picks (ice and blitz have 2 and 1).",
        "**Cross-checked against the 26 peers** to see whether the effect is general.",
        "**Looked for a mechanism:** shoot, pass and turnover rates, shot type and score rate by coverage, "
        "with Wilson 95% intervals.",
        "**Checked it on raw data** in the one tracked game he played, streaming 154,021 frames.",
    ], numbered=True)
    r.image(os.path.join(IMAGES, "03-league-context.png"),
            "Why this subject: volume against efficiency for the 26 busiest handlers.")
    r.heading("The test", 2)
    r.table(
        ["Coverage", "Picks", "Points per pick", "Reading"],
        [
            ["Under", "119", "1.160", "best of any peer against any coverage"],
            ["Over", "431", "0.907", "very good, the neutral default (64.9% of his picks)"],
            ["Switch", "111", "0.676", "below the 0.715 peer average"],
        ],
        widths=[3.0, 2.0, 3.5, 8.0],
    )
    r.para("The spread is **0.484**, 3.2 times the 0.150 threshold, so H0 is rejected. "
           "His score rate falls to 10.8% against a switch, from 27.1% (over) and 34.5% (under); "
           "the intervals do not overlap.")
    r.image(os.path.join(IMAGES, "01-coverage-efficiency.png"),
            "Points per pick against each coverage, with his season figure and the peer average.")
    r.image(os.path.join(IMAGES, "02-usage-vs-value.png"),
            "How often each coverage is used against how well it works. The one that works is used least.")
    r.heading("Is it general, and why might it happen?", 2)
    r.para("Only **14 of 26** handlers do worse against a switch, and the peer mean effect is -0.024. "
           "Huertas is the second most affected (-0.238, z = -1.75). So this is a finding about him, not a league rule.")
    r.image(os.path.join(IMAGES, "04-peer-check.png"),
            "The same test applied to all 26 handlers. The effect is specific to him.")
    r.para("Against a switch he shoots less (28.8% of picks, from 42.0% over) and passes more (64.9%). "
           "Two-point shooting falls from 81.0% to 31.8% (few attempts), turnovers rise to 12.6%, and "
           "his assist-opportunity rate is at its highest (34.2%). The switch seems to hurt his finishing, not his vision. "
           "In the tracked game his p95 speed ranks 18th of 23 players: a hint, not proof.")
    r.image(os.path.join(IMAGES, "05-mechanism.png"),
            "Four panels showing how his behaviour changes against a switch.")
    r.image(os.path.join(IMAGES, "06-shot-map.png"),
            "All 17 shots he took in the one tracked game (11 made).", width_cm=12.0)
    r.heading("What it is worth, and the limits", 2)
    r.para("Switching his screens instead of the current mix would save about **5.8 points per game** on the raw numbers. "
           "That is an upper bound: it assumes he does not adapt, the worst coverage was picked after looking at the same "
           "data, and A3 shows the real effect is probably smaller. Five of the ten tracked games were decided by five points or fewer.")

    # ---- A3 ---------------------------------------------------------------
    r.page_break()
    r.heading("4. A3 - Removing the noise (empirical-Bayes shrinkage)", 1)
    r.para("**Script:** `ml_analysis/ml_project.py` (Model 2). **Numbers:** `ml_analysis/METRICS-SUMMARY.md` section 2.", size=10)
    r.heading("What was done", 2)
    r.para("A handler with few picks against a switch will show an extreme number partly by luck. "
           "The script takes each of the 26 peers' switch effect, estimates how much of the spread between "
           "handlers is just sampling noise, and pulls every value toward the group mean by that share. "
           "It repeats the calculation with the noise assumed larger and smaller, to see how much the answer depends on it.")
    r.table(
        ["Quantity", "Value"],
        [
            ["Peers", "26 handlers"],
            ["Share of the spread that is sampling noise", "87%"],
            ["Huertas raw switch effect", "-0.238 (standard error 0.086)"],
            ["Weight on his own number", "0.21"],
            ["Huertas shrunk switch effect", "-0.070 (rough 95% range -0.147 to +0.008)"],
        ],
        widths=[7.5, 9.0],
    )
    r.image(a3, "The switch effect for Huertas, raw and shrunk under different noise assumptions.", width_cm=12.5)
    r.para("**Reading.** The direction survives and the size does not: the true effect is probably "
           "closer to -0.07 than to -0.24, and the range includes zero. This is why the 5.8 points per game "
           "is presented as an upper bound. An earlier version of the script produced a circular result and "
           "was replaced by the standard-error formula used here.")

    # ---- A4 ---------------------------------------------------------------
    r.page_break()
    r.heading("5. A4 - Scouting cards and role boards", 1)
    r.para("**Script:** `analysis/scouting.py`. **Write-up:** `analysis/SCOUTING.md`. **Run time:** under 1 second.", size=10)
    r.heading("What was done", 2)
    r.para("The method of A2 was applied to every player the season tables can judge, with the noise removal of A3 "
           "on every ranking. Ids that belong to one person are merged first. The output is one scouting card for each of the "
           "26 busiest handlers, a one-page sheet, and four role boards.")
    r.table(
        ["Board", "Players ranked", "Share of the raw spread that is noise"],
        [
            ["Shooters", "108", "41%"],
            ["Pick-and-roll handlers", "81", "41%"],
            ["Screeners", "55", "29%"],
            ["Drivers", "69", "49%"],
        ],
        widths=[5.5, 4.5, 6.5],
    )
    r.image(os.path.join(WORK, "w2-scouting-sheet.png"),
            "Raw best-minus-worst coverage gap against the noise-adjusted gap for the busiest handlers.")
    r.image(os.path.join(WORK, "w3-role-boards.png"),
            "The four role boards, with the noise removed from each ranking.")
    r.para("**Reading.** Huertas's raw gap of 0.484 becomes 0.205 once adjusted, and his switch effect is "
           "-0.070 (range -0.156 to +0.016), worth about 1.7 points per game against 5.8 raw. "
           "19 of the 26 handlers have a lean toward one coverage and 7 have none. Another handler's raw gap of 0.430 "
           "falls to 0.033, which shows how easily one raw number misleads. The cards are a screened list for a scout, not a verdict.")

    # ---- A5 ---------------------------------------------------------------
    r.page_break()
    r.heading("6. A5 - What makes one shot better than another", 1)
    r.para("**Script:** `analysis/shot_quality.py`. **Write-up:** `analysis/SHOT-QUALITY.md`. **Run time:** about 7 seconds. No model is fitted.", size=10)
    r.heading("What was done", 2)
    r.para("For each of 1,322 shots in the 10 tracked games (597 made, 1.034 points per shot), the script takes the tracking frame "
           "at release and the frames 0.5 s and 1 s earlier, and builds 30 features in five groups: location, defensive "
           "pressure, movement, spacing and game context. Each feature is compared with the average for shots from the same "
           "spot, and then ranked by a stratified AUC inside three zones (rim, two-point jumper, three). Missed shots on which the shooter "
           "was fouled (111) and shots with no location (26) are left out. The defender distance recomputed from tracking "
           "matches the event field on 99.5% of shots.")
    r.image(a1, "Value of a shot by zone, and the effect of the closest defender once location is removed.")
    r.table(
        ["Rank", "Feature", "AUC"],
        [
            ["1", "Closest defender distance", "0.572"],
            ["2", "Catch-and-shoot", "0.552"],
            ["3", "Mean distance to the four teammates", "0.544"],
            ["4", "Dribbles before the shot (fewer is better)", "0.453"],
        ],
        widths=[2.0, 10.0, 3.0],
    )
    r.para("**Reading.** Location comes first, defender distance second: shots with the closest defender 6 ft or more away score "
           "+0.158 per shot (282 shots), inside 2 ft -0.168 (199 shots). A shot with no pass first is worth -0.219. "
           "Game context changes which shots a team takes far more than how good a given shot is. Raw FG% by defender "
           "distance looks flat because close defenders go with rim shots. These are associations, 30 features were tested, "
           "and the best single AUC is 0.572, so every effect is small.")

    # ---- A6 ---------------------------------------------------------------
    r.page_break()
    r.heading("7. A6 - First machine-learning models", 1)
    r.para("**Scripts:** `ml_project.py`, `pick_outcome_model.py`, `model_comparison.py`, `metrics_report.py`, "
           "`neural_network_test.py`. **Numbers:** `ml_analysis/METRICS-SUMMARY.md`. All use a fixed seed (42), so a re-run gives the same figures.", size=10)
    r.heading("What was done", 2)
    r.bullets([
        "**Shot model.** Logistic regression and gradient boosting predict whether a shot goes in, from defender distance, "
        "shot distance, a three-point flag and shot type. Tested on 430 held-out shots and compared with the vendor's own score.",
        "**Pick-outcome model.** A random forest predicts whether a direct pick ends well for the handler (scored or created a scoring chance), "
        "using coverage, screen location, quarter and similar inputs. 823 picks, 5-fold cross-validation, every pick scored by a model that never saw it.",
        "**Model comparison.** Random forest, logistic regression and gradient boosting on identical folds, then a full metric suite "
        "(accuracy, precision, recall, F1, confusion matrix, Brier score, log loss) and two small neural networks.",
        "**No-skill band.** With 823 picks, a model with no skill still lands at about 0.5. The 95% luck range is 0.460 to 0.540, "
        "and only a value above 0.540 counts as evidence of skill.",
    ])
    r.image(a2, "Left: shot models against the vendor score. Right: pick models against the no-skill band.")
    r.table(
        ["Question", "Answer"],
        [
            ["Does our shot model beat the vendor's `shotQuality`?", "No. Vendor AUC 0.696 against 0.641 and 0.582; the differences exclude zero."],
            ["Can coverage, location and quarter predict a pick outcome?", "No. Every model sits inside 0.460 to 0.540."],
            ["Does the choice of model matter?", "No. The best-to-worst gap (0.025) is smaller than the fold-to-fold noise (0.033). Overfitting differs: boosting +0.164, forest +0.102, logistic +0.074."],
            ["Do the models support or contradict A2?", "Neither. They cannot predict outcomes, so they say nothing about the switch effect."],
        ],
        widths=[6.5, 10.0],
    )
    r.para("**Reading.** This is a useful negative result. It says not to build a pick-by-pick predictor from these inputs, and it "
           "shows that the vendor's shipped score is the one to use.")

    # ---- A7 ---------------------------------------------------------------
    r.page_break()
    r.heading("8. A7 - Stricter machine-learning models", 1)
    r.para("**Script:** `ml_analysis/improved_models.py`. **Write-up:** `ml_analysis/README.md`. **Run time:** about 18 seconds.", size=10)
    r.heading("What was done", 2)
    r.para("A6 used few inputs and a single split. This pass adds richer inputs (contest level, shot clock, and player season rates "
           "computed without the 10 games) and a stricter test: **leave-one-game-out**, so a model never sees the game it is scored on. "
           "Every result has a 95% range, and models are compared with a paired bootstrap on the same shots.")
    r.table(
        ["Model", "AUC", "95% range", "Reading"],
        [
            ["Shot model, old inputs", "0.622", "-", "starting point"],
            ["Shot model v2 (richer inputs)", "0.668", "0.638 - 0.696", "paired gain +0.046 (range +0.024 to +0.068)"],
            ["Vendor `shotQuality`", "0.715", "-", "still the best"],
            ["Pick model, shot clock + handler quality", "0.563", "0.521 - 0.603", "first model above the no-skill band"],
        ],
        widths=[6.0, 2.0, 3.5, 5.0],
    )
    r.image(os.path.join(WORK, "w4-shot-model.png"), "Shot-make models under leave-one-game-out testing.")
    r.image(os.path.join(WORK, "w5-pick-model.png"), "Pick-outcome models against the no-skill band.")
    r.para("**Reading.** Contest level gives most of the gain (0.665 falls to 0.630 without it). Picks with 18 to 24 seconds left on the shot clock "
           "end well 62.0% of the time, against 40.6% with 0 to 6 seconds left: the clock matters more than the coverage. "
           "The 0.563 pick model uses inputs chosen after looking at the same 823 picks, so treat it as a lead to confirm on new games, not a proof.")

    # ---- summary ----------------------------------------------------------
    r.page_break()
    r.heading("9. All results in one table", 1)
    r.table(
        ["#", "Result", "Number", "Solid or lead?"],
        [
            ["A1", "Every final score rebuilt from events", "10 of 10", "solid"],
            ["A1", "Most and least valuable shot zone", "1.355 and 0.811 PPS", "solid (season tables)"],
            ["A2", "Huertas is first in volume and efficiency of 26", "664 picks, 0.914 PPP", "solid"],
            ["A2", "Best and worst coverage for him", "under 1.160, switch 0.676", "solid direction, size uncertain"],
            ["A2", "Spread against the threshold", "0.484 against 0.150", "solid direction"],
            ["A2", "Effect is general across the league", "14 of 26 hurt", "no: specific to him"],
            ["A2", "Speed rank in the tracked game", "18th of 23", "hint, one game"],
            ["A3", "Noise share of the spread between handlers", "87%", "solid"],
            ["A3", "Shrunk switch effect", "-0.070", "best estimate, range includes zero"],
            ["A4", "Huertas gap, raw and adjusted", "0.484 and 0.205", "solid method, cautious value"],
            ["A5", "Best single feature of a made shot", "defender distance, AUC 0.572", "association, small"],
            ["A6", "Our shot model against the vendor", "0.641 against 0.696", "vendor wins"],
            ["A6", "Pick-outcome models", "AUC 0.46 to 0.54", "no skill detected"],
            ["A7", "Best shot model", "AUC 0.668", "real gain, below vendor 0.715"],
            ["A7", "Best pick model", "AUC 0.563", "lead, to confirm"],
        ],
        widths=[1.1, 7.0, 4.6, 4.0],
        size=8.5,
    )
    r.heading("What none of this can say", 2)
    r.bullets([
        "The season aggregates are offence only, so nothing here is about defence.",
        "Detailed events and tracking exist for 10 games, and Huertas plays in one of them.",
        "Coverage labels come from a model, not a coach, and the worst coverage was picked after looking at the same data.",
        "Positions come from broadcast video: about 1.5 ft average error, and 4 to 5 ft when a position is estimated.",
        "The shot-quality results are associations. Better players get better looks.",
    ])
    r.heading("How to reproduce", 2)
    r.code("python analysis/analyze.py           # A1\n"
           "python analysis/project.py           # A2\n"
           "python ml_analysis/ml_project.py     # A3 and the first shot model\n"
           "python analysis/scouting.py          # A4\n"
           "python analysis/shot_quality.py      # A5\n"
           "python ml_analysis/model_comparison.py   # A6 (and the other ml_analysis scripts)\n"
           "python ml_analysis/improved_models.py    # A7")
    r.para("A2 and A1 need only Python. A3, A6 and A7 need numpy and scikit-learn. "
           "The data must be cloned next to the project; see the README.")
    r.para("**Data credit:** SkillCorner Open Data (Basketball), Liga ACB 2025-2026.", size=9)
    r.save(path)
    return r.fig


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--out", default=DEFAULT_OUT, help="output .docx path")
    args = parser.parse_args()
    n = build(args.out)
    print("wrote %s with %d figures" % (args.out, n))


if __name__ == "__main__":
    main()
