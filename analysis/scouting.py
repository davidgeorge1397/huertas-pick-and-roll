"""
PLAYER SCOUTING REPORTS FROM THE SKILLCORNER ACB 2025-2026 SEASON TABLES
(stdlib only)

WHAT THIS SCRIPT IS FOR
-----------------------
analysis/project.py studies ONE player (Marcelinho Huertas) in depth. This
script applies the same method to every player the data can judge, and turns
the numbers into scouting language: what a player is good at, how he is
usually defended, which defence slows him down and which one helps him.

It prints three parts:

  1. HANDLER CARDS   one card for each pick-and-roll handler with 250+ direct
                     picks (the 26-man peer group of project.py): volume,
                     points per pick, how his picks end, how opponents defend
                     him and what each coverage costs, screen location, his
                     shooting and his drives, and a scouting call
                     ("defend with ... / avoid ...").
  2. SCOUTING SHEET  those handlers on one page, ranked by how much the
                     defensive coverage matters for them (the "coverage
                     spread" index listed as a next step in REPORT.md 5.6).
  3. ROLE BOARDS     league-wide rankings for four offensive roles - shooters,
                     pick-and-roll handlers, screeners (roll and pop men) and
                     drivers - each with a minimum volume.

HONESTY RULES BUILT IN
----------------------
  - Every efficiency number is shown with a rough standard error (+/-).
  - Boards are ranked by a NOISE-ADJUSTED value (empirical-Bayes shrinkage,
    the method of ml_analysis/ml_project.py Model 2): each raw value is pulled
    toward the board average by the amount its sample size deserves, so a hot
    streak on a small sample cannot top a board.
  - Coverage advice uses the shrunk effect of each coverage, and says whether
    it is "clear" (its rough 95% range excludes zero) or only "a lean".
  - Minimum samples follow project.py: 250 picks for a card, 20 picks before a
    coverage or screen-location split is read, 30 picks for a coverage to be
    shrunk.

DATA
----
The three season aggregate CSVs (293 of 327 games, offence only), read only.
"total" rows of traded players are dropped, so a traded player is scouted
once per club. People listed under two ids (player_id_aliases.csv) are
merged into one row per club: counts are summed and every rate this script
prints is recomputed from the counts (each formula was checked to reproduce
the vendor's own column exactly on every unmerged row). Nothing is written
to disk; everything goes to the screen.

Note on shooting: the vendor column points_per_shot is total points divided
by (FGA + 0.44 x FTA), so it includes free throws. The shooter board ranks by
field-goal points per attempt instead, (2 x 2PM + 3 x 3PM) / FGA = 2 x eFG%,
whose standard error is exact; the vendor value is printed next to it.

RUN
---
  python analysis/scouting.py                     cards, sheet and boards
  python analysis/scouting.py --section cards     cards and sheet only
  python analysis/scouting.py --section boards    role boards only
  python analysis/scouting.py --player "Perry"    one player, every role
  python analysis/scouting.py --top 0             boards list every player
  python analysis/scouting.py > my_scouting.txt   save to a NEW file name

Needs Python 3 only. Loaders, thresholds and the points-per-pick standard
error are imported from analysis/project.py (by file path), so the two
scripts always agree on the same numbers.
"""

import argparse
import csv
import importlib.util
import math
import os
import sys
import unicodedata
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))


def load_project_module():
    """Import analysis/project.py by file path. Nothing in it runs on import.

    Bytecode writing is switched off so no __pycache__ folder is created."""
    path = os.path.join(HERE, "project.py")
    spec = importlib.util.spec_from_file_location("acb_project_for_scouting", path)
    module = importlib.util.module_from_spec(spec)
    previous = sys.dont_write_bytecode
    sys.dont_write_bytecode = True
    try:
        spec.loader.exec_module(module)
    finally:
        sys.dont_write_bytecode = previous
    return module


P = load_project_module()

# --- Files -------------------------------------------------------------------
SHOTS_FILE = "acb_shotsaggregates_20252026.csv"
DRIVES_FILE = "acb_drivesaggregates_20252026.csv"
ALIASES_PATH = os.path.join(P.ROOT, "player_id_aliases.csv")

# --- Thresholds (shared with project.py where one exists) --------------------
CARD_MIN_PICKS = P.PEER_MIN_PICKS             # 250 direct picks: project.py peer group
MIN_SPLIT_PICKS = P.MIN_COVERAGE_PICKS        # 20 picks before a split is read
SHRINK_MIN_PICKS = P.PEER_COVERAGE_MIN_PICKS  # 30 picks vs a coverage to be shrunk
SPREAD_RULE = P.SPREAD_THRESHOLD              # 0.15 PPP decision rule of project.py
NEUTRAL_BAND = 0.02        # shrunk effects smaller than this (in PPP) are called neutral
EB_MIN_PLAYERS = 3         # fewer players cannot estimate a between-player spread
TAG_TOP = 75.0             # percentile rank for a "top quarter" profile tag
TAG_BOTTOM = 25.0          # percentile rank for a "bottom quarter" profile tag

BOARD_MIN_SHOTS = 150            # same minimum as the scorer ranking in analyze.py
BOARD_MIN_HANDLER_PICKS = 100
BOARD_MIN_SCREENER_PICKS = 150
BOARD_MIN_DRIVES = 100
DEFAULT_TOP = 15                 # rows printed per board (0 = all)
LOOKUP_MAX_MATCHES = 8           # more matches than this: list names instead

LOCATIONS = ["middle", "wing", "stepUp"]

# --- Merging people listed under two ids --------------------------------------
# Identity columns are kept from the canonical row, never summed.
IDENTITY_COLUMNS = {"competition_id", "competition_name", "season_id", "season_name",
                    "player_id", "player_name", "team_id", "team_name"}
# A column whose name contains one of these is a rate: it cannot be summed.
RATE_MARKERS = ("_rate", "_pct", "percentage", "_ppp", "ppp_", "points_per", "avg_")


def _role_rates(role):
    """Count formulas (numerator terms, denominator terms) for one pick role."""
    total = [(role + "_total_picks", 1)]
    twos = [(role + "_score_2pt", 1), (role + "_miss_2pt", 1)]
    threes = [(role + "_score_3pt", 1), (role + "_miss_3pt", 1)]
    return {
        role + "_ppp": ([(role + "_points", 1)], total),
        role + "_score_rate": ([(role + "_score", 1)], total),
        role + "_assist_rate": ([(role + "_assist", 1)], total),
        role + "_turnover_rate": ([(role + "_turnover", 1)], total),
        role + "_assist_opportunity_rate": ([(role + "_assist_opportunity", 1)], total),
        role + "_shot_taken_pct": ([(role + "_shot_taken", 1)], total),
        role + "_fg2_pct": ([(role + "_score_2pt", 1)], twos),
        role + "_fg3_pct": ([(role + "_score_3pt", 1)], threes),
        role + "_shot_rate_2pt": (twos, twos + threes),
        role + "_shot_rate_3pt": (threes, twos + threes),
    }


