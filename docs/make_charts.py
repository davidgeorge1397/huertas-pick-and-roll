"""
Generate the report charts as PNG images (default folder: docs/images/).

WHAT THIS SCRIPT DOES
---------------------
It draws real graphs (matplotlib) from the same SkillCorner data as
analysis/project.py, instead of the ASCII versions, so the documentation can be
exported to PDF cleanly.

It IMPORTS the helpers and thresholds of analysis/project.py (peer-group size,
minimum picks per coverage, the subject, the file readers). That way the two
scripts can never disagree about who is in the peer group or which coverages
are reliable. Every number printed on a chart is computed from the data when
the script runs; nothing is typed in by hand.

HOW TO RUN IT
-------------
    python docs/make_charts.py                  # writes docs/images/*.png
    python docs/make_charts.py --out some/dir   # writes to another folder

Needs matplotlib (python -m pip install matplotlib). It takes a few seconds.
Existing files with the same names are overwritten, so use --out to preview a
change without touching the images that the documentation links to.

WHAT IT WRITES
--------------
  01-coverage-efficiency.png   points per pick against each coverage
  02-usage-vs-value.png        how often each coverage is used vs how well it works
  03-league-context.png        volume vs efficiency of the peer group
  04-peer-check.png            the same worst-coverage effect for every peer
  05-mechanism.png             what he does differently against each coverage
  06-shot-map.png              where his shots come from (tracked games only)
  07-league-shot-value.png     league-wide points per shot by court zone

ABOUT THE WORDING
-----------------
The titles and captions were written for the default subject (Marcelinho
Huertas: best coverage 'under', worst 'switch'). If SUBJECT is changed in
analysis/project.py the numbers update by themselves, but a notice is printed
because direction words such as 'shoots less' may no longer apply.
"""
import argparse
import importlib.util
import math
import os
import sys
import textwrap

try:
    import matplotlib
except ImportError:
    raise SystemExit("matplotlib is required: python -m pip install matplotlib")
matplotlib.use("Agg")          # no display needed - write straight to file
import matplotlib.pyplot as plt
from matplotlib.patches import Arc, Circle, Rectangle, Wedge

HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT_OUT = os.path.join(HERE, "images")


