"""
MAKE WORK REPORT - build a Word (.docx) summary of the work done on this project,
with charts.

WHAT IT PRODUCES
----------------
  docs/WORK-REPORT.docx            the report (overwritten on every run)
  docs/images/work-report/*.png    five new charts drawn by this script
                                   (the seven charts of docs/make_charts.py in
                                   docs/images/ are only read, never changed)

WHERE THE NUMBERS COME FROM
---------------------------
The scouting and machine-learning numbers are NOT typed in by hand. The script
runs analysis/scouting.py (about 10 s) and ml_analysis/improved_models.py (about
50 s), reads their printed output and draws the charts from it. Numbers about the
first-generation work (analyze.py, project.py, the first ML scripts) are quoted
from analysis/ANALYSIS-SYSTEM.md, which was checked against fresh runs.

As a guard against stale text, the key numbers quoted in the report are compared
with the fresh output first (see EXPECTED_*). If any differs, the script stops
and lists the differences instead of writing a report that contradicts the code.

Run (from the project root):
    python docs/make_work_report.py
    python docs/make_work_report.py --out my_report.docx
    python docs/make_work_report.py --scouting-output s.txt --ml-output m.txt
        (reuse saved outputs of the two scripts instead of re-running them)

Needs: matplotlib and python-docx (pip install matplotlib python-docx), plus
numpy and scikit-learn for improved_models.py.
"""
import argparse
import ast
import datetime
import os
import re
import subprocess
import sys

try:
    import matplotlib
    matplotlib.use("Agg")          # draw to files only, no window
    import matplotlib.pyplot as plt
    from matplotlib.patches import FancyBboxPatch
    from docx import Document
    from docx.enum.text import WD_ALIGN_PARAGRAPH
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn
    from docx.shared import Cm, Pt, RGBColor
except ImportError as error:
    sys.exit("This script needs matplotlib and python-docx "
             "(pip install matplotlib python-docx). Missing: %s" % error)

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
IMAGES = os.path.join(HERE, "images")                    # charts of make_charts.py
NEW_IMAGES = os.path.join(IMAGES, "work-report")         # charts of this script
DEFAULT_DOCX = os.path.join(HERE, "WORK-REPORT.docx")
SCOUTING = os.path.join(ROOT, "analysis", "scouting.py")
IMPROVED = os.path.join(ROOT, "ml_analysis", "improved_models.py")
DOCUMENTED_SCRIPTS = [SCOUTING, IMPROVED, os.path.abspath(__file__)]

# Colours shared by all charts and table headers.
C_ACCENT = "#1f3b73"     # main dark blue
C_LIGHT = "#a9bcd9"      # light blue: "before" / raw values
C_NEW = "#d9822b"        # orange: things added in this work
C_GREY = "#8c8c8c"       # benchmark / reference
C_BAD = "#b23b3b"        # red: a negative change

# Numbers quoted in the report text. They must match the fresh output.
EXPECTED_ML = {
    ("shots", "v1 logistic regression"): 0.622,
    ("shots", "v2 average of both"): 0.668,
    ("shots", "vendor shotQuality / 100 (benchmark)"): 0.715,
    ("picks", "v1 logistic (coverage, location, qtr)"): 0.450,
    ("picks", "v2 logistic (all new inputs)"): 0.514,
    ("picks", "compact logistic (clock + handler)*"): 0.563,
}
EXPECTED_BOARD_SIZES = {"SHOOTERS": 108, "PICK-AND-ROLL HANDLERS": 81, "SCREENERS": 55, "DRIVERS": 69}
EXPECTED_HUERTAS = {"raw": 0.484, "adj": 0.205, "effect": -0.070}

# For each role board: positions of (raw value, standard error, adjusted value)
# among the numeric columns printed after the team name, and the metric label.
BOARD_COLUMNS = {
    "SHOOTERS": (1, 2, 3, "field-goal points per attempt"),
    "PICK-AND-ROLL HANDLERS": (2, 3, 4, "points per pick"),
    "SCREENERS": (1, 2, 3, "points per pick as screener"),
    "DRIVERS": (2, 3, 4, "points per drive"),
}

# The seven existing charts of docs/make_charts.py, with the caption used here.
EXISTING_CHARTS = {
    "01": ("01-coverage-efficiency.png",
           "Huertas: points per pick against each coverage (under 1.160, over 0.907, switch 0.676)."),
    "02": ("02-usage-vs-value.png",
           "How often each coverage is used against him, versus how well it works."),
    "03": ("03-league-context.png",
           "Why this player: the 26 busiest handlers, volume against efficiency."),
    "04": ("04-peer-check.png",
           "Peer check: the switch effect for every peer (league-wide -0.024, Huertas -0.238)."),
    "05": ("05-mechanism.png",
           "Mechanism: what he does differently against the switch."),
    "06": ("06-shot-map.png",
           "Where his shots come from in the tracked game."),
    "07": ("07-league-shot-value.png",
           "League context: points per shot and volume by court zone."),
}


# ---------------------------------------------------------------------------
# Getting the numbers
# ---------------------------------------------------------------------------
def run_script(path):
    """Run one project script and return its printed output (stops on failure)."""
    print("running %s ..." % os.path.relpath(path, ROOT))
    env = dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONDONTWRITEBYTECODE="1")
    proc = subprocess.run([sys.executable, path], cwd=os.path.dirname(path), env=env,
                          capture_output=True, text=True, encoding="utf-8")
    if proc.returncode != 0:
        sys.exit("%s failed (exit code %d):\n%s" % (path, proc.returncode, proc.stderr[-2000:]))
    return proc.stdout


def is_number(token):
    """True for tokens such as 186, 1.409, -0.070 or 24.7%."""
    return re.match(r"^[+-]?\d+(\.\d+)?%?$", token) is not None


def parse_scouting(text):
    """Read the scouting sheet and the four role boards from scouting.py output.

    Returns (sheet, boards). sheet is a list of dicts, one per handler, in
    printed order. boards maps a board name to a dict with its minimum volume,
    size, board average, noise share and rows (name, team, raw, se, adj)."""
    sheet, boards, section = [], {}, None
    sheet_row = re.compile(r"^(?P<team>[A-Za-z][^\d]*?)\s+(?P<ppp>\d\.\d{3})\s+(?P<raw>\d\.\d{3})\s+"
                           r"(?P<adj>\d\.\d{3})\s+(?P<defend>\S+)"
                           r"(?:\s+(?P<effect>[+-]\d\.\d{3})\s+(?P<call>[a-z]+))?\s+(?P<avoid>\S+)")
    for line in text.splitlines():
        if line.startswith("PART "):
            # A new part starts: work out which one, if it is one we read.
            section = None
            if line.startswith("PART 2 - SCOUTING SHEET"):
                section = "sheet"
            header = re.search(r"ROLE BOARD: (.+) \(([^()]*), n=(\d+)\)$", line)
            if header:
                name = next(key for key in BOARD_COLUMNS if header.group(1).startswith(key))
                section = name
                boards[name] = {"minimum": header.group(2), "n": int(header.group(3)),
                                "average": None, "noise": None, "rows": []}
            continue
        if section == "sheet" and len(line) > 23 and line[:22].strip():
            # Fixed layout: 22-character name, one space, then team and numbers.
            match = sheet_row.match(line[23:])
            if match:
                row = match.groupdict()
                sheet.append({"name": line[:22].strip(), "team": row["team"].strip(),
                              "ppp": float(row["ppp"]), "raw": float(row["raw"]),
                              "adj": float(row["adj"]), "defend": row["defend"],
                              "effect": float(row["effect"]) if row["effect"] else None,
                              "call": row["call"], "avoid": row["avoid"]})
        elif section in BOARD_COLUMNS:
            board = boards[section]
            average = re.search(r"Board average (\d\.\d{3})", line)
            noise = re.search(r"about (\d+)% of the spread", line)
            if average:
                board["average"] = float(average.group(1))
            if noise:
                board["noise"] = int(noise.group(1))
            if re.match(r"^\s*\d+ \S", line) and len(line) > 27:
                # Fixed layout: 3-character rank, space, 22-character name, space.
                tokens = line[27:].split()
                first = next(i for i, token in enumerate(tokens) if is_number(token))
                values = tokens[first:]
                i_raw, i_se, i_adj, _ = BOARD_COLUMNS[section]
                board["rows"].append({"name": line[4:26].strip(), "team": " ".join(tokens[:first]),
                                      "raw": float(values[i_raw]), "se": float(values[i_se]),
                                      "adj": float(values[i_adj])})
    return sheet, boards