# Every rate this script prints, as count formulas: {table: {column: (num, den)}},
# where num and den are lists of (count column, weight). Each formula was checked
# to reproduce the vendor's column exactly on all unmerged rows.
RATE_FORMULAS = {
    "picks": {},
    "shots": {
        "points_per_shot": ([("total_points", 1)], [("attempts", 1), ("ft_attempts", 0.44)]),
        "efg_percentage": ([("mades", 1), ("three_mades", 0.5)], [("attempts", 1)]),
        "ft_percentage": ([("ft_mades", 1)], [("ft_attempts", 1)]),
        "three_pa_rate": ([("three_attempts", 1)], [("attempts", 1)]),
        "three_pt_percentage": ([("three_mades", 1)], [("three_attempts", 1)]),
        "rim_attempt_rate": ([("rim_attempts", 1)], [("attempts", 1)]),
        "od_attempt_rate": ([("od_attempts", 1)], [("od_attempts", 1), ("cns_attempts", 1)]),
        "contested_attempt_rate": ([("contested_attempts", 1)],
                                   [("contested_attempts", 1), ("uncontested_attempts", 1)]),
    },
    "drives": {
        "points_per_drive": ([("points", 1)], [("total_drives", 1)]),
        "successful_drives_rate": ([("successful_drives", 1)], [("total_drives", 1)]),
        "blowby_rate": ([("blowby_count", 1)], [("total_drives", 1)]),
        "end_type_kickout_rate": ([("end_type_kickout_count", 1)], [("total_drives", 1)]),
        "end_type_turnover_rate": ([("end_type_turnover_count", 1)], [("total_drives", 1)]),
        "fouls_rate": ([("fouls", 1)], [("total_drives", 1)]),
    },
}
RATE_FORMULAS["picks"].update(_role_rates("handler"))
RATE_FORMULAS["picks"].update(_role_rates("screener"))
for _cov in ["over", "under", "switch", "ice", "blitz"]:
    RATE_FORMULAS["picks"]["handler_points_per_pick_vs_" + _cov] = (
        [("handler_points_vs_" + _cov, 1)], [("handler_picks_vs_" + _cov, 1)])
for _loc in LOCATIONS:
    RATE_FORMULAS["picks"]["handler_ppp_at_" + _loc] = (
        [("handler_points_at_" + _loc, 1)], [("handler_picks_at_" + _loc, 1)])


# --------------------------------------------------------------------------
# small helpers
# --------------------------------------------------------------------------

def clean(text):
    """A name as plain ASCII (accents dropped), so the output prints anywhere."""
    decomposed = unicodedata.normalize("NFKD", text or "")
    return "".join(ch for ch in decomposed if ord(ch) < 128)


def row_key(row):
    """(player_id, team_id): one player at one club, the grain of every table."""
    return (row["player_id"], row["team_id"])


def is_number(x):
    """True for a real number; False for None and for NaN."""
    return x is not None and x == x


def value(row, column):
    """A numeric cell as a float, or None when blank or missing."""
    return P.to_float(row.get(column))


def per_game(row, column):
    """A season count divided by games played, or None."""
    games = P.num(row, "games_played")
    return P.num(row, column) / games if games else None


def fmt3(x):
    """A number with three decimals (e.g. "0.914"), or "n/a" when missing."""
    return "n/a" if not is_number(x) else "%.3f" % x


def fmt_signed(x):
    """A number with an explicit sign and three decimals (e.g. "-0.238"), or "n/a"."""
    return "n/a" if not is_number(x) else "%+.3f" % x


def fmt_pct(fraction):
    """A 0-1 fraction as a percentage string."""
    return "n/a" if not is_number(fraction) else "%.1f%%" % (100 * fraction)


def ppp_se(points_per_unit, n):
    """Rough standard error of a points-per-pick (or per-drive) value.

    Uses project.py's approximation (variance of one pick's points ~ p*(2-p)).
    Returns None when it cannot be computed."""
    se = P.points_per_pick_se(points_per_unit, n) if is_number(points_per_unit) else None
    return se if is_number(se) else None


def fg_points(shot_row, prefix=""):
    """(field-goal points per attempt, standard error); prefix e.g. "contested_".

    Points per attempt = (2 x 2PM + 3 x 3PM) / FGA, which equals 2 x eFG%.
    Free throws are left out (the vendor's points_per_shot includes them).
    Every attempt scores 0, 2 or 3 points, so the variance E[x^2] - E[x]^2 is
    exact. Returns (None, None) when there are no attempts."""
    attempts = P.num(shot_row, prefix + "attempts")
    if attempts <= 0:
        return None, None
    twos = P.num(shot_row, prefix + "two_mades")
    threes = P.num(shot_row, prefix + "three_mades")
    mean_points = (2 * twos + 3 * threes) / attempts
    mean_square = (4 * twos + 9 * threes) / attempts
    return mean_points, math.sqrt(max(mean_square - mean_points ** 2, 0.0) / attempts)


def percentile_rank(x, values):
    """0-100: the share of the OTHER values in `values` that are lower than x.

    x must be one of `values` (the player himself is not counted)."""
    valid = [v for v in values if is_number(v)]
    if not is_number(x) or len(valid) < 2:
        return None
    return 100.0 * sum(1 for v in valid if v < x) / (len(valid) - 1)


def empirical_bayes(values, variances):
    """Shrink noisy per-player numbers toward their group mean (pure Python).

    The estimator of ml_analysis/ml_project.py Model 2:
      spread = sample variance of the values
      tau2   = max(spread - mean(variances), 0)   real differences between players
      w_i    = tau2 / (tau2 + v_i)                trust in player i's own number
      shrunk = mean + w_i * (value_i - mean)
    Returns a dict: mean, spread, tau2, noise_share, weights, shrunk."""
    n = len(values)
    group_mean = sum(values) / n
    # Total spread of the raw values between players (sample variance).
    spread = sum((v - group_mean) ** 2 for v in values) / (n - 1)
    # Part of that spread that sampling luck alone would produce.
    mean_noise = sum(variances) / n
    # What is left is the real difference between players; it cannot be negative.
    tau2 = max(spread - mean_noise, 0.0)
    # A player with a small sample (large variance) gets a small weight, so his
    # value is pulled most of the way back to the group mean.
    weights = [tau2 / (tau2 + v) if tau2 + v > 0 else 0.0 for v in variances]
    shrunk = [group_mean + w * (x - group_mean) for x, w in zip(values, weights)]
    # Printed on the boards as "noise alone would produce about N% of the spread".
    noise_share = min(mean_noise / spread, 1.0) if spread > 0 else None
    return {"mean": group_mean, "spread": spread, "tau2": tau2,
            "noise_share": noise_share, "weights": weights, "shrunk": shrunk}