def load_project_module():
    """Import analysis/project.py by path and return it (as `P` below).

    Loading by file path avoids any clash with another module called "project"
    and avoids changing sys.path. Bytecode writing is switched off so that
    importing it does not create an analysis/__pycache__ folder. Importing is
    cheap: project.py only defines constants and functions until main() runs."""
    sys.dont_write_bytecode = True
    path = os.path.join(HERE, "..", "analysis", "project.py")
    if not os.path.exists(path):
        raise SystemExit("cannot find analysis/project.py next to docs/: %s" % os.path.abspath(path))
    spec = importlib.util.spec_from_file_location("acb_project", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


P = load_project_module()

# consistent colour language across every chart
C_GOOD = "#c0392b"     # red    - dangerous for the defence (his best coverage)
C_MID = "#7f8c8d"      # grey   - neutral
C_STOP = "#27ae60"     # green  - the defensive solution (his worst coverage)
C_REF = "#95a5a6"      # light grey reference lines
C_ACCENT = "#2c3e50"   # dark slate for text/bars
C_NOTE = "#7f8c8d"     # captions

# Wording for each coverage (x-axis labels and sentences).
COVERAGE_LABEL = {
    "over": "Defence goes\nOVER the screen",
    "under": "Defence goes\nUNDER the screen",
    "switch": "Defence\nSWITCHES",
    "ice": "Defence\nplays ICE",
    "blitz": "Defence\nBLITZES",
}
COVERAGE_VERB = {
    "over": "goes over the screen",
    "under": "goes under the screen",
    "switch": "switches",
    "ice": "plays ice",
    "blitz": "blitzes",
}
NUMBER_WORD = {1: "one", 2: "two", 3: "three", 4: "four", 5: "five"}

# Court geometry for the shot map (feet). The data frame has its origin at the
# centre of the court and the attacked hoop at negative x (see the dataset's
# data_dictionary/README.md). The chart redraws one half court with the
# baseline at y = 0, so a data point (x, y) is drawn at (y, x + 47).
HOOP_FROM_BASELINE_FT = P.HALF_COURT_FT + P.HOOP_X_FT      # 47 - 41.75 = 5.25
THREE_ARC_RADIUS_FT = 22.15       # 6.75 m, measured from the hoop centre
THREE_CORNER_FT = 21.65           # distance of the corner lines from the centre line
# Both numbers agree with the data: the nearest three-pointer in the ten games is
# 21.6 ft from the hoop, and the corner threes sit at |y| of about 21.6 to 21.8.
BAND_INNER_FT, BAND_OUTER_FT = 10, 22     # "mid-range" ring shaded on the shot map

# Shot-value chart (07): colour thresholds in points per shot.
GOOD_POINTS_PER_SHOT = 1.10
NEUTRAL_POINTS_PER_SHOT = 0.95


# ---------------------------------------------------------------------------
# small helpers
# ---------------------------------------------------------------------------

def save(fig, file_name, out_dir):
    """Write a matplotlib figure to <out_dir>/<file_name> as a 150 dpi PNG with
    a white background (so it embeds cleanly in exported PDF/HTML docs), close
    the figure to free memory, and log the file written."""
    os.makedirs(out_dir, exist_ok=True)
    out_path = os.path.join(out_dir, file_name)
    fig.savefig(out_path, dpi=150, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    print("wrote %s" % out_path)


def style(ax):
    """Clean, print-friendly axes: no top/right border, light horizontal grid."""
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    ax.spines["left"].set_color("#bdc3c7")
    ax.spines["bottom"].set_color("#bdc3c7")
    ax.tick_params(colors="#34495e", labelsize=9)
    # Light grid lines behind the bars/points so values can be read roughly
    # without the lines competing with the data.
    ax.grid(axis="y", color="#ecf0f1", linewidth=0.8)
    ax.set_axisbelow(True)


def caption(fig, text, x=0.02, y=-0.03, width=125):
    """Add a wrapped grey source/caption line under a figure."""
    fig.text(x, y, textwrap.fill(text, width), fontsize=7.5, color=C_NOTE, va="top")


def describe_correlation(r):
    """Word for the size of a correlation coefficient."""
    size = abs(r)
    return "weakly" if size < 0.3 else ("moderately" if size < 0.6 else "strongly")


def role_colour(cov, ctx):
    """Best coverage = red (dangerous for the defence), worst = green (the
    solution), everything else grey."""
    if cov == ctx["best"]:
        return C_GOOD
    if cov == ctx["worst"]:
        return C_STOP
    return C_MID


def worst_is_underused(ctx):
    """True when the coverage that hurts him most is also one of the least used.

    Same rule as step 4.2 of analysis/project.py: the worst coverage is used
    less often than the best one, and no more than 5 points above the least
    used coverage."""
    usage = ctx["usage"]
    others = [usage[c] for c in ctx["order"] if c != ctx["worst"]]
    return usage[ctx["worst"]] < usage[ctx["best"]] and usage[ctx["worst"]] <= min(others) + 5


def gather(subject, peer_group):
    """Compute every number the charts quote, once, in a single dict.

    Keys: subject, peer_group, picks{cov}, ppp{cov} (reliable coverages only),
    order (reliable coverages, best PPP first), best, worst, total_picks (all
    coded coverages), usage{cov} in percent, peer_avg, excluded (list of
    (coverage, picks) that were too small to chart)."""
    picks = {cov: P.num(subject, "handler_picks_vs_%s" % cov) for cov in P.COVERAGES}
    ppp_all = {cov: P.to_float(subject.get("handler_points_per_pick_vs_%s" % cov)) for cov in P.COVERAGES}
    reliable = [cov for cov in P.COVERAGES if ppp_all[cov] is not None and picks[cov] >= P.MIN_COVERAGE_PICKS]
    if len(reliable) < 2:
        raise SystemExit("%s needs at least two coverages with %d+ picks to be charted; found %d."
                         % (P.SUBJECT, P.MIN_COVERAGE_PICKS, len(reliable)))
    order = sorted(reliable, key=lambda c: -ppp_all[c])
    total_picks = sum(picks.values())
    return {
        "subject": subject,
        "peer_group": peer_group,
        "picks": picks,
        "ppp": {cov: ppp_all[cov] for cov in order},
        "order": order,
        "best": order[0],
        "worst": order[-1],
        "total_picks": total_picks,
        "usage": {cov: 100 * picks[cov] / total_picks for cov in order},
        "peer_avg": P.mean([P.num(row, "handler_ppp") for row in peer_group]),
        "excluded": [(cov, picks[cov]) for cov in P.COVERAGES if cov not in reliable],
    }


# ---------------------------------------------------------------------------
# CHART 1 - the headline: efficiency by defensive coverage
# ---------------------------------------------------------------------------

def chart_coverage(ctx):
    """Headline bar chart: the subject's points per pick (PPP) against each
    reliable coverage (20+ picks), best first, each bar labelled with its
    sample size (n). A dashed line marks the peer-group average PPP, and an
    arrow shows the gap between his best and worst coverage - the same
    "spread" used as the hypothesis-test statistic in project.py step 3B.
    The caption quotes the approximate standard error of that gap.

    Returns (figure, file name)."""
    order, ppp, picks = ctx["order"], ctx["ppp"], ctx["picks"]
    n_bars = len(order)
    values = [ppp[cov] for cov in order]

    fig, ax = plt.subplots(figsize=(8, 4.8))
    bars = ax.bar(range(n_bars), values, color=[role_colour(c, ctx) for c in order], width=0.6, zorder=3)
    for bar, cov in zip(bars, order):
        ax.text(bar.get_x() + bar.get_width() / 2, ppp[cov] + 0.03, "%.3f" % ppp[cov],
                ha="center", fontsize=13, fontweight="bold", color=C_ACCENT)
        ax.text(bar.get_x() + bar.get_width() / 2, 0.04, "n = %.0f" % picks[cov],
                ha="center", fontsize=9, color="white", fontweight="bold")

    # Peer-average reference line: shows at a glance which coverages leave him
    # above or below a typical high-volume handler. Its label sits in a margin
    # to the right of the last bar so it can never collide with a bar label.
    ax.axhline(ctx["peer_avg"], color=C_ACCENT, linestyle="--", linewidth=1.4, zorder=4)
    ax.set_xlim(-0.5, n_bars - 0.5 + 0.95)
    ax.text(n_bars - 0.5 + 0.05, ctx["peer_avg"] + 0.01,
            "peer average\nfor handlers with\n%d+ picks: %.3f" % (P.PEER_MIN_PICKS, ctx["peer_avg"]),
            fontsize=8.5, color=C_ACCENT, ha="left", va="bottom")

    ax.set_xticks(range(n_bars))
    ax.set_xticklabels([COVERAGE_LABEL[c] for c in order], fontsize=10.5)
    ax.set_ylabel("Points scored per screen", fontsize=10.5)
    ax.set_ylim(0, 1.14 * max(values))
    ax.set_title("Same player, %s different outcomes\n"
                 "%s - pick-and-roll efficiency by how the defence guards the screen"
                 % (NUMBER_WORD.get(n_bars, str(n_bars)), P.SUBJECT),
                 fontsize=12.5, fontweight="bold", color=C_ACCENT, loc="left", pad=14)
    style(ax)

    # Double-headed arrow from the best to the worst coverage, with the gap.
    gap = values[0] - values[-1]
    ax.annotate("", xy=(n_bars - 1, values[-1] + 0.10), xytext=(0, values[0] + 0.10),
                arrowprops=dict(arrowstyle="<->", color=C_ACCENT, linewidth=1.2))
    ax.text((n_bars - 1) / 2.0, values[0] + 0.13, "a gap of %.3f points per screen" % gap,
            ha="center", fontsize=9.5, style="italic", color=C_ACCENT)

    gap_se = math.sqrt(P.points_per_pick_se(ppp[ctx["best"]], picks[ctx["best"]]) ** 2
                       + P.points_per_pick_se(ppp[ctx["worst"]], picks[ctx["worst"]]) ** 2)
    note = ("Source: SkillCorner Open Data, Liga ACB 2025-2026 (%d games). Only coverages with %d+ screens shown"
            % (P.SEASON_GAMES_INCLUDED, P.MIN_COVERAGE_PICKS))
    if ctx["excluded"]:
        note += " (left out: %s)" % ", ".join("%s %.0f" % item for item in ctx["excluded"])
    note += ". The approximate standard error of the gap is %.2f points per screen." % gap_se
    caption(fig, note, y=-0.04)
    return fig, "01-coverage-efficiency.png"


# ---------------------------------------------------------------------------
# CHART 2 - usage vs vulnerability scatter
# ---------------------------------------------------------------------------

def chart_usage_vs_value(ctx):
    """Scatter chart: for each reliable coverage, how OFTEN opponents use it
    (x = picks against it / all picks against the five coded coverages, so
    the tiny ice/blitz samples are in the denominator) against how WELL it
    works against him (y = PPP). When the coverage that suppresses him most is
    also one of the least used, the exploitable gap sits in the bottom left;
    the title and a note then give its share of his screens, otherwise the
    title stays neutral.

    Returns (figure, file name)."""
    order, ppp, usage = ctx["order"], ctx["ppp"], ctx["usage"]
    most_used = max(order, key=lambda c: ctx["picks"][c])
    underused = worst_is_underused(ctx)

    def role_text(cov):
        """Short label for the table: gift / solution / default / neutral."""
        if cov == ctx["best"]:
            return "a gift to him"
        if cov == ctx["worst"]:
            return "the solution"
        return "the default" if cov == most_used else "neutral"

    x_low, x_high = max(0.0, min(usage.values()) - 12), min(100.0, max(usage.values()) + 10)
    y_low, y_high = min(ppp.values()) - 0.15, max(ppp.values()) + 0.14

    fig, ax = plt.subplots(figsize=(8, 5.2))
    ax.axhline(ctx["peer_avg"], color=C_REF, linestyle="--", linewidth=1.2, zorder=1)
    ax.text(x_high - 7, ctx["peer_avg"] + 0.008, "peer average %.3f" % ctx["peer_avg"],
            fontsize=8, color=C_NOTE, ha="right")

    for cov in order:
        colour = role_colour(cov, ctx)
        ax.scatter(usage[cov], ppp[cov], s=520, color=colour, alpha=0.9, zorder=3,
                   edgecolor="white", linewidth=2)
        ax.text(usage[cov], ppp[cov], cov[0].upper(), ha="center", va="center",
                color="white", fontweight="bold", fontsize=12, zorder=4)
        above = ppp[cov] > ctx["peer_avg"] + 0.085       # label above high points, below low ones
        ax.text(usage[cov], ppp[cov] + (0.055 if above else -0.055),
                "%s\n(%s)" % (cov.upper(), role_text(cov)),
                ha="center", va="bottom" if above else "top", fontsize=9.5, color=C_ACCENT)

    ax.set_xlabel("How often opponents used this coverage against him (%)", fontsize=10.5)
    ax.set_ylabel("Points he scores per screen", fontsize=10.5)
    ax.set_xlim(x_low, x_high)
    ax.set_ylim(y_low, y_high)
    headline = ("The coverage that stops him is used on only %.0f%% of his screens" % usage[ctx["worst"]]
                if underused else "How often each coverage is used, and how well it works")
    ax.set_title(headline + "\nCoverage usage against %s, versus how well it actually works" % P.SUBJECT,
                 fontsize=12.5, fontweight="bold", color=C_ACCENT, loc="left", pad=14)
    style(ax)
    ax.grid(axis="x", color="#ecf0f1", linewidth=0.8)

    if underused:
        # The note goes above and to the right of the point; the point's own
        # label sits below it, so the two cannot overlap.
        worst = ctx["worst"]
        ax.annotate("it works, yet is used on only %.0f%%" % usage[worst],
                    xy=(usage[worst] + 1.5, ppp[worst] + 0.065),
                    xytext=(usage[worst] + 14, ppp[worst] + 0.09),
                    arrowprops=dict(arrowstyle="->", color=C_STOP, linewidth=1.5),
                    fontsize=10, color=C_STOP, fontweight="bold")

    note = "Source: SkillCorner Open Data, Liga ACB 2025-2026. %.0f direct picks." % ctx["total_picks"]
    if ctx["excluded"]:
        note += " Excluded as too small (under %d picks): %s." % (
            P.MIN_COVERAGE_PICKS, ", ".join("%s (%.0f)" % item for item in ctx["excluded"]))
    caption(fig, note)
    return fig, "02-usage-vs-value.png"


# ---------------------------------------------------------------------------
# CHART 3 - league context: volume vs efficiency, subject highlighted
# ---------------------------------------------------------------------------

def chart_league_context(ctx):
    """Scatter chart: every peer-group handler's season volume (x = total direct
    picks) against efficiency (y = PPP), the subject highlighted in red and a
    dashed line at the peer average PPP. It justifies why this player was
    chosen: when he leads both axes at once that is unusual, because volume and
    efficiency are only moderately correlated league-wide (r is computed and
    quoted in the caption).

    Returns (figure, file name)."""
    peer_group, subject = ctx["peer_group"], ctx["subject"]
    volumes = [P.num(row, "handler_total_picks") for row in peer_group]
    efficiencies = [P.num(row, "handler_ppp") for row in peer_group]
    correlation = P.pearson_correlation(volumes, efficiencies)

    fig, ax = plt.subplots(figsize=(8, 5.4))
    ax.axhline(ctx["peer_avg"], color=C_REF, linestyle="--", linewidth=1.2, zorder=1)
    # Label the average line in the widest stretch of it that has no handler
    # close to the line, so the label never sits on a dot.
    near_line = sorted(v for v, e in zip(volumes, efficiencies) if abs(e - ctx["peer_avg"]) <= 0.04)
    edges = [min(volumes)] + near_line + [max(volumes)]
    gap_start, gap_end = max(zip(edges, edges[1:]), key=lambda pair: pair[1] - pair[0])
    ax.text((gap_start + gap_end) / 2.0, ctx["peer_avg"] + 0.008,
            "average efficiency (%.3f)" % ctx["peer_avg"], fontsize=8, color=C_NOTE, ha="center")
    for row, volume, efficiency in zip(peer_group, volumes, efficiencies):
        is_subject = row is subject
        ax.scatter(volume, efficiency, s=170 if is_subject else 60,
                   color=C_GOOD if is_subject else "#bdc3c7",
                   edgecolor="white" if is_subject else "none",
                   linewidth=1.8, zorder=4 if is_subject else 2)

    leads_both = False
    if subject in peer_group:
        volume_rank = 1 + sum(1 for v in volumes if v > P.num(subject, "handler_total_picks"))
        efficiency_rank = 1 + sum(1 for e in efficiencies if e > P.num(subject, "handler_ppp"))
        leads_both = volume_rank == 1 and efficiency_rank == 1
        verdict = ("no. 1 in BOTH volume and efficiency" if leads_both else
                   "volume rank %d, efficiency rank %d of %d" % (volume_rank, efficiency_rank, len(peer_group)))
        # The text hangs down-left of his point (va="top"), clear of the title;
        # it is right-aligned, so its right edge always stops short of his dot.
        ax.annotate("%s\n%.0f screens at %.3f\n%s" % (
                        P.SUBJECT, P.num(subject, "handler_total_picks"), P.num(subject, "handler_ppp"), verdict),
                    xy=(P.num(subject, "handler_total_picks"), P.num(subject, "handler_ppp")),
                    xytext=(-14, -14), textcoords="offset points", ha="right", va="top",
                    arrowprops=dict(arrowstyle="->", color=C_GOOD, linewidth=1.5),
                    fontsize=9.5, color=C_GOOD, fontweight="bold")

    ax.set_xlabel("Screens handled over the season (volume)", fontsize=10.5)
    ax.set_ylabel("Points scored per screen (efficiency)", fontsize=10.5)
    ax.set_title("Why this player was chosen\n"
                 "The %d busiest ball handlers in Liga ACB - volume against efficiency" % len(peer_group),
                 fontsize=12.5, fontweight="bold", color=C_ACCENT, loc="left", pad=14)
    style(ax)
    ax.grid(axis="x", color="#ecf0f1", linewidth=0.8)
    ax.margins(y=0.08)            # head room so his point does not touch the title

    note = "Source: SkillCorner Open Data, Liga ACB 2025-2026. Handlers with %d+ direct picks." % P.PEER_MIN_PICKS
    if correlation is not None:
        note += " Volume and efficiency are only %s related (r = %.2f)" % (
            describe_correlation(correlation), correlation)
        note += ", so leading both is unusual." if leads_both else "."
    caption(fig, note)
    return fig, "03-league-context.png"


# ---------------------------------------------------------------------------
# CHART 4 - the honesty check: does the worst coverage hurt everyone?
# ---------------------------------------------------------------------------

def peer_deltas(peer_group, coverage):
    """Return [(row, delta)] for every peer with enough picks against `coverage`,
    where delta = (PPP against the coverage) - (overall season PPP). Same rule
    as step 3B.4 of analysis/project.py."""
    pairs = []
    for row in peer_group:
        picks = P.num(row, "handler_picks_vs_%s" % coverage)
        ppp_vs = P.to_float(row.get("handler_points_per_pick_vs_%s" % coverage))
        ppp_overall = P.to_float(row.get("handler_ppp"))
        if picks >= P.PEER_COVERAGE_MIN_PICKS and ppp_vs is not None and ppp_overall:
            pairs.append((row, ppp_vs - ppp_overall))
    return pairs


def chart_peer_check(ctx):
    """Horizontal bar chart: for every peer (250+ total picks, 30+ against the
    subject's worst coverage) the change in PPP against that coverage versus
    their own season PPP. Sorted so the most-hurt player is at the bottom. A
    solid line at x = 0 separates "hurt" from "helped"; a dashed line marks the
    group mean.

    It shows the effect is NOT league-wide (some players do better against the
    coverage) but that the subject sits near the extreme. The caption also
    quotes the typical sampling noise of one bar, because part of the spread
    between bars is noise.

    Returns (figure, file name)."""
    worst, subject = ctx["worst"], ctx["subject"]
    pairs = sorted(peer_deltas(ctx["peer_group"], worst), key=lambda pair: pair[1])
    if len(pairs) < 3:
        print("skipped chart 04: fewer than 3 peers have %d+ picks against '%s'" % (P.PEER_COVERAGE_MIN_PICKS, worst))
        return None
    deltas = [delta for _, delta in pairs]
    mean_delta = sum(deltas) / len(deltas)
    n_hurt = sum(1 for delta in deltas if delta < 0)
    typical_se = P.mean([P.points_per_pick_se(P.num(row, "handler_ppp"),
                                               P.num(row, "handler_picks_vs_%s" % worst),
                                               P.num(row, "handler_total_picks")) for row, _ in pairs])
    # Rank of the subject among the qualifying peers (1 = most hurt), or None
    # when he does not qualify (for example fewer than 30 picks against it).
    subject_delta = next((delta for row, delta in pairs if row is subject), None)
    subject_rank = (None if subject_delta is None else
                    1 + sum(1 for row, delta in pairs if row is not subject and delta < subject_delta))

    fig, ax = plt.subplots(figsize=(8.5, 7))
    colours = []
    for row, delta in pairs:
        colours.append(C_GOOD if row is subject else ("#bdc3c7" if delta < 0 else "#d5dbdb"))
    ax.barh(range(len(pairs)), deltas, color=colours, zorder=3, height=0.72)

    ax.axvline(0, color=C_NOTE, linewidth=1.1, zorder=4)
    ax.axvline(mean_delta, color=C_ACCENT, linestyle="--", linewidth=1.3, zorder=4)
    ax.text(mean_delta - 0.012, len(pairs) - 0.4, "group average\n%+.3f" % mean_delta,
            fontsize=8.5, color=C_ACCENT, ha="right", va="top")

    ax.set_yticks(range(len(pairs)))
    labels = []
    for row, _ in pairs:
        name = row["player_name"]
        labels.append(name if len(name) <= 22 else name[:21] + ".")
    ax.set_yticklabels(labels, fontsize=8.5)
    for tick_label, (row, _) in zip(ax.get_yticklabels(), pairs):
        if row is subject:
            tick_label.set_color(C_GOOD)
            tick_label.set_fontweight("bold")

    verb = COVERAGE_VERB.get(worst, "plays " + worst)
    ax.set_xlabel("Change in points per screen when the defence %s\n(negative = it hurt them)" % verb, fontsize=10)
    ax.set_title("The check that keeps this honest\n"
                 "'%s' does not hurt everyone - but it hurts %s more than most"
                 % (worst.capitalize(), P.SUBJECT_SHORT),
                 fontsize=12.5, fontweight="bold", color=C_ACCENT, loc="left", pad=14)
    for side in ("top", "right", "left"):
        ax.spines[side].set_visible(False)
    ax.spines["bottom"].set_color("#bdc3c7")
    ax.tick_params(colors="#34495e", length=0)
    ax.grid(axis="x", color="#ecf0f1", linewidth=0.8)
    ax.set_axisbelow(True)

    if max(deltas) > 0:
        # Bars are sorted from most hurt (row 0, bottom) to most helped (top),
        # so the note goes just above the last negative row, beside the
        # positive bars, and to the right of every bar near it.
        n_not_helped = sum(1 for delta in deltas if delta <= 0)
        note_y = min(len(pairs) - 1.5, n_not_helped + 1.5)
        nearby = [delta for row, delta in enumerate(deltas) if abs(row - note_y) <= 1.5]
        note_x = max(0.4 * max(deltas), max(nearby) + 0.02)
        ax.text(note_x, note_y, "these players do\nBETTER against it",
                fontsize=8.5, color=C_NOTE, style="italic", va="center")

    note = ("Source: SkillCorner Open Data, Liga ACB 2025-2026. Handlers with %d+ total screens and %d+ against '%s'. "
            "%d of %d are hurt and the average effect is just %+.3f, so '%s everything' is not a general rule. "
            "Each bar carries sampling noise of about %.2f points per screen (one standard error), so the exact "
            "ranking is indicative only."
            % (P.PEER_MIN_PICKS, P.PEER_COVERAGE_MIN_PICKS, worst, n_hurt, len(pairs), mean_delta, worst,
               typical_se))
    if subject_rank is not None:
        note += " %s ranks %s most hurt of %d." % (P.SUBJECT_SHORT, P.ordinal(subject_rank), len(pairs))
    caption(fig, note, y=-0.02)
    return fig, "04-peer-check.png"


# ---------------------------------------------------------------------------
# CHART 5 - the mechanism: what changes against each coverage
# ---------------------------------------------------------------------------

def chart_mechanism(ctx):
    """Four-panel bar chart of WHAT the subject does against each reliable
    coverage: share of screens on which he shoots, passes, loses the ball, and
    his two-point shooting percentage. Each rate is
    (events against that coverage) / (picks against that coverage) * 100.

    The panel titles claim that against his worst coverage he shoots less,
    passes more, finishes worse and loses the ball more. The script CHECKS
    each of those four claims against the numbers and prints a warning for any
    that does not hold. The chart describes an association; it cannot prove the
    cause.

    Returns (figure, file name)."""
    order, subject, worst = ctx["order"], ctx["subject"], ctx["worst"]

    def rate(field, cov):
        """Percent of picks vs `cov` that carry `field`; 0.0 when there are none."""
        return P.coverage_rate(subject, field, cov) or 0.0

    def fg2(cov):
        """Two-point field-goal percent vs `cov`; 0.0 when the column is blank."""
        return 100 * (P.to_float(subject.get("handler_fg2_pct_vs_%s" % cov)) or 0.0)

    # (title, values by coverage, y label, claim about the worst coverage, extreme that makes it true)
    panels = [
        ("He shoots less", [rate("shot_taken", c) for c in order], "share of screens he shoots on (%)", "lowest", min),
        ("He passes more", [rate("pass", c) for c in order], "share of screens he passes on (%)", "highest", max),
        ("He finishes worse", [fg2(c) for c in order], "two-point shooting (%)", "lowest", min),
        ("He loses the ball more", [rate("turnover", c) for c in order], "turnover rate (%)", "highest", max),
    ]
    for title, values, _, claim, extreme in panels:
        if values[order.index(worst)] != extreme(values):
            print("WARNING: chart 05 panel '%s' - the %s value is not the %s of the coverages; "
                  "re-read the wording." % (title, worst, claim))

    fig, axes = plt.subplots(1, 4, figsize=(12.5, 4.2))
    colours = [role_colour(c, ctx) for c in order]
    for ax, (title, values, y_label, _, _) in zip(axes, panels):
        bars = ax.bar(range(len(order)), values, color=colours, width=0.62, zorder=3)
        for bar, value in zip(bars, values):
            ax.text(bar.get_x() + bar.get_width() / 2, value + max(values) * 0.03, "%.0f%%" % value,
                    ha="center", fontsize=10.5, fontweight="bold", color=C_ACCENT)
        ax.set_xticks(range(len(order)))
        ax.set_xticklabels(order, fontsize=9.5)
        ax.set_title(title, fontsize=11, fontweight="bold", color=C_ACCENT, pad=8)
        ax.set_ylabel(y_label, fontsize=8.5)
        ax.set_ylim(0, max(values) * 1.28)
        style(ax)

    fig.suptitle("What changes against '%s' - four signs pointing the same way" % worst,
                 fontsize=13, fontweight="bold", color=C_ACCENT, x=0.02, ha="left", y=1.04)
    caption(fig,
            "Source: SkillCorner Open Data, Liga ACB 2025-2026. Rates are shares of the screens he handled "
            "against each coverage (n = %s); two-point shooting is his field-goal rate on two-pointers. "
            "The samples are modest, so "
            "read the pattern as consistent with the explanation, not as proof of it."
            % ", ".join("%s %.0f" % (c, ctx["picks"][c]) for c in order),
            y=-0.04)
    return fig, "05-mechanism.png"


# ---------------------------------------------------------------------------
# CHART 6 - shot chart on a drawn half court
# ---------------------------------------------------------------------------

def draw_court(ax):
    """Draw one half court in feet. The baseline is at y = 0, the centre line at
    y = 47 (only part of it is shown), and the hoop at (0, 5.25).

    The three-point line is one continuous line: two straight corner segments
    at x = +-21.65 ft that run up to where they meet the arc, and an arc of
    radius 22.15 ft around the hoop between those two points."""
    half_width, length = P.HALF_WIDTH_FT, P.HALF_COURT_FT
    hoop_y = HOOP_FROM_BASELINE_FT
    ax.add_patch(Rectangle((-half_width, 0), 2 * half_width, length, fill=False, color="#95a5a6", linewidth=1.4))
    # The paint (restricted rectangle in front of the hoop).
    ax.add_patch(Rectangle((-8, 0), 16, 19, fill=False, color="#bdc3c7", linewidth=1.2))
    # The hoop (circle) and the backboard (short straight line behind it).
    ax.add_patch(Circle((0, hoop_y), 0.75, fill=False, color=C_NOTE, linewidth=1.6))
    ax.plot([-3, 3], [hoop_y - 1.25, hoop_y - 1.25], color=C_NOTE, linewidth=1.8)
    # Free-throw circle, drawn as a half circle (the near half is inside the paint).
    ax.add_patch(Arc((0, 19), 12, 12, theta1=0, theta2=180, color="#bdc3c7", linewidth=1.2))
    # Three-point line: the corner segments end exactly where the arc starts.
    corner_end = hoop_y + math.sqrt(THREE_ARC_RADIUS_FT ** 2 - THREE_CORNER_FT ** 2)
    join_angle = math.degrees(math.acos(THREE_CORNER_FT / THREE_ARC_RADIUS_FT))
    for side in (-1, 1):
        ax.plot([side * THREE_CORNER_FT] * 2, [0, corner_end], color="#95a5a6", linewidth=1.4)
    ax.add_patch(Arc((0, hoop_y), 2 * THREE_ARC_RADIUS_FT, 2 * THREE_ARC_RADIUS_FT,
                     theta1=join_angle, theta2=180 - join_angle, color="#95a5a6", linewidth=1.4))
    ax.set_aspect("equal")
    ax.axis("off")


def collect_shots(ids_by_game):
    """Return the subject's shots as dicts {x, y, made, kind}, already converted
    to the half-court frame of draw_court().

    ids_by_game is {gameId: playerId} from project.subject_ids_by_game() - the
    id is looked up game by game because a player's id can differ between
    games. Data (x, y) becomes chart (y, x + 47): across the court first, then
    the distance from the baseline."""
    shots = []
    for game_id, player_id in sorted(ids_by_game.items()):
        for shot in P.load_events(game_id)["shots"]:
            if shot.get("shooterId") != player_id or not shot.get("location"):
                continue
            raw_x, raw_y = shot["location"][0], shot["location"][1]
            shots.append({"x": raw_y, "y": raw_x + P.HALF_COURT_FT,
                          "made": bool(shot.get("outcome")), "kind": shot.get("complexShotType")})
    return shots


def chart_shot_map(ids_by_game):
    """Draw every shot the subject took in the tracked games on a half court
    (X = miss, filled circle = make). A pale ring marks the distance band of
    10 to 22 ft from the hoop, and a note on the court counts how many shots
    fell in it and how many of those were dribble pull-ups. Shots outside the drawn area are
    counted in the caption instead of being dropped silently.

    Returns (figure, file name), or None when there are no shots to draw."""
    shots = collect_shots(ids_by_game)
    if not shots:
        print("skipped chart 06: no shots found for %s in the tracked games" % P.SUBJECT)
        return None
    # n_games counts only the tracked games in which the subject has a player
    # id; he may be absent from most of them (n_tracked).
    n_games = len(ids_by_game)
    n_tracked = len(P.game_ids())
    games_text = "%d tracked game%s he appears in" % (n_games, "" if n_games == 1 else "s")
    hoop_y = HOOP_FROM_BASELINE_FT
    made = [s for s in shots if s["made"]]
    missed = [s for s in shots if not s["made"]]
    in_band = [s for s in shots
               if BAND_INNER_FT <= math.hypot(s["x"], s["y"] - hoop_y) <= BAND_OUTER_FT]
    pull_ups = [s for s in in_band if s["kind"] == "dribblePullUp"]     # inside the band only
    y_top = max(40.0, max(s["y"] for s in shots) + 3)
    hidden = [s for s in shots if abs(s["x"]) > 26 or s["y"] > y_top]

    fig, ax = plt.subplots(figsize=(7, 6.4))
    draw_court(ax)
    ax.set_xlim(-26, 26)
    ax.set_ylim(-1.5, y_top)

    # Pale ring around the hoop for the 10-22 ft band, clipped to the court.
    band = Wedge((0, hoop_y), BAND_OUTER_FT, 0, 360, width=BAND_OUTER_FT - BAND_INNER_FT,
                 color="#f39c12", alpha=0.10, zorder=1)
    ax.add_patch(band)
    band.set_clip_path(Rectangle((-P.HALF_WIDTH_FT, 0), 2 * P.HALF_WIDTH_FT, P.HALF_COURT_FT,
                                 transform=ax.transData))
    ax.text(-24, 29, "%d of %d shots came from %d-%d ft from the hoop;\n%d of them were dribble pull-ups"
            % (len(in_band), len(shots), BAND_INNER_FT, BAND_OUTER_FT, len(pull_ups)),
            fontsize=9, color="#b9770e", style="italic")

    if missed:
        ax.scatter([s["x"] for s in missed], [s["y"] for s in missed], marker="x", s=95, color="#c0392b",
                   linewidth=2.2, label="missed (%d)" % len(missed), zorder=5)
    if made:
        ax.scatter([s["x"] for s in made], [s["y"] for s in made], marker="o", s=110, facecolor="#27ae60",
                   edgecolor="white", linewidth=1.6, label="scored (%d)" % len(made), zorder=6)
    ax.legend(loc="upper right", frameon=False, fontsize=9.5)
    ax.set_title("Where his shots come from\n%s - every shot in the %s (%d shots, %d scored)"
                 % (P.SUBJECT, games_text, len(shots), len(made)),
                 fontsize=12, fontweight="bold", color=C_ACCENT, loc="left", pad=12)

    note = ("Source: SkillCorner Open Data, Liga ACB 2025-2026. Positions are tracking-derived, in feet; the hoop is "
            "at the bottom and the shaded ring is %d-%d ft from it. He appears in %d of the %d tracked games, not "
            "the full season, so take the sample as illustrative."
            % (BAND_INNER_FT, BAND_OUTER_FT, n_games, n_tracked))
    if hidden:
        note += " %d shot(s) fall outside the drawn area." % len(hidden)
    caption(fig, note, x=0.04, y=0.02)
    return fig, "06-shot-map.png"


# ---------------------------------------------------------------------------
# CHART 7 - league-wide context: which shots are actually worth taking
# ---------------------------------------------------------------------------

# (x-axis label, column prefix in the shots aggregate, name used in the title)
SHOT_ZONES = [
    ("Restricted\narea", "zone_restricted_area", "restricted-area shot"),
    ("Corner 3", "zone_corner_3", "corner three"),
    ("Above-\nbreak 3", "zone_above_break_3", "above-the-break three"),
    ("Paint (not\nrestricted)", "zone_paint_non_ra", "non-restricted paint shot"),
    ("Mid-range\n2", "zone_mid_range", "mid-range two"),
]


def chart_shot_value():
    """Two-panel league-wide chart (not subject-specific). For each of five
    court zones: left, points per shot = total points / attempts summed over
    every player-team row of the season shots table; right, the zone's share of
    the shots taken in these five zones. Bars are green at or above 1.10 points
    per shot, grey from 0.95 and red below. The title names whichever zone is
    least efficient and states how many shots were taken there.

    The five zones cover most but not all shots (backcourt, far and other
    zones are left out); the caption gives both totals.

    Returns (figure, file name)."""
    shot_rows = P.real_rows(P.load_csv("acb_shotsaggregates_20252026.csv"))
    zone_data = []
    for axis_label, prefix, plain_name in SHOT_ZONES:
        attempts = sum(P.num(row, prefix + "_attempts") for row in shot_rows)
        points = sum(P.num(row, prefix + "_total_points") for row in shot_rows)
        if not attempts:
            raise SystemExit("no attempts found for zone %s - check the shots aggregate columns" % prefix)
        zone_data.append((axis_label, attempts, points / attempts, plain_name))
    attempts_in_zones = sum(zone[1] for zone in zone_data)
    attempts_all = sum(P.num(row, "attempts") for row in shot_rows)
    colours = [C_STOP if z[2] >= GOOD_POINTS_PER_SHOT else (C_MID if z[2] >= NEUTRAL_POINTS_PER_SHOT else C_GOOD)
               for z in zone_data]
    least_efficient = min(zone_data, key=lambda z: z[2])

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12, 4.6))
    x_positions = range(len(zone_data))

    bars = ax1.bar(x_positions, [z[2] for z in zone_data], color=colours, width=0.62, zorder=3)
    for bar, zone in zip(bars, zone_data):
        ax1.text(bar.get_x() + bar.get_width() / 2, zone[2] + 0.022, "%.3f" % zone[2],
                 ha="center", fontsize=10.5, fontweight="bold", color=C_ACCENT)
    ax1.set_xticks(x_positions)
    ax1.set_xticklabels([z[0] for z in zone_data], fontsize=9)
    ax1.set_ylabel("Points per shot", fontsize=10)
    ax1.set_ylim(0, 1.12 * max(z[2] for z in zone_data))
    ax1.set_title("Value of each shot", fontsize=11.5, fontweight="bold", color=C_ACCENT, pad=8)
    style(ax1)

    shares = [100 * z[1] / attempts_in_zones for z in zone_data]
    bars = ax2.bar(x_positions, shares, color=colours, width=0.62, zorder=3)
    for bar, share in zip(bars, shares):
        ax2.text(bar.get_x() + bar.get_width() / 2, share + 0.7, "%.1f%%" % share,
                 ha="center", fontsize=10.5, fontweight="bold", color=C_ACCENT)
    ax2.set_xticks(x_positions)
    ax2.set_xticklabels([z[0] for z in zone_data], fontsize=9)
    ax2.set_ylabel("Share of the shots in these five zones (%)", fontsize=10)
    ax2.set_ylim(0, 1.25 * max(shares))
    ax2.set_title("How often it is taken", fontsize=11.5, fontweight="bold", color=C_ACCENT, pad=8)
    style(ax2)

    fig.suptitle("League context: the %s is the least efficient of the five zones, "
                 "and teams still take %s of them" % (least_efficient[3], format(int(round(least_efficient[1])), ",")),
                 fontsize=12.5, fontweight="bold", color=C_ACCENT, x=0.02, ha="left", y=1.03)
    caption(fig,
            "Source: SkillCorner Open Data, Liga ACB 2025-2026. %s shots in the five zones shown (%s in all, including "
            "backcourt and other zones) across %d games. Green = %.2f+ points per shot, grey = %.2f+, red = below."
            % (format(int(attempts_in_zones), ","), format(int(attempts_all), ","), P.SEASON_GAMES_INCLUDED,
               GOOD_POINTS_PER_SHOT, NEUTRAL_POINTS_PER_SHOT),
            y=-0.06)
    return fig, "07-league-shot-value.png"