def parse_ml(text):
    """Read the score tables, paired comparisons, drop-one check, shot-clock
    table and accuracy table from improved_models.py output."""
    split = text.index("PART 2 - PICK-OUTCOME MODEL")
    parts = {"shots": text[:split], "picks": text[split:text.index("VERDICT")]}
    score = re.compile(r"^\s{2}(?P<label>\S.*?)\s+AUC (?P<auc>\d\.\d{3}) \((?P<low>\d\.\d{3})-"
                       r"(?P<high>\d\.\d{3})\)\s+Brier (?P<brier>\d\.\d{4})", re.M)
    out = {}
    for name, part in parts.items():
        out[name] = {m.group("label"): {k: float(m.group(k)) for k in ("auc", "low", "high", "brier")}
                     for m in score.finditer(part)}
    shots, picks = parts["shots"], parts["picks"]
    out["shot_base_brier"] = float(re.search(r"always guess the average\s+Brier (\d\.\d{4})", shots).group(1))
    out["shot_count"] = int(re.search(r"shots: (\d+) usable", shots).group(1))
    out["shot_made"] = float(re.search(r"\((\d+\.\d)% made\)", shots).group(1))
    out["paired"] = [(m.group(1).strip(), float(m.group(2)), float(m.group(3)), float(m.group(4)),
                      m.group(5).strip())
                     for m in re.finditer(r"^\s+(v2 average - .+?)\s+([+-]\d\.\d{3}) \(([+-]\d\.\d{3}) "
                                          r"to ([+-]\d\.\d{3})\)\s+(.+)$", shots, re.M)]
    out["drop"] = [(m.group(1).strip(), float(m.group(2)), float(m.group(3)))
                   for m in re.finditer(r"without (.+?)\s+AUC (\d\.\d{3}) \(([+-]\d\.\d{3})\)", shots)]
    band = re.search(r"no-skill AUC band (\d\.\d{3})-(\d\.\d{3})", picks)
    out["band"] = (float(band.group(1)), float(band.group(2)))
    out["pick_count"] = int(re.search(r"picks: (\d+) direct picks", picks).group(1))
    out["pick_positive"] = float(re.search(r"(\d+\.\d)% positive; no-skill", picks).group(1))
    out["pick_base_brier"] = float(re.search(r"average scores Brier (\d\.\d{4})", picks).group(1))
    out["clock"] = [(float(m.group(1)), float(m.group(2)), int(m.group(3)), float(m.group(4)))
                    for m in re.finditer(r"(\d+\.\d)-\s*(\d+\.\d) s left:\s+(\d+) picks, (\d+\.\d)% positive",
                                         picks)]
    accuracy_part = picks[picks.index("Accuracy at"):]
    out["accuracy"] = [(m.group(1).strip(), float(m.group(2)))
                       for m in re.finditer(r"^\s{2}(\S.*?)\s+(\d+\.\d)%$", accuracy_part, re.M)]
    return out


def check_expected(sheet, boards, ml):
    """List every quoted number that no longer matches the fresh output."""
    problems = []
    for (part, label), value in EXPECTED_ML.items():
        found = ml[part].get(label, {}).get("auc")
        if found is None or abs(found - value) > 0.0005:
            problems.append("ML %s '%s': report says %.3f, output gives %s" % (part, label, value, found))
    for name, size in EXPECTED_BOARD_SIZES.items():
        found = boards.get(name, {}).get("n")
        if found != size:
            problems.append("board %s: report says n=%d, output gives %s" % (name, size, found))
    huertas = next((row for row in sheet if row["name"] == "Marcelinho Huertas"), None)
    if huertas is None:
        problems.append("Huertas not found on the scouting sheet")
    else:
        for key, value in EXPECTED_HUERTAS.items():
            if huertas[key] is None or abs(huertas[key] - value) > 0.0005:
                problems.append("Huertas %s: report says %.3f, output gives %s" % (key, value, huertas[key]))
    if len(sheet) != 26:
        problems.append("scouting sheet: expected 26 handlers, found %d" % len(sheet))
    return problems


def code_stats(path):
    """Docstring and comment counts of one Python file, measured with ast."""
    text = open(path, encoding="utf-8").read()
    tree = ast.parse(text)
    definitions = [node for node in ast.walk(tree)
                   if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef))]
    lines = text.splitlines()
    return {"file": os.path.relpath(path, ROOT).replace("\\", "/"),
            "lines": len(lines),
            "module_doc": ast.get_docstring(tree) is not None,
            "definitions": len(definitions),
            "documented": sum(1 for node in definitions if ast.get_docstring(node)),
            "comments": sum(1 for line in lines if line.strip().startswith("#")),
            "non_ascii": sum(1 for line in lines if any(ord(c) > 127 for c in line))}


# ---------------------------------------------------------------------------
# Charts
# ---------------------------------------------------------------------------
def style(ax):
    """Common look: no top/right frame, light grid behind the data."""
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    ax.grid(axis="x", color="#e5e5e5", linewidth=0.8)
    ax.set_axisbelow(True)