# --------------------------------------------------------------------------
# data loading and notes
# --------------------------------------------------------------------------

def alias_map():
    """{player_id: (canonical_player_id, canonical_player_name)}, or {} if the file is missing."""
    if not os.path.exists(ALIASES_PATH):
        return {}
    with open(ALIASES_PATH, encoding="utf-8-sig", newline="") as fh:
        return {row["player_id"]: (row["canonical_player_id"], row["canonical_player_name"])
                for row in csv.DictReader(fh)}


def merge_aliases(rows, aliases, formulas):
    """One row per person and club: rows of a person listed under two ids are merged.

    A merged row takes the canonical id and name, sums every count column,
    recomputes the rates in `formulas` from those sums and leaves every other
    rate column blank (a rate cannot be summed). It also records the names it
    was listed under in "alias_names". Rows of people with one id are returned
    unchanged. Returns (rows, canonical names that were merged)."""
    # Group the rows by (canonical id, club). A person with one id forms a group
    # of one; a person listed under two ids at the same club forms a group of two.
    # `order` keeps the original row order so the output stays stable.
    groups, order = defaultdict(list), []
    for row in rows:
        canonical_id = aliases.get(row["player_id"], (row["player_id"], None))[0]
        key = (canonical_id, row["team_id"])
        if key not in groups:
            order.append(key)
        groups[key].append(row)
    out, merged_names = [], []
    for key in order:
        group = groups[key]
        if len(group) == 1:
            out.append(group[0])
            continue
        # Start from a copy of the first row, then give it the canonical identity.
        merged = dict(group[0])
        merged["player_id"], merged["player_name"] = key[0], aliases[group[0]["player_id"]][1]
        # Counts are summed; rates are blanked here and rebuilt just below.
        for column in group[0]:
            if column in IDENTITY_COLUMNS:
                continue
            if any(marker in column for marker in RATE_MARKERS):
                merged[column] = ""
                continue
            numbers = [P.to_float(r.get(column)) for r in group]
            numbers = [x for x in numbers if x is not None]
            merged[column] = repr(sum(numbers)) if numbers else ""
        # Rebuild every rate this script prints from the summed counts.
        for column, (numerator, denominator) in formulas.items():
            den = sum(weight * P.num(merged, c) for c, weight in denominator)
            num = sum(weight * P.num(merged, c) for c, weight in numerator)
            merged[column] = repr(num / den) if den > 0 else ""
        merged["alias_names"] = sorted({r["player_name"] for r in group})
        out.append(merged)
        merged_names.append(merged["player_name"])
    return out, merged_names


def load_tables():
    """Load the three season tables, drop the "total" rows of traded players and
    merge the people listed under two ids.

    Returns (tables, dropped, merged): {name: rows}, {name: number of "total"
    rows dropped} and {name: canonical names of the merged people}."""
    raw = {"picks": P.load_csv(P.PICKS_FILE),
           "shots": P.load_csv(SHOTS_FILE),
           "drives": P.load_csv(DRIVES_FILE)}
    aliases = alias_map()
    tables, dropped, merged = {}, {}, {}
    for name, rows in raw.items():
        # Drop the "total" rows of traded players (one row per club is kept).
        real = P.real_rows(rows)
        dropped[name] = len(rows) - len(real)
        # Then merge the people of player_id_aliases.csv into one row per club.
        tables[name], merged[name] = merge_aliases(real, aliases, RATE_FORMULAS[name])
    return tables, dropped, merged


def print_data_notes(tables, dropped, merged):
    """Row counts, traded players, and people merged from two ids."""
    print("\nDATA NOTES")
    print("  season tables: %d of %d games, offence only, one row per player and club"
          % (P.SEASON_GAMES_INCLUDED, P.SEASON_GAMES_TOTAL))
    for name in ("picks", "shots", "drives"):
        print("    %-6s %4d rows  (%d 'total' rows of traded players dropped)"
              % (name, len(tables[name]), dropped[name]))
    clubs_per_name = defaultdict(set)
    for rows in tables.values():
        for row in rows:
            clubs_per_name[clean(row["player_name"])].add(row["team_id"])
    traded = sorted(name for name, clubs in clubs_per_name.items() if len(clubs) > 1)
    print("  traded players, scouted once per club: %s" % (", ".join(traded) or "none"))
    people = sorted({clean(n) for names in merged.values() for n in names})
    print("  merged, listed under two ids (player_id_aliases.csv): %s" % (", ".join(people) or "none"))
    if people:
        print("    counts summed and rates recomputed; games_played is the sum over both ids,")
        print("    so for these players it can count a game twice and per-game figures run low")


# --------------------------------------------------------------------------
# coverage effects (part 1 and 2)
# --------------------------------------------------------------------------

def coverage_effects(pick_rows):
    """Shrunk effect of each coverage for every peer handler.

    For coverage c and handler i (250+ picks, 30+ picks vs c):
      raw delta = PPP vs c - season PPP      (project.py step 3B.4 for c = switch)
      variance  = points_per_pick_se(season PPP, n_c, n_total)**2
    The deltas of all such handlers are shrunk with empirical_bayes(). The rough
    95% range also counts the uncertainty of the league-wide mean, so it is a
    little wider than the range printed by ml_analysis/ml_project.py.

    Returns {coverage: {"n", "tau2", "mean", "by_key": {key: estimate}}}."""
    effects = {}
    for cov in P.COVERAGES:
        # Collect, for this one coverage, the raw effect and its noise for every
        # card holder who faced it often enough to be judged.
        keys, deltas, variances = [], [], []
        for row in pick_rows:
            n_total = P.num(row, "handler_total_picks")
            if n_total < CARD_MIN_PICKS:
                continue
            n_cov = P.num(row, "handler_picks_vs_%s" % cov)
            ppp_cov = value(row, "handler_points_per_pick_vs_%s" % cov)
            ppp_season = value(row, "handler_ppp")
            if n_cov < SHRINK_MIN_PICKS or ppp_cov is None or not ppp_season:
                continue
            # Standard error of the DIFFERENCE between his PPP vs this coverage
            # and his season PPP (project.py formula with n_total given).
            se = P.points_per_pick_se(ppp_season, n_cov, n_total)
            if not is_number(se):
                continue
            keys.append(row_key(row))
            deltas.append(ppp_cov - ppp_season)
            variances.append(se * se)
        model = {"n": len(keys), "tau2": None, "mean": None, "by_key": {}}
        if len(keys) >= EB_MIN_PLAYERS:
            eb = empirical_bayes(deltas, variances)
            model.update(tau2=eb["tau2"], mean=eb["mean"], noise_share=eb["noise_share"])
            # Uncertainty of the league-wide mean effect itself.
            mean_variance = eb["spread"] / len(keys)
            for k, raw, var, weight, shrunk in zip(keys, deltas, variances, eb["weights"], eb["shrunk"]):
                # Rough 95% margin of the shrunk value: the part that comes from his
                # own (noisy) number plus the part borrowed from the league mean.
                margin = 1.96 * math.sqrt(weight * var + (1 - weight) ** 2 * mean_variance)
                model["by_key"][k] = {"raw": raw, "se": math.sqrt(var), "weight": weight,
                                      "shrunk": shrunk, "low": shrunk - margin, "high": shrunk + margin}
        effects[cov] = model
    return effects