# ---------------------------------------------------------------------------
# main
# ---------------------------------------------------------------------------

def parse_args():
    """Command-line options: --out DIR (default docs/images)."""
    parser = argparse.ArgumentParser(description="Generate the report charts as PNG images.")
    parser.add_argument("--out", default=DEFAULT_OUT,
                        help="folder to write the PNG files into (default: %(default)s)")
    return parser.parse_args()


def main():
    """Load the subject's season row and the peer group once, then draw every
    chart into the output folder in a fixed order. Charts that cannot be drawn
    (no tracked shots, too few peers) are skipped with a message."""
    args = parse_args()
    out_dir = os.path.abspath(args.out)
    all_rows = P.real_rows(P.load_csv(P.PICKS_FILE))
    subject = P.subject_row(all_rows)
    peer_group = sorted((row for row in all_rows if P.num(row, "handler_total_picks") >= P.PEER_MIN_PICKS),
                        key=lambda row: -P.num(row, "handler_total_picks"))
    if not peer_group:
        raise SystemExit("no handler has %d+ direct picks - nothing to compare against" % P.PEER_MIN_PICKS)
    ctx = gather(subject, peer_group)
    if P.SUBJECT != P.DEFAULT_SUBJECT:
        print("NOTE: chart titles were written for %s; numbers are recomputed for %s, but re-read each "
              "title and caption before using the images." % (P.DEFAULT_SUBJECT, P.SUBJECT))

    print("Generating charts into %s ..." % out_dir)
    ids_by_game = P.subject_ids_by_game()
    builders = [
        lambda: chart_coverage(ctx),
        lambda: chart_usage_vs_value(ctx),
        lambda: chart_league_context(ctx),
        lambda: chart_peer_check(ctx),
        lambda: chart_mechanism(ctx),
        lambda: chart_shot_map(ids_by_game),
        chart_shot_value,
    ]
    written = 0
    for build in builders:
        result = build()
        if result is not None:
            save(result[0], result[1], out_dir)
            written += 1
    print("Done - %d of %d charts written." % (written, len(builders)))


if __name__ == "__main__":
    main()