def save(fig, name):
    """Write one chart into NEW_IMAGES and return its path."""
    path = os.path.join(NEW_IMAGES, name)
    fig.savefig(path, dpi=150, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    return path


def chart_pipeline():
    """Block diagram of the analysis system; parts added in this work in orange."""
    fig, ax = plt.subplots(figsize=(11, 7.4))
    ax.set_xlim(0, 1)
    ax.set_ylim(-0.04, 1)
    ax.axis("off")

    def box(x, y, w, h, title, body, new=False):
        """Draw one rounded box centred on (x, y); return (x, y, h) for arrow()."""
        colour = C_NEW if new else C_ACCENT
        ax.add_patch(FancyBboxPatch((x - w / 2, y - h / 2), w, h, boxstyle="round,pad=0.01",
                                    facecolor="white", edgecolor=colour, linewidth=2))
        # Title hangs from the top edge, body sits on the bottom edge, so the
        # two can never overlap as long as the box is tall enough.
        ax.text(x, y + h / 2 - 0.012, title, ha="center", va="top", fontsize=10.5,
                fontweight="bold", color=colour)
        ax.text(x, y - h / 2 + 0.014, body, ha="center", va="bottom", fontsize=8.6, color="#333333",
                linespacing=1.35)
        return x, y, h

    def arrow(start, end, label=None):
        """Arrow from the bottom of one box to the top of another."""
        (x1, y1, h1), (x2, y2, h2) = start, end
        ax.annotate("", xy=(x2, y2 + h2 / 2 + 0.01), xytext=(x1, y1 - h1 / 2 - 0.01),
                    arrowprops=dict(arrowstyle="->", color="#555555", linewidth=1.3))
        if label:
            ax.text((x1 + x2) / 2 + 0.01, (y1 - h1 / 2 + y2 + h2 / 2) / 2, label, fontsize=7.8,
                    color="#555555", style="italic")

    ax.text(0.5, 0.985, "opendata-basketball/data  (SkillCorner, Liga ACB 2025-26, read-only)",
            ha="center", va="top", fontsize=11, fontweight="bold", color=C_GREY)
    agg = box(0.18, 0.855, 0.29, 0.155, "Season aggregates",
              "3 CSV tables, 293 of 327 games\nshots / picks / drives per player")
    events = box(0.5, 0.855, 0.29, 0.155, "Dynamic events",
                 "10 games, 20 event families\nshots, picks, drives, passes ...")
    tracking = box(0.82, 0.855, 0.29, 0.155, "Tracking",
                   "10 games, 25 frames per second\npositions, speed, distance")
    stage1 = box(0.5, 0.615, 0.44, 0.155, "Stage 1 - analysis/analyze.py",
                 "Explore and validate all three layers\n(shot value, score rebuild, tracking quality)")
    project = box(0.255, 0.375, 0.42, 0.155, "Stage 2 - analysis/project.py",
                  "Hypothesis test on one player (Huertas):\ndoes the screen coverage change his output?")
    scouting = box(0.75, 0.375, 0.42, 0.155, "Stage 2b - analysis/scouting.py  (new)",
                   "Same method for every player: 26 handler\ncards, scouting sheet, 4 role boards", new=True)
    charts = box(0.15, 0.115, 0.28, 0.155, "Stage 3 - docs/make_charts.py",
                 "7 PNG charts from\nproject.py's numbers")
    ml = box(0.48, 0.115, 0.3, 0.155, "Stage 4 - ml_analysis/*.py", "ML second opinion on\n823 picks + 1,433 shots")
    improved = box(0.825, 0.115, 0.3, 0.155, "improved_models.py  (new)",
                   "Richer leak-free inputs,\nleave-one-game-out test", new=True)
    for source in (agg, events, tracking):
        arrow(source, stage1)
    arrow(stage1, project, "coverage labels found")
    arrow(stage1, scouting)
    arrow(project, charts, "imports")
    arrow(project, ml, "challenged by")
    # Horizontal links between neighbouring boxes (gaps 0.465-0.54 and 0.63-0.675):
    # scouting.py imports project.py; improved_models.py extends Stage 4.
    ax.annotate("", xy=(0.538, 0.375), xytext=(0.467, 0.375),
                arrowprops=dict(arrowstyle="<-", color=C_NEW, linewidth=1.3))
    ax.text(0.5025, 0.39, "imports", fontsize=7.8, color=C_NEW, ha="center", va="bottom", style="italic")
    ax.annotate("", xy=(0.674, 0.115), xytext=(0.631, 0.115),
                arrowprops=dict(arrowstyle="->", color=C_NEW, linewidth=1.3))
    ax.text(0.5, -0.035, "Blue = existed before this work.  Orange = added in this work.  "
            "Stages 1, 2 and 2b need only Python 3 and only print.", ha="center", fontsize=8.6, color="#555555")
    return save(fig, "w1-system-pipeline.png")


def chart_scouting_sheet(sheet):
    """Raw vs noise-adjusted coverage spread for the 26 handlers."""
    rows = list(reversed(sheet))                  # largest adjusted spread at the top
    fig, ax = plt.subplots(figsize=(10, 9.2))
    y = range(len(rows))
    ax.barh([i + 0.2 for i in y], [r["raw"] for r in rows], height=0.4, color=C_LIGHT,
            label="raw spread (best minus worst coverage)")
    ax.barh([i - 0.2 for i in y], [r["adj"] for r in rows], height=0.4, color=C_ACCENT,
            label="noise-adjusted spread (the one to trust)")
    ax.axvline(0.15, color=C_NEW, linestyle="--", linewidth=1.2)
    # Extra room above the top bar so the rule label does not cover a handler.
    ax.set_ylim(-0.7, len(rows) + 0.9)
    ax.text(0.155, len(rows) - 0.35, "0.15 PPP decision rule of project.py", color=C_NEW, fontsize=8,
            va="bottom")
    ax.set_yticks(list(y))
    ax.set_yticklabels(["%s (%s)" % (r["name"], r["team"]) for r in rows], fontsize=8.3)
    # Right-hand note: the scouting call printed by scouting.py.
    for i, r in zip(y, rows):
        call = "defend: %s (%s)" % (r["defend"], r["call"]) if r["call"] else "no clear call"
        ax.text(max(r["raw"], r["adj"]) + 0.008, i, call, va="center", fontsize=7.4, color="#444444")
    ax.set_xlim(0, 0.66)
    ax.set_xlabel("Points per pick between his best and worst coverage", fontsize=9.5)
    ax.set_title("Scouting sheet: how much the screen coverage matters for each of the 26 busiest handlers\n"
                 "After noise adjustment most raw spreads shrink a lot; only Huertas stays clearly above the rule",
                 fontsize=11, fontweight="bold", color=C_ACCENT, loc="left")
    # Legend below the axis: inside the plot it would cover bars or call labels.
    ax.legend(loc="upper center", bbox_to_anchor=(0.4, -0.06), ncol=2, frameon=False, fontsize=8.5)
    style(ax)
    return save(fig, "w2-scouting-sheet.png")


def chart_role_boards(boards):
    """Top 10 of each role board: raw value with error bar and adjusted value."""
    fig, axes = plt.subplots(2, 2, figsize=(12, 9))
    for ax, name in zip(axes.flat, BOARD_COLUMNS):
        board = boards[name]
        rows = list(reversed(board["rows"][:10]))
        y = range(len(rows))
        ax.errorbar([r["raw"] for r in rows], list(y), xerr=[r["se"] for r in rows], fmt="o",
                    color=C_LIGHT, ecolor=C_LIGHT, capsize=3, label="raw +/- 1 standard error")
        ax.scatter([r["adj"] for r in rows], list(y), marker="D", color=C_ACCENT, zorder=3,
                   label="noise-adjusted (sets the rank)")
        ax.axvline(board["average"], color=C_GREY, linestyle=":", linewidth=1.2)
        ax.set_yticks(list(y))
        ax.set_yticklabels([r["name"] for r in rows], fontsize=8.3)
        ax.set_title("%s (n=%d, %s)\n%s; noise = %d%% of the spread"
                     % (name.title(), board["n"], board["minimum"], BOARD_COLUMNS[name][3], board["noise"]),
                     fontsize=9.5, fontweight="bold", color=C_ACCENT, loc="left")
        # Leave a strip below the 10th player for the board-average label.
        ax.set_ylim(-1.4, len(rows) - 0.4)
        ax.text(board["average"], -1.0, " board avg %.3f" % board["average"], fontsize=7.5, color=C_GREY,
                va="center")
        style(ax)
    handles, labels = axes[0, 0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="lower center", ncol=2, frameon=False, fontsize=8.5)
    fig.suptitle("Role boards: top 10 of each, ranked after noise adjustment",
                 fontsize=12.5, fontweight="bold", color=C_ACCENT, x=0.01, ha="left")
    fig.tight_layout(rect=(0, 0.04, 1, 0.96))     # keep room for the legend and the title
    return save(fig, "w3-role-boards.png")


def chart_shot_model(ml):
    """Shot model: AUC with 95% range per model, and the drop-one-group check."""
    fig, (left, right) = plt.subplots(1, 2, figsize=(12, 4.6), gridspec_kw={"width_ratios": [1.25, 1]})
    labels = list(ml["shots"])
    colours = [C_GREY if "vendor" in l else (C_LIGHT if l.startswith("v1") else C_ACCENT) for l in labels]
    values = [ml["shots"][l]["auc"] for l in labels]
    errors = [[ml["shots"][l]["auc"] - ml["shots"][l]["low"] for l in labels],
              [ml["shots"][l]["high"] - ml["shots"][l]["auc"] for l in labels]]
    y = list(range(len(labels)))[::-1]
    left.barh(y, values, color=colours, xerr=errors, capsize=3, ecolor="#444444")
    for yi, v in zip(y, values):
        left.text(v + 0.032, yi, "%.3f" % v, va="center", fontsize=8.5)
    left.set_yticks(y)
    left.set_yticklabels(labels, fontsize=8.5)
    left.set_xlim(0.5, 0.80)
    left.set_xlabel("AUC on unseen games (0.5 = coin flip), bars = 95% range", fontsize=9)
    left.set_title("Shot made or missed (%d shots, leave-one-game-out)\nlight = old inputs, dark = new inputs, "
                   "grey = vendor" % ml["shot_count"], fontsize=10, fontweight="bold", color=C_ACCENT, loc="left")
    style(left)

    names = [d[0] for d in ml["drop"]][::-1]
    deltas = [d[2] for d in ml["drop"]][::-1]
    right.barh(range(len(names)), deltas, color=[C_BAD if d < 0 else C_LIGHT for d in deltas])
    right.axvline(0, color="#444444", linewidth=0.8)
    right.set_yticks(range(len(names)))
    right.set_yticklabels(names, fontsize=8.5)
    right.set_xlabel("Change in AUC when this group is removed", fontsize=9)
    right.set_title("Which new inputs carry the gain\n(red = removing it hurts)", fontsize=10,
                    fontweight="bold", color=C_ACCENT, loc="left")
    style(right)
    fig.tight_layout()
    return save(fig, "w4-shot-model.png")


def chart_pick_model(ml):
    """Pick model: AUC against the no-skill band, and the shot-clock table."""
    fig, (left, right) = plt.subplots(1, 2, figsize=(12, 4.4), gridspec_kw={"width_ratios": [1.25, 1]})
    labels = list(ml["picks"])
    values = [ml["picks"][l]["auc"] for l in labels]
    errors = [[ml["picks"][l]["auc"] - ml["picks"][l]["low"] for l in labels],
              [ml["picks"][l]["high"] - ml["picks"][l]["auc"] for l in labels]]
    colours = [C_LIGHT if l.startswith("v1") else (C_NEW if l.startswith("compact") else C_ACCENT) for l in labels]
    y = list(range(len(labels)))[::-1]
    low, high = ml["band"]
    left.axvspan(low, high, color="#eeeeee", zorder=0)
    left.text((low + high) / 2, max(y) + 0.55, "no-skill band\n(luck alone)", ha="center", fontsize=8, color=C_GREY)
    left.errorbar(values, y, xerr=errors, fmt="none", ecolor="#444444", capsize=3)
    left.scatter(values, y, color=colours, s=80, zorder=3)
    for yi, v in zip(y, values):
        left.text(v, yi - 0.32, "%.3f" % v, ha="center", fontsize=8.5)
    left.set_yticks(y)
    left.set_yticklabels(labels, fontsize=8.5)
    left.set_xlim(0.38, 0.64)
    left.set_ylim(-0.7, max(y) + 1.1)
    left.set_xlabel("AUC on unseen games, bars = 95% range", fontsize=9)
    left.set_title("Pick ends well (%d direct picks, leave-one-game-out)\n* compact inputs chosen after looking: "
                   "a lead, not a proof" % ml["pick_count"], fontsize=10, fontweight="bold",
                   color=C_ACCENT, loc="left")
    style(left)

    names = ["%.0f-%.0f s" % (lo, hi) for lo, hi, _, _ in ml["clock"]]
    rates = [rate for _, _, _, rate in ml["clock"]]
    right.bar(names, rates, color=C_ACCENT)
    right.axhline(ml["pick_positive"], color=C_GREY, linestyle=":", linewidth=1.2)
    # Label at the far left, above the lowest bar, so it covers no bar.
    right.text(-0.45, ml["pick_positive"] + 1, "all picks %.1f%%" % ml["pick_positive"],
               ha="left", fontsize=8, color=C_GREY)
    for i, (_, _, count, rate) in enumerate(ml["clock"]):
        right.text(i, rate + 1, "%.0f%%\n(%d picks)" % (rate, count), ha="center", fontsize=8)
    right.set_ylim(0, 80)
    right.set_xlabel("Shot clock left at the screen", fontsize=9)
    right.set_ylabel("Picks that end well (%)", fontsize=9)
    right.set_title("The one clear pattern: time on the shot clock", fontsize=10, fontweight="bold",
                    color=C_ACCENT, loc="left")
    right.spines["top"].set_visible(False)
    right.spines["right"].set_visible(False)
    fig.tight_layout()
    return save(fig, "w5-pick-model.png")


# ---------------------------------------------------------------------------
# Word helpers
# ---------------------------------------------------------------------------
class Report:
    """Thin wrapper around python-docx that numbers figures and formats tables."""

    def __init__(self):
        """Create the document with page margins and the base font set."""
        self.doc = Document()
        self.figure = 0
        normal = self.doc.styles["Normal"]
        normal.font.name = "Calibri"
        normal.font.size = Pt(10.5)
        for section in self.doc.sections:
            section.left_margin = section.right_margin = Cm(2.0)
            section.top_margin = section.bottom_margin = Cm(1.8)

    def heading(self, text, level=1):
        """Add a heading (level 0 = document title)."""
        self.doc.add_heading(text, level)

    def para(self, text, style=None, italic=False, size=None):
        """Add a paragraph; text between ** pairs is printed in bold."""
        paragraph = self.doc.add_paragraph(style=style)
        # Odd-numbered pieces after splitting on ** are the bold ones.
        for i, piece in enumerate(text.split("**")):
            if piece:
                run = paragraph.add_run(piece)
                run.bold = i % 2 == 1
                run.italic = italic
                if size:
                    run.font.size = Pt(size)
        return paragraph

    def bullets(self, items, numbered=False):
        """Add a bulleted (or numbered) list; ** marks bold as in para()."""
        for item in items:
            self.para(item, style="List Number" if numbered else "List Bullet")

    def code(self, text):
        """Add a block of monospaced text (commands, console excerpts)."""
        for line in text.strip("\n").splitlines():
            paragraph = self.doc.add_paragraph()
            paragraph.paragraph_format.left_indent = Cm(0.6)
            paragraph.paragraph_format.space_after = Pt(0)
            run = paragraph.add_run(line if line else " ")
            run.font.name = "Consolas"
            run.font.size = Pt(8.5)
        self.doc.add_paragraph()

    def table(self, header, rows, font_size=9):
        """Add a grid table with a dark header row."""
        table = self.doc.add_table(rows=1, cols=len(header))
        table.style = "Table Grid"
        for cell, text in zip(table.rows[0].cells, header):
            cell.text = ""
            run = cell.paragraphs[0].add_run(text)
            run.bold = True
            run.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
            # Cell background colour needs the raw XML element w:shd.
            shading = OxmlElement("w:shd")
            shading.set(qn("w:val"), "clear")
            shading.set(qn("w:color"), "auto")
            shading.set(qn("w:fill"), C_ACCENT.lstrip("#").upper())
            cell._tc.get_or_add_tcPr().append(shading)
        for row in rows:
            cells = table.add_row().cells
            for cell, value in zip(cells, row):
                cell.text = ""
                self_para = cell.paragraphs[0]
                for i, piece in enumerate(str(value).split("**")):
                    if piece:
                        self_para.add_run(piece).bold = i % 2 == 1
        for row in table.rows:
            for cell in row.cells:
                for paragraph in cell.paragraphs:
                    for run in paragraph.runs:
                        run.font.size = Pt(font_size)
        self.doc.add_paragraph()

    def image(self, path, caption, width_cm=16.5):
        """Add a centred picture with a numbered caption (or a note if missing)."""
        if not os.path.exists(path):
            self.para("[Chart not found: %s - run docs/make_charts.py first]" % os.path.relpath(path, ROOT),
                      italic=True)
            return
        self.figure += 1
        self.doc.add_picture(path, width=Cm(width_cm))
        self.doc.paragraphs[-1].alignment = WD_ALIGN_PARAGRAPH.CENTER
        paragraph = self.para("Figure %d. %s" % (self.figure, caption), italic=True, size=9)
        paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER

    def page_break(self):
        """Start a new page."""
        self.doc.add_page_break()

    def save(self, path):
        """Write the .docx file."""
        self.doc.save(path)


# ---------------------------------------------------------------------------
# Report content
# ---------------------------------------------------------------------------
def write_report(path, sheet, boards, ml, charts, stats):
    """Assemble every section of the Word report and save it to `path`."""
    r = Report()
    r.doc.core_properties.title = "Liga ACB 2025-26 - analysis system, scouting and ML models"
    r.doc.core_properties.subject = "SkillCorner open basketball data"
    shots, picks = ml["shots"], ml["picks"]
    shot_gain = next(p for p in ml["paired"] if "v1" in p[0])
    huertas = next(row for row in sheet if row["name"] == "Marcelinho Huertas")
    clear = sum(1 for row in sheet if row["call"] == "clear")
    lean = sum(1 for row in sheet if row["call"] == "lean")
    switch = sum(1 for row in sheet if row["call"] and row["defend"] == "switch")
    avoid_under = sum(1 for row in sheet if row["avoid"] == "under")

    # --- Title page ---------------------------------------------------------
    r.heading("Liga ACB 2025-26: Analysis System, Player Scouting and Machine-Learning Models", 0)
    r.para("What was built on the SkillCorner open basketball data, what it found, and how it was checked.",
           italic=True)
    r.para("Project folder: c:\\Integration\\data_analyze_b    |    Generated: %s    |    "
           "Built by docs/make_work_report.py" % datetime.date.today().isoformat(), size=9)
    r.heading("Summary", 1)
    r.bullets([
        "**Explained the analysis system.** The analysis/ folder is a two-stage, standard-library-only "
        "pipeline on the data in opendata-basketball/: an exploratory scan (analyze.py) and a pre-registered "
        "hypothesis test on one player (project.py). ml_analysis/ is a separate second opinion. "
        "Documented in analysis/ANALYSIS-SYSTEM.md.",
        "**Checked how well the ML models fit.** The first shot model fitted moderately (AUC 0.641, vendor "
        "0.696); the pick models had no detectable skill (AUC about 0.46-0.49).",
        "**Confirmed the sports-analytics perspective** and mapped every element (question, metrics, "
        "tactics, peers, scouting report, game impact) to where it appears.",
        "**Built player scouting (analysis/scouting.py).** %d handler cards, a one-page scouting sheet and "
        "four role boards (shooters, handlers, screeners, drivers), every ranking noise-adjusted. "
        "Huertas stays the clearest case: raw coverage spread %.3f, adjusted %.3f." % (len(sheet),
                                                                                          huertas["raw"],
                                                                                          huertas["adj"]),
        "**Improved the ML models (ml_analysis/improved_models.py).** Shot model AUC %.3f -> %.3f under a "
        "stricter test (vendor %.3f). Pick model %.3f -> %.3f with all new inputs; %.3f with a compact model "
        "(a lead, because its inputs were chosen after looking)." % (
            shots["v1 logistic regression"]["auc"], shots["v2 average of both"]["auc"],
            shots["vendor shotQuality / 100 (benchmark)"]["auc"],
            picks["v1 logistic (coverage, location, qtr)"]["auc"], picks["v2 logistic (all new inputs)"]["auc"],
            picks["compact logistic (clock + handler)*"]["auc"]),
        "**Documented the code.** Every function in the new scripts has a docstring and the logic is "
        "commented; a re-run showed the output is unchanged line for line.",
    ])
    r.heading("Contents", 2)
    r.bullets(["1. The requests and what was delivered", "2. The data", "3. The analysis system",
               "4. Stage 1 - exploratory scan (analyze.py)", "5. Stage 2 - hypothesis test (project.py)",
               "6. Player scouting (scouting.py)", "7. Machine-learning models",
               "8. Code documentation and verification", "9. Files created or changed",
               "10. How to reproduce", "11. Limits and next steps", "Appendix - glossary"])
    r.page_break()

    # --- 1. Requests ------------------------------------------------------
    r.heading("1. The requests and what was delivered", 1)
    r.table(["#", "Request", "What was delivered", "Where"], [
        ["1", "What does the analysis folder do, why is ml_analysis separate? Explain the system built on "
              "opendata-basketball - check the data.",
         "Data checked layer by layer, both scripts re-run (outputs matched the saved copies), system "
         "described stage by stage.", "analysis/ANALYSIS-SYSTEM.md"],
        ["2", "Do the machine-learning models fit the data well?",
         "Model-by-model fit table on unseen data, with the no-skill band and the reasons.",
         "ANALYSIS-SYSTEM.md section 6.1"],
        ["3", "Is the analysis made from a sports-analytics perspective?",
         "Yes - table mapping each sports-analytics element to where it appears.",
         "ANALYSIS-SYSTEM.md section 5.1"],
        ["4", "Make the perspective of scouting players on their performances (B first, then C).",
         "(B) 26 handler cards + scouting sheet; (C) four league-wide role boards and a player lookup.",
         "analysis/scouting.py, analysis/SCOUTING.md"],
        ["5", "Can the machine-learning models be made better?",
         "Richer leak-free inputs, player priors without leakage, leave-one-game-out validation, "
         "95% ranges and paired comparisons.", "ml_analysis/improved_models.py, ml_analysis/README.md"],
        ["6", "Put docstrings and comments in each script.",
         "Docstrings on every function, comments on the logic; output verified unchanged.",
         "the two scripts above"],
        ["7", "Make a docx of what was done, with images.", "This document and its build script.",
         "docs/WORK-REPORT.docx, docs/make_work_report.py"],
    ])

    # --- 2. Data ----------------------------------------------------------
    r.heading("2. The data", 1)
    r.para("opendata-basketball/ is SkillCorner's public dataset for the Spanish Liga ACB, season 2025-2026. "
           "It is **read-only**: no script in the project writes to it. It has three layers, from wide and "
           "shallow to narrow and deep:")
    r.table(["Layer", "Files", "Coverage", "Good for"], [
        ["1. Season aggregates", "acb_shotsaggregates / picksaggregates / drivesaggregates _20252026.csv",
         "293 of 327 games; shots 326 rows x 308 columns, picks 319 x 684, drives 301 x 71",
         "Season statistics per player - the sample size needed to trust a number"],
        ["2. Dynamic events", "<gameId>_dynamic_events.json (+ game_data.json rosters)",
         "10 games, 20 event families (shots, picks, drives, passes, rebounds ...)",
         "Event detail: who, what, outcome, defender distance, coverage type"],
        ["3. Tracking", "<gameId>_tracking_data.jsonl.gz", "10 games, 25 frames per second, "
         "about 120,000-175,000 frames per game", "Positions, speed, distance, detection quality"],
    ])
    r.para("Two helper files complete it: matches.json (official final scores) and player_id_aliases.csv "
           "(9 players who carry two ids). **The key design idea:** each layer is used for what it is good "
           "at - aggregates for the statistics, events to check them and explain the mechanism, tracking for "
           "physical evidence.")

    # --- 3. System --------------------------------------------------------
    r.heading("3. The analysis system", 1)
    r.image(charts["pipeline"], "The analysis system. Orange boxes were added in this work.")
    r.table(["Folder / file", "Role", "Needs", "Writes files?"], [
        ["analysis/analyze.py", "Stage 1: explore and validate all three data layers", "Python 3 only", "No"],
        ["analysis/project.py", "Stage 2: hypothesis test and scouting report on one player", "Python 3 only", "No"],
        ["analysis/scouting.py (new)", "Stage 2b: scouting cards and role boards for every player",
         "Python 3 only", "No"],
        ["docs/make_charts.py", "Stage 3: 7 PNG charts from project.py's numbers", "matplotlib", "docs/images/"],
        ["ml_analysis/*.py", "Stage 4: machine-learning second opinion", "numpy, scikit-learn", "No"],
        ["ml_analysis/improved_models.py (new)", "Stronger, leak-free models, stricter test",
         "numpy, scikit-learn", "No"],
    ])
    r.para("**Why ml_analysis/ is separate:** (1) it needs numpy and scikit-learn, while analysis/ runs on a "
           "bare Python; (2) its role is to challenge the finding, not to produce it; (3) it works on a "
           "different unit - 823 single picks and 1,433 shots from the 10 tracked games - while project.py "
           "works from season totals over 293 games.")
    r.page_break()

    # --- 4. Stage 1 -------------------------------------------------------
    r.heading("4. Stage 1 - exploratory scan (analysis/analyze.py)", 1)
    r.para("Purpose: before choosing any question, find out what the data contains and whether it can be "
           "trusted. Three independent sections, one per data layer (about 216 lines of output, saved as "
           "analysis/report.txt, written up in analysis/ANALYSIS.md).")
    r.table(["Section", "Reads", "What it computes"], [
        ["section_shots", "shots aggregate (321 real rows after dropping 5 'total' rows)",
         "Points per shot by court zone and contest level; best scorers; shot creators vs shot takers"],
        ["section_events", "10 event files + rosters + matches.json",
         "Rebuilds all 10 final scores from made shots and free throws (10 of 10 exact); FG% by defender "
         "distance; calibration of the vendor shotQuality; pick-and-roll by coverage; how drives end"],
        ["section_tracking", "one tracking file (game 114086, 124,796 frames), streamed",
         "80.7% of positions directly detected; position error 0.84 ft seen vs 4.36 ft guessed; speeds; "
         "distance covered with a glitch filter"],
    ])
    r.image(os.path.join(IMAGES, EXISTING_CHARTS["07"][0]), EXISTING_CHARTS["07"][1])
    r.para("**What it led to:** the picks table labels every screen with the defensive coverage (over, under, "
           "switch, ice, blitz) - a rare detail that made a focused question possible.")

    # --- 5. Stage 2 -------------------------------------------------------
    r.heading("5. Stage 2 - hypothesis test (analysis/project.py)", 1)
    r.para("**Question:** Marcelinho Huertas (Lenovo Tenerife) has the most direct picks in the league (664) "
           "and the best points per pick (0.914, 1st of the 26 handlers with 250+ picks). Does his output "
           "depend on how the defence plays the screen? The decision rule was fixed before any result: reject "
           "'no effect' if the spread between his best and worst coverage exceeds **0.15 points per pick**.")
    r.image(os.path.join(IMAGES, EXISTING_CHARTS["03"][0]), EXISTING_CHARTS["03"][1], 14.5)
    r.table(["Step", "What it does"], [
        ["1 Objective", "Subject, question, hypotheses and the 0.15 PPP rule, stated before any result"],
        ["2 Data audit", "Source inventory, 4 quality checks, all 10 final scores rebuilt from raw events"],
        ["3A Context", "Peer group of 26 handlers; he ranks 1st in volume and efficiency (peer average 0.715)"],
        ["3B Coverage test", "Under 1.160, over 0.907, switch 0.676: spread 0.484 = 3.2x the rule, so 'no "
                             "effect' is rejected. League-wide switch effect only -0.024; his is -0.238"],
        ["3C Mechanism", "Shot, pass and turnover rates, 2pt/3pt profile, screen location per coverage"],
        ["3D Tracking", "His picks and shots in tracked game 184439; speed and distance from 154,021 frames"],
        ["4-5 Visuals, conclusions", "Scouting report ('switch every screen, never go under'), about 5.8 "
                                     "points per game as an upper bound, counter-strategy, limits"],
    ])
    r.image(os.path.join(IMAGES, EXISTING_CHARTS["01"][0]), EXISTING_CHARTS["01"][1], 14.5)
    r.image(os.path.join(IMAGES, EXISTING_CHARTS["04"][0]), EXISTING_CHARTS["04"][1], 14.5)
    r.image(os.path.join(IMAGES, EXISTING_CHARTS["05"][0]), EXISTING_CHARTS["05"][1])
    r.image(os.path.join(IMAGES, EXISTING_CHARTS["02"][0]), EXISTING_CHARTS["02"][1], 14.5)
    r.image(os.path.join(IMAGES, EXISTING_CHARTS["06"][0]), EXISTING_CHARTS["06"][1], 12.5)
    r.heading("5.1 Is it sports analytics?", 2)
    r.para("Yes. It starts from a coaching question and ends with decisions a staff can act on; statistics "
           "and code are the tools, not the goal.")
    r.bullets([
        "**Basketball question** - how to defend the league's best pick-and-roll handler.",
        "**Basketball metrics** - points per pick and per shot, so twos, threes, assists and turnovers count.",
        "**Tactical context** - five coverages, screen location, shot zones, contest level.",
        "**Peer benchmarking** - judged against the 26 busiest handlers, not in a vacuum.",
        "**Scouting report, game impact, counter-strategy and recruitment notes**, plus honest limits.",
    ])
    r.page_break()

    # --- 6. Scouting ------------------------------------------------------
    r.heading("6. Player scouting (analysis/scouting.py)", 1)
    r.para("project.py studies one player in depth. scouting.py applies the same method to **every player the "
           "season tables can judge** and writes the result in scouting language: what a player is good at, how "
           "he is usually defended, which defence slows him down and which one helps him. It was built in two "
           "steps, as requested: (B) a card for each of the %d busiest handlers, then (C) league-wide role "
           "boards." % len(sheet))
    r.code("""
python analysis\\scouting.py                     cards, sheet and boards (about 1,330 lines)
python analysis\\scouting.py --section cards     the 26 handler cards and the one-page sheet
python analysis\\scouting.py --section boards    the four role boards only
python analysis\\scouting.py --player "Perry"    one player: his rank in every role (+ card)
""")
    r.heading("6.1 Method and honesty rules", 2)
    r.bullets([
        "**Same metrics as the report** - points per pick and per drive; 'total' rows of traded players dropped.",
        "**Every number has an error bar** - project.py's formula for points per pick, an exact one for "
        "field-goal points per attempt.",
        "**Noise-adjusted rankings (empirical-Bayes shrinkage).** The spread of raw values is split into "
        "sampling noise and real differences; each value is pulled toward the group average by the amount its "
        "sample size deserves. A hot streak on 150 picks cannot outrank a steady 600-pick season.",
        "**Coverage effects are shrunk the same way**, toward the league-wide effect of that coverage.",
        "**Two ids, one person** - the people of player_id_aliases.csv are merged; counts are summed and rates "
        "recomputed (each formula checked against the vendor column: 0 mismatches).",
        "**The vendor's points_per_shot includes free throws** (points / (FGA + 0.44 x FTA)), so shooters are "
        "ranked by field-goal points per attempt instead.",
    ], numbered=True)
    r.heading("6.2 Reading a handler card", 2)
    r.code("""
HOW OPPONENTS DEFEND HIM, AND WHAT EACH COVERAGE DOES (points per pick)
  coverage  picks  share    PPP  vs own  shrunk  rough 95% range   reading
  over        431  64.9%  0.907  -0.007  -0.007  -0.018 to +0.004  neutral *
  under       119  17.9%  1.160  +0.246  +0.135  +0.027 to +0.244  helps him (clear)
  switch      111  16.7%  0.676  -0.238  -0.070  -0.156 to +0.016  slows him (lean)
""")
    r.para("'vs own' is the raw effect (as in project.py); 'shrunk' is the same effect after noise adjustment - "
           "the number to trust. 'clear' means the range excludes zero, 'lean' that it points one way but "
           "includes zero.")
    r.heading("6.3 The scouting sheet", 2)
    r.image(charts["sheet"], "Raw versus noise-adjusted coverage spread for the %d handlers (from a fresh run "
                             "of scouting.py)." % len(sheet), 16.5)
    r.bullets([
        "**Huertas** stays the clearest case but smaller than the raw numbers say: spread %.3f raw, %.3f "
        "adjusted, still the largest. Switching slows him only as a lean (%+.3f), worth about 1.7 points per "
        "game at most instead of the report's raw 5.8." % (huertas["raw"], huertas["adj"], huertas["effect"]),
        "**%d of %d handlers have a clear best coverage**; %d have a lean, %d none. Switch is the recommended "
        "coverage for %d of them; going under is the coverage to avoid for %d."
        % (clear, len(sheet), lean, len(sheet) - clear - lean, switch, avoid_under),
        "Some raw spreads look big but collapse after adjustment (Perry 0.430 -> 0.033, Montero 0.488 -> "
        "0.033): small splits, mostly noise.",
    ])
    r.heading("6.4 The role boards", 2)
    r.image(charts["boards"], "Top 10 of each role board. The noise-adjusted value sets the order.")
    top_rows = []
    for name in BOARD_COLUMNS:
        board = boards[name]
        top = ", ".join("%s %.3f" % (row["name"], row["adj"]) for row in board["rows"][:3])
        top_rows.append([name.title(), board["minimum"], str(board["n"]), "%d%%" % board["noise"], top])
    r.table(["Board", "Minimum volume", "Players", "Noise share", "Top 3 (noise-adjusted)"], top_rows)
    r.para("'Noise share' is how much of the spread between players sampling luck alone would produce. On the "
           "drivers board it is about half, so ranks a few places apart are not meaningfully different.")
    r.heading("6.5 Limits of the scouting cards", 2)
    r.bullets(["Offence only - nothing here rates a defender.",
               "Coverage labels come from the vendor's model, not from a coach watching video.",
               "Leans are hypotheses to check on video, not instructions.",
               "Points-per-game values are upper bounds; context (teammates, opponents) is not adjusted for."])
    r.page_break()

    # --- 7. ML ------------------------------------------------------------
    r.heading("7. Machine-learning models", 1)
    r.heading("7.1 How well did the first models fit?", 2)
    r.para("AUC 0.5 = coin flip, 1.0 = perfect. With 823 picks, a model that learned nothing still lands "
           "between about 0.46 and 0.54 by luck (the 'no-skill band'). All scores are on data the model did not "
           "train on.")
    r.table(["Model", "Data", "Score on unseen data", "Verdict"], [
        ["Logistic regression, shot made", "1,433 shots (430 held out)", "AUC 0.641, Brier 0.225",
         "**Moderate fit**"],
        ["Gradient boosting, shot made", "same", "AUC 0.582, Brier 0.243", "Weak"],
        ["Vendor shotQuality (benchmark)", "same", "AUC 0.696, Brier 0.213", "Best of the three"],
        ["Random forest / logistic / boosting / neural nets, pick outcome", "823 picks, 5-fold",
         "AUC 0.463-0.490", "**No fit** - inside the no-skill band"],
    ])
    r.para("Why the pick models failed - and why that is not a bug: they only saw the coverage, the screen "
           "location and the quarter. Those do not decide whether a pick ends well; shooting skill, spacing and "
           "the players involved do. The same pipeline gives a real signal on shots.")
    r.heading("7.2 Making them better (ml_analysis/improved_models.py)", 2)
    r.bullets([
        "**Richer inputs that do not reveal the result.** Shots: contest level, region, dribbles, "
        "catch-and-shoot, shot clock, release time, and the shooter's season make rates. Picks: shot clock, "
        "game clock, hand-off, court position, and the handler's and screener's season scoring-chance rates.",
        "**No leakage.** Player rates come from the season tables minus his own events in the 10 tracked games; "
        "inputs known only after the shot (assisted, blocked, fouled ...) are never used.",
        "**Stricter test.** Leave-one-game-out: every play is predicted by a model that never saw that game.",
        "**Honest comparison.** 95% ranges on every score; models compared on the same shots with a paired "
        "bootstrap.",
    ])
    r.image(charts["shots"], "Shot model: old versus new inputs, with the vendor benchmark (fresh run of "
                             "improved_models.py).")
    r.image(charts["picks"], "Pick model against the no-skill band, and the shot-clock pattern.")
    base_rows = []
    for part, base in (("shots", ml["shot_base_brier"]), ("picks", ml["pick_base_brier"])):
        for label, s in ml[part].items():
            base_rows.append([part, label, "%.3f (%.3f-%.3f)" % (s["auc"], s["low"], s["high"]),
                              "%.4f (%+.4f)" % (s["brier"], s["brier"] - base)])
    r.table(["Model", "Variant", "AUC (95% range)", "Brier (vs always guessing the average)"], base_rows, 8.5)
    r.para("**Shots:** richer inputs help - AUC rises by %+.3f (range %+.3f to %+.3f), mostly thanks to the "
           "contest level, but the vendor's shotQuality is still better: it is built from far more data than "
           "ten games." % (shot_gain[1], shot_gain[2], shot_gain[3]))
    r.para("**Picks:** with inputs fixed in advance the model reaches %.3f, inside the no-skill band. The "
           "compact model (shot clock + handler quality) reaches %.3f, above the band, but its inputs were chosen "
           "after looking at these same picks, so it is a lead to confirm on new games. The one clear pattern is "
           "the shot clock: %.0f%% of picks with 18+ seconds left end well against %.0f%% with under 6."
           % (picks["v2 logistic (all new inputs)"]["auc"], picks["compact logistic (clock + handler)*"]["auc"],
              ml["clock"][-1][3], ml["clock"][0][3]))
    r.para("**What it means for the main finding:** nothing breaks. project.py does not use these models; its "
           "result comes from season totals. The one ML piece that matters, empirical-Bayes shrinkage, says the "
           "true size of Huertas's switch effect is probably about -0.07, not -0.238.")
    r.page_break()

    # --- 8. Code documentation --------------------------------------------
    r.heading("8. Code documentation and verification", 1)
    r.para("Every script written in this work has a module docstring that explains why it exists, what it "
           "reads and how to run it; every function has a docstring; the non-obvious logic (shrinkage, alias "
           "merge, leak-free priors, paired bootstrap, feature blocks) has comments. Comments are plain ASCII. "
           "The counts below are measured from the files when this document is built.")
    r.table(["File", "Lines", "Module docstring", "Functions / classes with docstring", "Comment lines",
             "Non-ASCII lines"],
            [[s["file"], str(s["lines"]), "yes" if s["module_doc"] else "NO",
              "%d of %d" % (s["documented"], s["definitions"]), str(s["comments"]), str(s["non_ascii"])]
             for s in stats])
    r.para("**Verification of the comment pass:** only docstrings and comments were added. Both scripts were "
           "re-run afterwards and compared line by line with their outputs from before the edit: scouting.py "
           "1,331 lines and improved_models.py 71 lines, 0 differing lines. The original reference outputs "
           "analysis/report.txt and analysis/project_report.txt still match fresh runs.")

    # --- 9. Files ---------------------------------------------------------
    r.heading("9. Files created or changed", 1)
    r.table(["File", "Status", "Content"], [
        ["analysis/ANALYSIS-SYSTEM.md", "new", "The system explained: data, stages, ML fit, sports perspective"],
        ["analysis/scouting.py", "new", "Handler cards, scouting sheet, role boards, player lookup"],
        ["analysis/SCOUTING.md", "new", "How to run and read scouting.py, method, findings, limits"],
        ["ml_analysis/improved_models.py", "new", "Improved shot and pick models with strict validation"],
        ["analysis/README.md, analysis/WHERE-THINGS-ARE.md", "updated", "Links to the new files"],
        ["ml_analysis/README.md", "updated", "Section on improved_models.py and its results"],
        ["docs/make_work_report.py", "new", "Builds this document and its charts"],
        ["docs/WORK-REPORT.docx, docs/images/work-report/", "new (generated)", "This document and 5 new charts"],
    ])
    r.para("Never modified: the data in opendata-basketball/, the original scripts analyze.py and project.py, "
           "the first-generation ML scripts, and the 7 charts in docs/images/.")

    # --- 10. Reproduce ----------------------------------------------------
    r.heading("10. How to reproduce", 1)
    r.code("""
cd c:\\Integration\\data_analyze_b
python analysis\\analyze.py > my_analyze_report.txt       (about 10 s, Python 3 only)
python analysis\\project.py > my_report.txt               (about 10 s, Python 3 only)
python analysis\\scouting.py > my_scouting.txt            (about 10 s, Python 3 only)
python ml_analysis\\improved_models.py > my_ml.txt        (about 50 s, numpy + scikit-learn)
python docs\\make_charts.py --out my_charts              (matplotlib)
python docs\\make_work_report.py --out my_report.docx    (matplotlib + python-docx)
""")
    r.para("Use new file names: '>' overwrites its target, and report.txt / project_report.txt are the reference "
           "copies.")

    # --- 11. Limits -------------------------------------------------------
    r.heading("11. Limits and next steps", 1)
    r.bullets([
        "**Ten tracked games** limit every single-play model; more tracked games would help most.",
        "**Offence-only data** - defenders are not rated.",
        "**Coverage labels come from a model**, not from video review.",
        "**The compact pick model was chosen after looking** - confirm it on new games before trusting it.",
        "**Next steps:** re-run when more tracked games are published; validate the scouting leans on video; "
        "extend the cards to screeners and drivers.",
    ])

    # --- Appendix ---------------------------------------------------------
    r.heading("Appendix - glossary", 1)
    r.table(["Term", "Meaning"], [
        ["Pick (pick-and-roll)", "A screen set for the ball handler; 'direct' = the handler uses it"],
        ["Coverage", "How the defence plays the screen: over, under, switch, ice, blitz"],
        ["PPP", "Points per pick: points the team scores per pick, counting shots, assists and turnovers"],
        ["Empirical-Bayes shrinkage", "Pulls each raw value toward the group average by the amount its sample "
                                      "size deserves, so small samples cannot top a ranking by luck"],
        ["AUC", "How well a model ranks made shots above missed ones: 0.5 = coin flip, 1.0 = perfect"],
        ["Brier score", "Average squared error of the predicted probabilities: lower is better"],
        ["No-skill band", "The AUC range a model that learned nothing reaches by luck on this many plays"],
        ["Leave-one-game-out", "Each game is predicted by a model trained only on the other nine games"],
        ["Leakage", "Using an input that is known only after the result, which inflates the score"],
    ])
    r.para("Data credit: SkillCorner Open Data (Basketball), Liga ACB 2025-2026.", italic=True, size=9)
    r.save(path)
    return r.figure


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------
def parse_args():
    """Command-line options: output path and optional saved script outputs."""
    parser = argparse.ArgumentParser(description="Build the Word work report with charts.")
    parser.add_argument("--out", default=DEFAULT_DOCX, help="output .docx (default docs/WORK-REPORT.docx)")
    parser.add_argument("--scouting-output", help="saved output of analysis/scouting.py (skips the run)")
    parser.add_argument("--ml-output", help="saved output of ml_analysis/improved_models.py (skips the run)")
    return parser.parse_args()


def main():
    """Get the numbers, check them, draw the charts and write the report.

    Returns 0 on success, 1 when the fresh numbers disagree with the text."""
    args = parse_args()
    read = lambda p: open(p, encoding="utf-8").read()
    scouting_text = read(args.scouting_output) if args.scouting_output else run_script(SCOUTING)
    ml_text = read(args.ml_output) if args.ml_output else run_script(IMPROVED)
    sheet, boards = parse_scouting(scouting_text)
    ml = parse_ml(ml_text)

    problems = check_expected(sheet, boards, ml)
    if problems:
        print("The report text no longer matches the scripts' output; update it first:")
        for problem in problems:
            print("  - " + problem)
        return 1

    os.makedirs(NEW_IMAGES, exist_ok=True)
    charts = {"pipeline": chart_pipeline(), "sheet": chart_scouting_sheet(sheet),
              "boards": chart_role_boards(boards), "shots": chart_shot_model(ml), "picks": chart_pick_model(ml)}
    stats = [code_stats(path) for path in DOCUMENTED_SCRIPTS]
    figures = write_report(args.out, sheet, boards, ml, charts, stats)
    print("wrote %s (%d figures); new charts in %s" % (args.out, figures, os.path.relpath(NEW_IMAGES, ROOT)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