def coverage_reading(estimate):
    """Plain-language reading of one shrunk effect, from the DEFENCE's side."""
    if estimate["high"] < 0:
        return "slows him (clear)"
    if estimate["low"] > 0:
        return "helps him (clear)"
    if estimate["shrunk"] <= -NEUTRAL_BAND:
        return "slows him (lean)"
    if estimate["shrunk"] >= NEUTRAL_BAND:
        return "helps him (lean)"
    return "neutral"


def reliable_coverages(row):
    """{coverage: (picks, PPP)} for the coverages with MIN_SPLIT_PICKS+ picks."""
    out = {}
    for cov in P.COVERAGES:
        n = P.num(row, "handler_picks_vs_%s" % cov)
        ppp = value(row, "handler_points_per_pick_vs_%s" % cov)
        if ppp is not None and n >= MIN_SPLIT_PICKS:
            out[cov] = (n, ppp)
    return out


def raw_spread(row):
    """Best-minus-worst PPP over the reliable coverages (project.py step 3B.3).

    Returns {"best", "worst", "spread", "se"} or None with fewer than two."""
    reliable = reliable_coverages(row)
    if len(reliable) < 2:
        return None
    best = max(reliable, key=lambda c: reliable[c][1])
    worst = min(reliable, key=lambda c: reliable[c][1])
    se_best = P.points_per_pick_se(reliable[best][1], reliable[best][0])
    se_worst = P.points_per_pick_se(reliable[worst][1], reliable[worst][0])
    se = math.sqrt(se_best ** 2 + se_worst ** 2) if is_number(se_best) and is_number(se_worst) else None
    return {"best": best, "worst": worst, "spread": reliable[best][1] - reliable[worst][1], "se": se}


def handler_estimates(row, effects):
    """{coverage: shrunk estimate} for this handler (only coverages he was shrunk on)."""
    k = row_key(row)
    return {cov: effects[cov]["by_key"][k] for cov in P.COVERAGES if k in effects[cov]["by_key"]}


# --------------------------------------------------------------------------
# part 1: handler cards
# --------------------------------------------------------------------------

# Profile tags: (label when in the top quarter, label when in the bottom quarter
# or None, value function). Judged against the other peer handlers.
PEER_TAGS = [
    ("high-volume pick engine", None, lambda r: per_game(r, "handler_total_picks")),
    ("scores himself off the screen", None, lambda r: value(r, "handler_score_rate")),
    ("creates shots for others", None, lambda r: value(r, "handler_assist_opportunity_rate")),
    ("turnover-prone", "protects the ball", lambda r: value(r, "handler_turnover_rate")),
    ("pulls up from three", "rarely shoots threes off the screen", lambda r: value(r, "handler_shot_rate_3pt")),
]


def profile_tags(row, peers):
    """Tags for the metrics where this handler is in the top or bottom quarter."""
    tags = []
    for high_label, low_label, value_fn in PEER_TAGS:
        rank = percentile_rank(value_fn(row), [value_fn(r) for r in peers])
        if rank is None:
            continue
        if rank >= TAG_TOP:
            tags.append(high_label)
        elif low_label and rank <= TAG_BOTTOM:
            tags.append(low_label)
    return tags


def print_how_to_read():
    """Legend printed once before the cards."""
    P.print_section_banner("PART 1 - HANDLER CARDS: HOW TO READ THEM")
    print("One card per pick-and-roll handler with %d+ direct picks, biggest volume first." % CARD_MIN_PICKS)
    print("  PPP       points per pick: points his team scores per direct pick he handles")
    print("  vs own    PPP against that coverage minus his own season PPP (raw)")
    print("  shrunk    the same effect after noise adjustment: pulled toward the league-wide")
    print("            effect of that coverage by the amount his sample size deserves")
    print("  range     rough 95% range of the shrunk effect")
    print("  reading   from the DEFENCE's point of view. 'clear' = the range excludes zero;")
    print("            'lean' = the effect points one way but the range includes zero;")
    print("            'neutral' = shrunk effect within +/-%.2f PPP" % NEUTRAL_BAND)
    print("  Splits under %d picks are not read; a coverage needs %d picks to be shrunk."
          % (MIN_SPLIT_PICKS, SHRINK_MIN_PICKS))
    print("  Profile tags compare him with the other card holders (top / bottom quarter).")


def print_handler_card(position, row, ctx):
    """Print one scouting card and return a summary dict for the scouting sheet."""
    peers, effects = ctx["peers"], ctx["effects"]
    k = row_key(row)
    games = P.num(row, "games_played")
    n_picks = P.num(row, "handler_total_picks")
    picks_per_game = n_picks / games if games else float("nan")
    ppp = value(row, "handler_ppp")
    # Efficiency rank among the card holders: 1 + number of peers with a higher PPP.
    ppp_rank = 1 + sum(1 for r in peers if P.num(r, "handler_ppp") > (ppp or 0))

    P.print_section_banner("%d. %s - %s" % (position, clean(row["player_name"]), clean(row["team_name"])))

    print("PICK-AND-ROLL OUTPUT (season, %d games)" % games)
    print("  direct picks ............ %.0f  (%.1f per game, volume rank %d of %d)"
          % (n_picks, picks_per_game, position, len(peers)))
    print("  points per pick ......... %s +/- %s  (rank %d of %d; card-holder average %.3f)"
          % (fmt3(ppp), fmt3(ppp_se(ppp, n_picks)), ppp_rank, len(peers), ctx["peer_avg_ppp"]))
    print("  how his picks end ....... scores %s | assists %s | turnover %s"
          % (fmt_pct(value(row, "handler_score_rate")), fmt_pct(value(row, "handler_assist_rate")),
             fmt_pct(value(row, "handler_turnover_rate"))))
    print("  pass creates a shot ..... %s of picks (includes the assists)"
          % fmt_pct(value(row, "handler_assist_opportunity_rate")))
    print("  he shoots on ............ %s of picks: 2-pointers %s of those shots at %s,"
          % (fmt_pct(value(row, "handler_shot_taken_pct")), fmt_pct(value(row, "handler_shot_rate_2pt")),
             fmt_pct(value(row, "handler_fg2_pct"))))
    print("                            3-pointers %s at %s"
          % (fmt_pct(value(row, "handler_shot_rate_3pt")), fmt_pct(value(row, "handler_fg3_pct"))))
    tags = profile_tags(row, peers)
    print("  profile ................. %s" % (", ".join(tags) if tags else "no top- or bottom-quarter trait"))

    # How opponents defend him, and the shrunk effect of each coverage.
    print("\nHOW OPPONENTS DEFEND HIM, AND WHAT EACH COVERAGE DOES (points per pick)")
    print("  %-8s %6s %6s %6s %7s %7s  %-16s  %s"
          % ("coverage", "picks", "share", "PPP", "vs own", "shrunk", "rough 95% range", "reading"))
    # "share" is out of the picks that carry a coverage label (the labelled
    # total can differ from handler_total_picks by a pick or two).
    coverage_picks = {cov: P.num(row, "handler_picks_vs_%s" % cov) for cov in P.COVERAGES}
    total_coded = sum(coverage_picks.values()) or 1.0
    estimates = handler_estimates(row, effects)
    # One table row per coverage: unreadable (too few picks), raw only (not
    # enough picks to shrink), or raw plus shrunk effect, range and reading.
    for cov in P.COVERAGES:
        n = coverage_picks[cov]
        share = "%5.1f%%" % (100 * n / total_coded)
        ppp_cov = value(row, "handler_points_per_pick_vs_%s" % cov)
        if n < MIN_SPLIT_PICKS or ppp_cov is None:
            print("  %-8s %6.0f %6s   too few picks to read" % (cov, n, share))
            continue
        delta = ppp_cov - ppp if is_number(ppp) else None
        if cov in estimates:
            est = estimates[cov]
            note = " *" if effects[cov]["tau2"] == 0 else ""
            print("  %-8s %6.0f %6s %6.3f %7s %7s  %+.3f to %+.3f  %s%s"
                  % (cov, n, share, ppp_cov, fmt_signed(delta), fmt_signed(est["shrunk"]),
                     est["low"], est["high"], coverage_reading(est), note))
        else:
            print("  %-8s %6.0f %6s %6.3f %7s %7s  %-16s  raw only (under %d picks)"
                  % (cov, n, share, ppp_cov, fmt_signed(delta), "", "", SHRINK_MIN_PICKS))
    if any(effects[cov]["tau2"] == 0 for cov in estimates):
        print("  * for this coverage the data show no real differences between handlers,")
        print("    so every handler gets the league-wide effect")
    # Raw spread = project.py's decision metric; the noise-adjusted spread is
    # the same idea on the shrunk effects and is what the scouting sheet sorts by.
    spread = raw_spread(row)
    adjusted_spread = None
    if len(estimates) >= 2:
        shrunk_values = [e["shrunk"] for e in estimates.values()]
        adjusted_spread = max(shrunk_values) - min(shrunk_values)
    if spread:
        verdict = ("above the %.2f rule: his output depends on the coverage" if spread["spread"] > SPREAD_RULE
                   else "below the %.2f rule: roughly coverage-proof") % SPREAD_RULE
        print("  raw spread best-worst ... %.3f PPP (%s vs %s, SE %s) - %s"
              % (spread["spread"], spread["best"], spread["worst"], fmt3(spread["se"]), verdict))
    if adjusted_spread is not None:
        print("  noise-adjusted spread ... %.3f PPP (largest minus smallest shrunk effect)" % adjusted_spread)

    # Screen location.
    print("\nSCREEN LOCATION")
    locations = {}
    parts = []
    for loc in LOCATIONS:
        n = P.num(row, "handler_picks_at_%s" % loc)
        ppp_loc = value(row, "handler_ppp_at_%s" % loc)
        parts.append("%s %.0f picks %s" % (loc, n, fmt3(ppp_loc) if n >= MIN_SPLIT_PICKS else "(thin)"))
        if n >= MIN_SPLIT_PICKS and ppp_loc is not None:
            locations[loc] = (n, ppp_loc)
    print("  " + " | ".join(parts))

    # Shooting, all field-goal attempts of the season.
    shot = ctx["shots"].get(k)
    print("\nSHOOTING (every field-goal attempt of the season)")
    if shot is None:
        print("  no row in the shots table")
    else:
        points, points_se = fg_points(shot)
        print("  %.0f attempts, %s field-goal points per attempt +/- %s (= 2 x eFG %s)"
              % (P.num(shot, "attempts"), fmt3(points), fmt3(points_se),
                 fmt_pct(value(shot, "efg_percentage"))))
        print("  with free throws: %s points per shooting chance; FT %s on %.0f free throws"
              % (fmt3(value(shot, "points_per_shot")), fmt_pct(value(shot, "ft_percentage")),
                 P.num(shot, "ft_attempts")))
        print("  diet: threes %s of shots (%s made), at the rim %s, off the dribble %s"
              % (fmt_pct(value(shot, "three_pa_rate")), fmt_pct(value(shot, "three_pt_percentage")),
                 fmt_pct(value(shot, "rim_attempt_rate")), fmt_pct(value(shot, "od_attempt_rate"))))
        print("  pressure: %s of shots contested - %s points per attempt contested vs %s open"
              % (fmt_pct(value(shot, "contested_attempt_rate")), fmt3(fg_points(shot, "contested_")[0]),
                 fmt3(fg_points(shot, "uncontested_")[0])))

    # Drives.
    drive = ctx["drives"].get(k)
    print("\nDRIVES")
    if drive is None:
        print("  no row in the drives table")
    else:
        n_drives = P.num(drive, "total_drives")
        ppd = value(drive, "points_per_drive")
        print("  %.0f drives (%.1f per game), %s points per drive +/- %s, success %s"
              % (n_drives, per_game(drive, "total_drives") or 0.0, fmt3(ppd), fmt3(ppp_se(ppd, n_drives)),
                 fmt_pct(value(drive, "successful_drives_rate"))))
        print("  blow-by %s, kick-out %s, turnover %s, foul drawn %s"
              % (fmt_pct(value(drive, "blowby_rate")), fmt_pct(value(drive, "end_type_kickout_rate")),
                 fmt_pct(value(drive, "end_type_turnover_rate")), fmt_pct(value(drive, "fouls_rate"))))

    # The scouting call. "defend with" = the coverage with the most negative
    # shrunk effect (if it is beyond the neutral band); "avoid" = the one with
    # the most positive shrunk effect. The summary dict feeds the scouting sheet.
    print("\nSCOUTING CALL")
    summary = {"row": row, "ppp": ppp, "spread": spread["spread"] if spread else None,
               "adjusted_spread": adjusted_spread, "best": None, "best_shrunk": None,
               "confidence": None, "avoid": None, "avoid_shrunk": None, "points_per_game": None}
    if estimates:
        best = min(estimates, key=lambda c: estimates[c]["shrunk"])
        worst = max(estimates, key=lambda c: estimates[c]["shrunk"])
        b = estimates[best]
        if b["shrunk"] <= -NEUTRAL_BAND:
            confidence = "clear" if b["high"] < 0 else "lean"
            # Points saved per game if every one of his picks met this coverage.
            saving = -b["shrunk"] * picks_per_game
            print("  defend with ............. %s (shrunk %+.3f PPP, range %+.3f to %+.3f: %s)"
                  % (best, b["shrunk"], b["low"], b["high"],
                     "clear" if confidence == "clear" else "a lean, not proven"))
            print("  rough value ............. about %.1f points per game if used on all his picks"
                  % saving)
            print("                            (upper bound: assumes he does not adapt)")
            summary.update(best=best, best_shrunk=b["shrunk"], confidence=confidence, points_per_game=saving)
        else:
            print("  defend with ............. no coverage measurably slows him - play your base defence")
        w = estimates[worst]
        if worst != best and w["shrunk"] >= NEUTRAL_BAND:
            print("  avoid ................... %s (shrunk %+.3f PPP, range %+.3f to %+.3f)"
                  % (worst, w["shrunk"], w["low"], w["high"]))
            summary.update(avoid=worst, avoid_shrunk=w["shrunk"])
    else:
        print("  defend with ............. not enough picks against any coverage to judge")
    # Screen-location advice: only when the best and worst readable locations
    # differ by more than project.py's 0.15 PPP rule; the gap is also shown in
    # standard errors so the reader can judge how solid it is.
    if len(locations) >= 2:
        best_loc = max(locations, key=lambda l: locations[l][1])
        worst_loc = min(locations, key=lambda l: locations[l][1])
        gap = locations[best_loc][1] - locations[worst_loc][1]
        se_a = P.points_per_pick_se(locations[best_loc][1], locations[best_loc][0])
        se_b = P.points_per_pick_se(locations[worst_loc][1], locations[worst_loc][0])
        gap_se = math.sqrt(se_a ** 2 + se_b ** 2) if is_number(se_a) and is_number(se_b) else None
        if gap > SPREAD_RULE:
            print("  screen location ......... steer screens away from the %s (%.3f there vs %.3f at %s;"
                  % (best_loc, locations[best_loc][1], locations[worst_loc][1], worst_loc))
            print("                            gap %.3f PPP = %s standard errors)"
                  % (gap, "%.1f" % (gap / gap_se) if gap_se else "n/a"))
        else:
            print("  screen location ......... no location stands out (gap %.3f PPP)" % gap)
    return summary


def print_scouting_sheet(summaries):
    """All card holders on one page, most coverage-dependent first."""
    P.print_section_banner("PART 2 - SCOUTING SHEET: THE %d HANDLERS ON ONE PAGE" % len(summaries))
    print("Sorted by the noise-adjusted coverage spread: at the top, the handlers whose")
    print("output depends most on how the screen is defended; at the bottom, the most")
    print("scheme-proof ones. 'raw' is the best-minus-worst PPP over coverages with %d+" % MIN_SPLIT_PICKS)
    print("picks; 'adj' the same after noise adjustment. 'pts/g' is the rough value of the")
    print("'defend with' coverage per game, an upper bound.")
    print("\n%-22s %-17s %6s %6s %6s  %-7s %7s %-5s  %-7s %5s"
          % ("handler", "team", "PPP", "raw", "adj", "defend", "effect", "call", "avoid", "pts/g"))
    # Handlers without an adjusted spread (fewer than two shrunk coverages) go last.
    ordered = sorted(summaries, key=lambda s: -(s["adjusted_spread"] if is_number(s["adjusted_spread"]) else -1))
    for s in ordered:
        row = s["row"]
        print("%-22s %-17s %6s %6s %6s  %-7s %7s %-5s  %-7s %5s"
              % (clean(row["player_name"])[:22], clean(row["team_name"])[:17], fmt3(s["ppp"]),
                 fmt3(s["spread"]), fmt3(s["adjusted_spread"]), s["best"] or "-",
                 fmt_signed(s["best_shrunk"]) if s["best"] else "", s["confidence"] or "",
                 s["avoid"] or "-", "%.1f" % s["points_per_game"] if s["points_per_game"] else ""))
    clear = sum(1 for s in summaries if s["confidence"] == "clear")
    lean = sum(1 for s in summaries if s["confidence"] == "lean")
    none = len(summaries) - clear - lean
    counts = defaultdict(int)
    for s in summaries:
        if s["best"]:
            counts[s["best"]] += 1
    print("\n%d of %d handlers have a CLEAR best coverage, %d only a lean, %d none at all."
          % (clear, len(summaries), lean, none))
    if counts:
        print("Coverage most often recommended: %s"
              % ", ".join("%s %d" % (c, n) for c, n in sorted(counts.items(), key=lambda x: -x[1])))
    print("Read the leans as hypotheses to check on video, not as instructions.")


# --------------------------------------------------------------------------
# part 3: role boards
# --------------------------------------------------------------------------

def build_board(rows, min_volume, volume_fn, value_fn, se_fn):
    """Qualifying rows with their raw value, SE and noise-adjusted value, ranked.

    Returns (entries, info). Entries are sorted by the adjusted value, best first."""
    # Keep only players above the minimum volume who have a value.
    entries = []
    for row in rows:
        volume = volume_fn(row)
        raw = value_fn(row)
        if volume < min_volume or not is_number(raw):
            continue
        entries.append({"row": row, "volume": volume, "value": raw, "se": se_fn(row)})
    # Shrinkage needs a positive standard error; anyone without one keeps his
    # raw value as his adjusted value (setdefault below).
    usable = [e for e in entries if is_number(e["se"]) and e["se"] > 0]
    info = {"n": len(entries), "noise_share": None, "mean": None}
    if len(usable) >= EB_MIN_PLAYERS:
        eb = empirical_bayes([e["value"] for e in usable], [e["se"] ** 2 for e in usable])
        for e, shrunk in zip(usable, eb["shrunk"]):
            e["adjusted"] = shrunk
        info.update(mean=eb["mean"], noise_share=eb["noise_share"])
    for e in entries:
        e.setdefault("adjusted", e["value"])
    # Best adjusted value first; ties broken by the raw value.
    entries.sort(key=lambda e: (-e["adjusted"], -e["value"]))
    for rank, e in enumerate(entries, 1):
        e["rank"] = rank
    return entries, info


def build_boards(tables):
    """The four role boards, keyed by short name.

    Each definition is: (key, title, volume label, value label, table rows,
    minimum volume, volume function, value function, standard-error function).
    The functions are kept on the board so the player lookup can explain why
    a player below the minimum is not ranked."""
    definitions = [
        ("shooters", "SHOOTERS", "field-goal attempts", "field-goal points per attempt", tables["shots"],
         BOARD_MIN_SHOTS, lambda r: P.num(r, "attempts"), lambda r: fg_points(r)[0], lambda r: fg_points(r)[1]),
        ("handlers", "PICK-AND-ROLL HANDLERS", "direct picks as handler", "points per pick", tables["picks"],
         BOARD_MIN_HANDLER_PICKS, lambda r: P.num(r, "handler_total_picks"), lambda r: value(r, "handler_ppp"),
         lambda r: ppp_se(value(r, "handler_ppp"), P.num(r, "handler_total_picks"))),
        ("screeners", "SCREENERS (ROLL AND POP MEN)", "direct picks as screener", "points per pick",
         tables["picks"], BOARD_MIN_SCREENER_PICKS, lambda r: P.num(r, "screener_total_picks"),
         lambda r: value(r, "screener_ppp"),
         lambda r: ppp_se(value(r, "screener_ppp"), P.num(r, "screener_total_picks"))),
        ("drivers", "DRIVERS", "drives", "points per drive", tables["drives"], BOARD_MIN_DRIVES,
         lambda r: P.num(r, "total_drives"), lambda r: value(r, "points_per_drive"),
         lambda r: ppp_se(value(r, "points_per_drive"), P.num(r, "total_drives"))),
    ]
    boards = {}
    for name, title, volume_label, value_label, rows, minimum, volume_fn, value_fn, se_fn in definitions:
        entries, info = build_board(rows, minimum, volume_fn, value_fn, se_fn)
        boards[name] = {"title": title, "volume_label": volume_label, "value_label": value_label,
                        "minimum": minimum, "entries": entries, "info": info, "rows": rows,
                        "by_key": {row_key(e["row"]): e for e in entries},
                        "volume_fn": volume_fn, "value_fn": value_fn, "se_fn": se_fn}
    return boards


def print_board_header(number, board):
    """Banner and reading notes shared by every board."""
    info = board["info"]
    P.print_section_banner("PART 3.%d - ROLE BOARD: %s (%d+ %s, n=%d)"
                           % (number, board["title"], board["minimum"], board["volume_label"], info["n"]))
    print("Ranked by NOISE-ADJUSTED %s ('adj'): each raw value is pulled toward" % board["value_label"])
    print("the board average by the amount its sample size deserves. '+/-' is a rough")
    print("standard error of the raw value.")
    if info["noise_share"] is not None:
        print("Sampling noise alone would produce about %.0f%% of the spread in raw values;"
              % (100 * info["noise_share"]))
        print("the rest looks like real differences between players. Board average %.3f."
              % info["mean"])


def shown(entries, top):
    """The first `top` entries, or all of them when top is 0."""
    return entries if top <= 0 else entries[:top]


def print_shooters(board, top):
    """Print board 3.1: shooters ranked by noise-adjusted field-goal points per attempt.

    Columns: attempts, raw points per attempt with its standard error, the
    adjusted value, the vendor's free-throw-inclusive points_per_shot, and the
    shot diet (three-point share and make rate, off-dribble share, contested
    share). `top` limits the rows printed (0 = all)."""
    print_board_header(1, board)
    print("\n%3s %-22s %-16s %5s %6s %6s %6s %6s %6s %6s %6s %6s"
          % ("#", "player", "team", "FGA", "pts/A", "+/-", "adj", "w/FT", "3PA", "3P%", "offdr", "contst"))
    for e in shown(board["entries"], top):
        r = e["row"]
        print("%3d %-22s %-16s %5.0f %6.3f %6s %6.3f %6s %6s %6s %6s %6s"
              % (e["rank"], clean(r["player_name"])[:22], clean(r["team_name"])[:16], e["volume"], e["value"],
                 fmt3(e["se"]), e["adjusted"], fmt3(value(r, "points_per_shot")),
                 fmt_pct(value(r, "three_pa_rate")), fmt_pct(value(r, "three_pt_percentage")),
                 fmt_pct(value(r, "od_attempt_rate")), fmt_pct(value(r, "contested_attempt_rate"))))
    print("pts/A = field-goal points per attempt (2 x eFG%); w/FT = the vendor's points_per_shot,")
    print("which adds free throws: points / (FGA + 0.44 x FTA). 3PA = share of shots that are")
    print("threes; offdr = off the dribble; contst = contested.")


def print_handlers(board, top):
    """Print board 3.2: pick-and-roll handlers ranked by noise-adjusted points per pick.

    Besides volume and PPP it shows how the picks end (score / shot-creating
    pass / turnover) and the raw coverage spread with the coverage that hurts
    him most, as a pointer to the full card. `top` limits the rows (0 = all)."""
    print_board_header(2, board)
    print("\n%3s %-22s %-16s %5s %5s %6s %6s %6s %6s %6s %6s %6s %-6s"
          % ("#", "player", "team", "picks", "/g", "PPP", "+/-", "adj", "score", "chance", "TO",
             "spread", "worst"))
    for e in shown(board["entries"], top):
        r = e["row"]
        spread = raw_spread(r)
        print("%3d %-22s %-16s %5.0f %5.1f %6.3f %6s %6.3f %6s %6s %6s %6s %-6s"
              % (e["rank"], clean(r["player_name"])[:22], clean(r["team_name"])[:16], e["volume"],
                 per_game(r, "handler_total_picks") or 0.0, e["value"], fmt3(e["se"]), e["adjusted"],
                 fmt_pct(value(r, "handler_score_rate")), fmt_pct(value(r, "handler_assist_opportunity_rate")),
                 fmt_pct(value(r, "handler_turnover_rate")),
                 fmt3(spread["spread"]) if spread else "n/a", spread["worst"] if spread else "-"))
    print("score = he scores; chance = his pass creates a shot; TO = turnover (shares of picks).")
    print("spread / worst = raw best-minus-worst coverage PPP and the coverage that hurts him most")
    print("(coverages with %d+ picks; raw, so read it with the cards' noise-adjusted numbers)."
          % MIN_SPLIT_PICKS)


def print_screeners(board, top):
    """Print board 3.3: screeners ranked by noise-adjusted points per pick as screener.

    The "pop" column (share of his shots that are threes) separates pick-and-pop
    shooters from roll men. `top` limits the rows printed (0 = all)."""
    print_board_header(3, board)
    print("\n%3s %-22s %-16s %5s %6s %6s %6s %6s %6s %6s %6s"
          % ("#", "player", "team", "picks", "PPP", "+/-", "adj", "score", "FG2%", "pop", "TO"))
    for e in shown(board["entries"], top):
        r = e["row"]
        print("%3d %-22s %-16s %5.0f %6.3f %6s %6.3f %6s %6s %6s %6s"
              % (e["rank"], clean(r["player_name"])[:22], clean(r["team_name"])[:16], e["volume"], e["value"],
                 fmt3(e["se"]), e["adjusted"], fmt_pct(value(r, "screener_score_rate")),
                 fmt_pct(value(r, "screener_fg2_pct")), fmt_pct(value(r, "screener_shot_rate_3pt")),
                 fmt_pct(value(r, "screener_turnover_rate"))))
    print("score = the screener scores; FG2% = his 2-point make rate after the screen;")
    print("pop = share of his shots that are threes (a 'pop' rather than a 'roll' threat).")


def print_drivers(board, top):
    """Print board 3.4: drivers ranked by noise-adjusted points per drive.

    Also shows drives per game and how drives end (success, blow-by, kick-out,
    turnover, foul drawn). `top` limits the rows printed (0 = all)."""
    print_board_header(4, board)
    print("\n%3s %-22s %-16s %5s %5s %6s %6s %6s %6s %6s %6s %6s %6s"
          % ("#", "player", "team", "drv", "/g", "PPD", "+/-", "adj", "succ", "blowby", "kick", "TO", "foul"))
    for e in shown(board["entries"], top):
        r = e["row"]
        print("%3d %-22s %-16s %5.0f %5.1f %6.3f %6s %6.3f %6s %6s %6s %6s %6s"
              % (e["rank"], clean(r["player_name"])[:22], clean(r["team_name"])[:16], e["volume"],
                 per_game(r, "total_drives") or 0.0, e["value"], fmt3(e["se"]), e["adjusted"],
                 fmt_pct(value(r, "successful_drives_rate")), fmt_pct(value(r, "blowby_rate")),
                 fmt_pct(value(r, "end_type_kickout_rate")), fmt_pct(value(r, "end_type_turnover_rate")),
                 fmt_pct(value(r, "fouls_rate"))))
    print("PPD = points per drive (own baskets plus assisted baskets, free throws excluded);")
    print("succ = basket, assist or foul drawn; kick = ends in a kick-out pass.")


# --------------------------------------------------------------------------
# player lookup
# --------------------------------------------------------------------------

def print_player_lookup(query, tables, ctx, boards):
    """Every role of every player whose name contains `query` (case-insensitive)."""
    # Accent-free, case-free substring match, also against the other names a
    # merged player was listed under.
    needle = clean(query).lower()
    matches = {}
    for rows in tables.values():
        for row in rows:
            names = [row["player_name"]] + row.get("alias_names", [])
            if any(needle in clean(n).lower() for n in names):
                matches[row_key(row)] = (clean(row["player_name"]), clean(row["team_name"]))
    if not matches:
        print("\nNo player name contains '%s'." % query)
        return 1
    if len(matches) > LOOKUP_MAX_MATCHES:
        print("\n%d players match '%s'; please narrow the search. Matches:" % (len(matches), query))
        for name, team in sorted(matches.values())[:40]:
            print("  %s - %s" % (name, team))
        return 0
    labels = [("shooters", "shooter"), ("handlers", "pick handler"),
              ("screeners", "screener"), ("drivers", "driver")]
    peer_positions = {row_key(r): i + 1 for i, r in enumerate(ctx["peers"])}
    for k, (name, team) in sorted(matches.items(), key=lambda item: item[1]):
        P.print_section_banner("PLAYER LOOKUP - %s - %s" % (name, team))
        print("ROLES (rank among the qualifying players of each board)")
        for board_name, label in labels:
            board = boards[board_name]
            entry = board["by_key"].get(k)
            if entry is not None:
                better_than = percentile_rank(entry["adjusted"], [e["adjusted"] for e in board["entries"]])
                print("  %-13s rank %d of %d | %.0f %s | %s %s +/- %s | adjusted %.3f | ahead of %.0f%%"
                      % (label, entry["rank"], len(board["entries"]), entry["volume"], board["volume_label"],
                         fmt3(entry["value"]), board["value_label"], fmt3(entry["se"]), entry["adjusted"],
                         better_than or 0.0))
                continue
            row = next((r for r in board["rows"] if row_key(r) == k), None)
            if row is None:
                print("  %-13s no row in this table" % label)
            else:
                print("  %-13s not ranked: %.0f %s (minimum %d), raw %s %s"
                      % (label, board["volume_fn"](row), board["volume_label"], board["minimum"],
                         fmt3(board["value_fn"](row)), board["value_label"]))
        if k in peer_positions:
            print_handler_card(peer_positions[k], ctx["peer_rows"][k], ctx)
        else:
            print("\n(No handler card: under %d direct picks as handler.)" % CARD_MIN_PICKS)
    return 0


# --------------------------------------------------------------------------
# main
# --------------------------------------------------------------------------

def build_context(tables):
    """Peer handlers, their coverage effects and the shots / drives lookups."""
    peers = [r for r in tables["picks"] if P.num(r, "handler_total_picks") >= CARD_MIN_PICKS]
    peers.sort(key=lambda r: -P.num(r, "handler_total_picks"))
    if not peers:
        raise SystemExit("No handler has %d+ direct picks - no cards to print." % CARD_MIN_PICKS)
    return {"peers": peers,
            "peer_rows": {row_key(r): r for r in peers},
            "peer_avg_ppp": P.mean([P.num(r, "handler_ppp") for r in peers]),
            "effects": coverage_effects(tables["picks"]),
            "shots": {row_key(r): r for r in tables["shots"]},
            "drives": {row_key(r): r for r in tables["drives"]}}


def main(argv=None):
    """Parse the command line, load the data once and print the requested parts.

    Returns the process exit code: 0 on success, 1 when --player matches no one."""
    parser = argparse.ArgumentParser(description="Player scouting reports from the ACB season tables.")
    parser.add_argument("--section", choices=["all", "cards", "boards"], default="all",
                        help="cards = handler cards and scouting sheet; boards = role boards")
    parser.add_argument("--player", help="print every role of the players whose name contains this text")
    parser.add_argument("--top", type=int, default=DEFAULT_TOP, help="rows per role board (0 = all)")
    args = parser.parse_args(argv)

    if not os.path.isdir(P.AGG):
        raise SystemExit("Data folder not found: %s" % P.AGG)
    # Everything is computed up front; the printing below only reads from it.
    tables, dropped, merged = load_tables()
    ctx = build_context(tables)
    boards = build_boards(tables)

    P.print_section_banner("PLAYER SCOUTING REPORTS - LIGA ACB 2025-2026 (SkillCorner season tables)")
    print("Offensive scouting from the season aggregates. Read-only; prints to the screen.")
    print_data_notes(tables, dropped, merged)

    if args.player:
        return print_player_lookup(args.player, tables, ctx, boards)

    if args.section in ("all", "cards"):
        print_how_to_read()
        summaries = [print_handler_card(i + 1, row, ctx) for i, row in enumerate(ctx["peers"])]
        print_scouting_sheet(summaries)
    if args.section in ("all", "boards"):
        print_shooters(boards["shooters"], args.top)
        print_handlers(boards["handlers"], args.top)
        print_screeners(boards["screeners"], args.top)
        print_drivers(boards["drivers"], args.top)
    print("\n" + "=" * 78)
    print("Done. Data credit: SkillCorner Open Data (Basketball), Liga ACB 2025-2026.")
    print("=" * 78)
    return 0


if __name__ == "__main__":
    sys.exit(main())
