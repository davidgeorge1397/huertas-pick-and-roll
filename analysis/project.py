"""
PICK-AND-ROLL COVERAGE STUDY - MAIN ANALYSIS SCRIPT

WHAT THIS SCRIPT DOES
---------------------
It answers one question and prints a report about it. The question is:

    "Marcelinho Huertas is the best pick-and-roll player in the Spanish
     league. Can you stop him by changing how you defend the screen?"

The data says yes: his scoring is best when the defence goes under the
screen and collapses to below the peer average when the defence switches.
This script tests that against a stated decision rule, checks how general
the effect is, looks for a mechanism, and prices what it is worth to a coach.

SUBJECT  : Marcelinho Huertas (Lenovo Tenerife) - pick-and-roll ball handler
DATA     : SkillCorner Open Data - Basketball (Liga ACB 2025-2026)
           - season aggregates, 293 games (321 player-team rows in the shots
             table, 314 in the picks table)
           - Dynamic Events, 10 fully tracked games
           - raw broadcast tracking, 25 fps

HOW TO RUN IT
-------------
    cd c:/Integration/data_analyze_b
    python analysis/project.py

To save the output to a file instead of watching it scroll past:

    python analysis/project.py > my_report.txt

Use a new file name: ">" silently replaces an existing file, and
analysis/project_report.txt is the saved reference copy of this output.

Takes about 10 seconds. Most of that is reading the ten event files and one
compressed tracking file (about 154,000 frames of the deep-dive game).

WHAT YOU NEED
-------------
Python 3 and nothing else. No pandas, no numpy, no pip install. This was a
deliberate choice so the script still runs years from now on a bare machine.
Charts are rendered as ASCII so the report is reproducible anywhere.

WHAT IT READS  (read-only - this script never modifies the data)
-------------
  ../opendata-basketball/data/aggregates/*.csv     season totals per player
  ../opendata-basketball/data/matches.json         official final scores
  ../opendata-basketball/data/player_id_aliases.csv  duplicate player ids
  ../opendata-basketball/data/matches/<id>/*.json  per-game events + rosters
  ../opendata-basketball/data/matches/<id>/*.gz    per-frame player positions

WHAT IT WRITES
--------------
Nothing. It only prints to the screen. Redirect with ">" if you want a file.

HOW THE SCRIPT IS ORGANISED
---------------------------
Read it top to bottom - the functions are defined in the order they run.

  constants      the analysis thresholds (peer-group size, 0.15 PPP rule, ...)
  helpers        small tools (numbers, averages, percentiles, bars, loaders)
  STEP 1         state the question, the hypothesis and the decision rule
  STEP 2         check the data is trustworthy before using it
  STEP 3A        is this player actually unusual?
  STEP 3B        THE MAIN TEST - does coverage change his output?
  STEP 3C        why does it happen? (+ Wilson intervals on the score rates)
  STEP 3D        check it against the raw event and position data
  STEP 4         draw text charts
  STEP 5         conclusions and recommendations
  main()         calls all of the above in order

WANT TO ANALYSE A DIFFERENT PLAYER?
-----------------------------------
Change SUBJECT and SUBJECT_TEAM just below. Use the exact spelling of the
picks aggregate (acb_picksaggregates_20252026.csv); step 3A prints the 26
handlers with 250+ picks, and any other player with at least two coverages of
20+ picks also works. SUBJECT_TEAM picks the right row for a traded player.
Steps 1-3C use only the season aggregates. Steps 3D and 4.3 need event and
tracking data, which exists for 10 games only, so they skip themselves if the
player is not in those games. The wording of steps 4 and 5 was written for the
default subject; for anyone else the numbers are recomputed but a notice asks
you to re-read each sentence before using it.

IF YOU GET LOST
---------------
docs/CODE-EXPLAINED.md walks through this entire file in plain English,
assuming no Python knowledge. Start there.

DATA CREDIT
-----------
SkillCorner Open Data (Basketball), Liga ACB 2025-2026.
"""

# --- Toolkits that ship with Python. Nothing here needs installing. ---------
import csv              # reading the .csv spreadsheet files
import gzip             # opening the compressed position files
import json             # reading the .json event files
import math             # square roots (for correlation) and distances
import os               # finding files and folders on disk
from collections import defaultdict   # a dictionary that starts new keys at 0

# --- Where the data lives, resolved relative to this file -------------------
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..", "opendata-basketball", "data")
AGG = os.path.join(ROOT, "aggregates")
MATCHES = os.path.join(ROOT, "matches")
csv.field_size_limit(10**7)

PICKS_FILE = "acb_picksaggregates_20252026.csv"

# --- Who is studied ----------------------------------------------------------
SUBJECT = "Marcelinho Huertas"
SUBJECT_TEAM = "Lenovo Tenerife"
# The subject the narrative wording of steps 4 and 5 was written for. If SUBJECT
# is changed, those steps print a notice (numbers are recomputed regardless).
DEFAULT_SUBJECT = "Marcelinho Huertas"
SUBJECT_SHORT = SUBJECT.split()[-1]     # "Huertas" - used in sentences

# --- Analysis parameters (one place, so text and code can never disagree) ----
COVERAGES = ["over", "under", "switch", "ice", "blitz"]
PEER_MIN_PICKS = 250          # a handler needs this many direct picks to be a "peer"
MIN_COVERAGE_PICKS = 20       # a coverage needs this many picks to be called reliable
PEER_COVERAGE_MIN_PICKS = 30  # a peer needs this many picks vs the worst coverage in 3B.4
SPREAD_THRESHOLD = 0.15       # best-minus-worst PPP above which H0 is rejected
TRACKING_FPS = 25             # frames per second of the tracking files
MAX_STEP_FT = 2.0             # a bigger one-frame jump (>50 ft/s) is a tracking glitch
MIN_SPEED_SAMPLES = 5000      # detected-speed readings needed to rank a player in 3D.4

# Season coverage of the aggregates, as stated in opendata-basketball/README.md
# ("293 of the 327 games"). It is documentation, not something computed here.
SEASON_GAMES_INCLUDED = 293
SEASON_GAMES_TOTAL = 327

# --- Court geometry used by the ASCII shot chart (feet) ----------------------
# Origin is the centre of the court; the attacked hoop is on the negative-x
# side (data_dictionary/README.md, "coordinate system").
HALF_COURT_FT = 47.0          # centre line (x = 0) to the attacked baseline (x = -47)
HALF_WIDTH_FT = 25.0          # sideline to centre (y runs from -25 to +25)
HOOP_X_FT = -41.75            # hoop centre, 5.25 ft in front of the baseline


# --------------------------------------------------------------------------
# helpers
# --------------------------------------------------------------------------

def to_float(text_value):
    """Convert a CSV text value to a float. Returns None if it is blank or not a number.

    This exists because CSV cells are always plain text (even numbers), and
    some cells are legitimately empty (meaning "no data" rather than zero).
    Using this helper everywhere, instead of float() directly, means the
    rest of the script can safely write `to_float(row["col"]) or 0` without
    ever crashing on a blank cell."""
    try:
        return float(text_value)
    except (TypeError, ValueError):
        return None


def num(row, column):
    """to_float(row[column]) with None (blank or missing column) turned into 0.0."""
    return to_float(row.get(column)) or 0.0


def load_csv(file_name):
    """Load one aggregates CSV file by name and return it as a list of row dicts.

    Each row dict is keyed by column header (e.g. row["player_name"]).
    utf-8-sig strips a byte-order-mark some spreadsheet tools silently add
    to the very first column name, which would otherwise corrupt its key."""
    with open(os.path.join(AGG, file_name), encoding="utf-8-sig", newline="") as fh:
        return list(csv.DictReader(fh))


def real_rows(all_rows):
    """Drop the season-total rows of traded players to avoid double counting."""
    # Players who changed teams mid-season get an extra row with
    # team_name == "total" that just adds their two team rows together.
    # If we kept it, every total for that player would be counted twice.
    return [row for row in all_rows if row["team_name"] != "total"]


def print_section_banner(title):
    """Print a big section banner: the title between two lines of 78 '='."""
    print("\n" + "=" * 78)
    print(title)
    print("=" * 78)


def print_subsection_heading(title):
    """Print a smaller sub-heading, underlined with dashes."""
    print("\n" + title)
    print("-" * len(title))


def ascii_bar(value, max_value, width=34, fill_char="#"):
    """Return a text bar of fill_char characters scaled to value / max_value.

    value == max_value draws `width` characters and half of it draws half as
    many, so tables can show a simple bar chart without a plotting library.
    Returns an empty string when max_value is not positive."""
    if max_value <= 0:
        return ""
    return fill_char * max(0, int(round(width * value / max_value)))


def mean(numbers):
    """Plain average, ignoring any missing (None) values in the list.

    Returns None for an empty list - callers must check before printing."""
    numbers = [n for n in numbers if n is not None]
    return sum(numbers) / len(numbers) if numbers else None


def percentile(numbers, fraction):
    """Nearest-rank percentile of a list, ignoring None values.

    fraction=0.95 returns the value that about 95% of the data is at or
    below. Used to find a "typical top speed" without being thrown off by
    one freak outlier reading. Returns None for an empty list."""
    sorted_numbers = sorted(n for n in numbers if n is not None)
    if not sorted_numbers:
        return None
    return sorted_numbers[min(len(sorted_numbers) - 1, int(fraction * len(sorted_numbers)))]


def pearson_correlation(xs, ys):
    """Pearson correlation coefficient between two lists of numbers (-1 to +1).

    Pairs with a missing value are skipped. Used once, to check whether high
    volume and high efficiency tend to go together in the peer group.
    Returns None with fewer than 3 pairs or when either list is constant."""
    valid_pairs = [(x, y) for x, y in zip(xs, ys) if x is not None and y is not None]
    if len(valid_pairs) < 3:
        return None
    n = len(valid_pairs)
    mean_x = sum(x for x, _ in valid_pairs) / n
    mean_y = sum(y for _, y in valid_pairs) / n
    covariance = sum((x - mean_x) * (y - mean_y) for x, y in valid_pairs)
    std_x = math.sqrt(sum((x - mean_x) ** 2 for x, _ in valid_pairs))
    std_y = math.sqrt(sum((y - mean_y) ** 2 for _, y in valid_pairs))
    return covariance / (std_x * std_y) if std_x and std_y else None


def wilson_confidence_interval(successes, trials, z_score=1.96):
    """95% confidence interval for a proportion - keeps small samples honest."""
    # Example: 3 makes out of 5 shots looks identical to 300 out of 500 if you
    # only look at the raw percentage (60%), but the first is a much shakier
    # number. This formula returns a (low, high) range that is wide when the
    # sample is small and narrow when it is large, so we don't over-trust
    # small samples. Used in step 3C.5 for the score rates by coverage.
    if trials == 0:
        return (0.0, 0.0)
    observed_rate = successes / trials
    denominator = 1 + z_score * z_score / trials
    centre = (observed_rate + z_score * z_score / (2 * trials)) / denominator
    half_width = z_score * math.sqrt(
        observed_rate * (1 - observed_rate) / trials + z_score * z_score / (4 * trials * trials)
    ) / denominator
    return (max(0.0, centre - half_width), min(1.0, centre + half_width))


def points_per_pick_se(ppp, n_picks, n_total=None):
    """Rough standard error of a points-per-pick (PPP) estimate.

    Assumes the variance of the points scored on one pick is about p*(2-p),
    which is exact for a 0-or-2-points outcome and only approximate here
    (3-point makes push the true value up, free throws and passes down).
    With n_total given, returns the SE of (PPP over n_picks) - (PPP over all
    n_total picks), where the n_picks are a subset of the n_total."""
    if n_picks <= 0 or ppp <= 0:
        return float("nan")
    inverse_n = 1.0 / n_picks - (1.0 / n_total if n_total else 0.0)
    return math.sqrt(max(0.0, ppp * (2 - ppp) * inverse_n))


def ordinal(n):
    """1 -> '1st', 2 -> '2nd', 3 -> '3rd', 18 -> '18th'."""
    suffix = "th" if 10 <= n % 100 <= 20 else {1: "st", 2: "nd", 3: "rd"}.get(n % 10, "th")
    return "%d%s" % (n, suffix)


def possessive(name):
    """'Huertas' -> "Huertas'" and 'Perry' -> "Perry's"."""
    return name + ("'" if name.endswith("s") else "'s")


def fmt_pct(value, decimals=1):
    """Format a percentage (already x100) or 'n/a' when it is missing."""
    return "n/a" if value is None else "%.*f%%" % (decimals, value)


def coverage_rate(row, field, coverage):
    """Percent of the handler's picks against `coverage` that carry event `field`.

    Reads handler_<field>_vs_<coverage> / handler_picks_vs_<coverage>, e.g.
    field="shot_taken" gives the share of those picks on which he shot.
    Returns None when there are no picks against that coverage."""
    picks = num(row, "handler_picks_vs_%s" % coverage)
    if not picks:
        return None
    return 100 * num(row, "handler_%s_vs_%s" % (field, coverage)) / picks


def game_ids():
    """List the ids (folder names) of the 10 tracked games under data/matches/."""
    return sorted(entry for entry in os.listdir(MATCHES) if os.path.isdir(os.path.join(MATCHES, entry)))


def load_events(game_id):
    """Load the dynamic_events.json for one game (shots, picks, drives, etc)."""
    events_path = os.path.join(MATCHES, game_id, "%s_dynamic_events.json" % game_id)
    with open(events_path, encoding="utf-8") as fh:
        return json.load(fh)


def load_game_data(game_id):
    """Load the game_data.json for one game (team names, rosters, date)."""
    game_data_path = os.path.join(MATCHES, game_id, "%s_game_data.json" % game_id)
    with open(game_data_path, encoding="utf-8") as fh:
        return json.load(fh)


def official_scores():
    """Return {gameId (str): {teamId: official final score}} from data/matches.json.

    Used to check the scores rebuilt from events (step 2.3) and to size the
    typical winning margin (step 5.3). Returns {} if matches.json is absent."""
    path = os.path.join(ROOT, "matches.json")
    if not os.path.exists(path):
        return {}
    with open(path, encoding="utf-8") as fh:
        matches = json.load(fh)
    return {str(m["id"]): {m["home_team"]["id"]: m["home_score"],
                           m["away_team"]["id"]: m["away_score"]}
            for m in matches}


def alias_map():
    """Return {player_id: canonical_player_id} from player_id_aliases.csv.

    Nine players carry two player_id values across the season. The file lists
    every affected id (the canonical one maps to itself), so it has 18 rows for
    9 people. Columns are read by name; the second column is a player NAME.
    Returns {} if the file does not exist."""
    path = os.path.join(ROOT, "player_id_aliases.csv")
    mapping = {}
    if not os.path.exists(path):
        return mapping
    with open(path, encoding="utf-8-sig", newline="") as fh:
        for row in csv.DictReader(fh):
            mapping[row["player_id"]] = row["canonical_player_id"]
    return mapping


def subject_ids_by_game():
    """Return {gameId: playerId} for each tracked game whose roster has SUBJECT.

    The season CSVs identify players by name, the per-game event and tracking
    files by a numeric playerId. A person's id can differ from game to game
    (see alias_map), so the id is looked up game by game and never reused
    across games. Matching is on the roster's "firstName lastName" text."""
    ids = {}
    for game_id in game_ids():
        game_data = load_game_data(game_id)
        for team_side in ("homeTeam", "awayTeam"):
            for roster_entry in (game_data.get(team_side) or {}).get("players", []):
                full_name = ("%s %s" % (roster_entry.get("firstName", ""),
                                        roster_entry.get("lastName", ""))).strip()
                if full_name == SUBJECT:
                    ids[game_id] = roster_entry["playerId"]
    return ids


def main_screener(ids_by_game):
    """Find the teammate who set the most of the subject's direct picks.

    Scans the tracked games in ids_by_game ({gameId: playerId}, from
    subject_ids_by_game()), counts the screenerId of every direct pick he
    handled, and names it from the same game's roster (ids can differ between
    games, so counting is done by name). Returns (name, picks set by that
    screener, direct picks he handled, games scanned), or None if he handled
    no direct picks in the tracked games."""
    picks_by_screener = defaultdict(int)
    n_direct_picks = 0
    for game_id, player_id in sorted(ids_by_game.items()):
        game_data = load_game_data(game_id)
        roster_names = {}
        for team_side in ("homeTeam", "awayTeam"):
            for roster_entry in (game_data.get(team_side) or {}).get("players", []):
                roster_names[roster_entry["playerId"]] = ("%s %s" % (
                    roster_entry.get("firstName", ""), roster_entry.get("lastName", ""))).strip()
        for pick in load_events(game_id)["picks"]:
            if pick.get("ballhandlerId") != player_id or not pick.get("direct"):
                continue
            n_direct_picks += 1
            if pick.get("screenerId") is not None:
                name = roster_names.get(pick["screenerId"], "player %s" % pick["screenerId"])
                picks_by_screener[name] += 1
    if not picks_by_screener:
        return None
    top_name = max(sorted(picks_by_screener), key=lambda name: picks_by_screener[name])
    return top_name, picks_by_screener[top_name], n_direct_picks, len(ids_by_game)


def pick_deep_dive_game(ids_by_game):
    """Choose the tracked game used for the 3D deep dive and return (gameId, playerId).

    The game where the subject handled the most direct picks wins (ties go to
    the lowest game id). Returns (None, None) if the subject is in no game."""
    best = None
    for game_id, player_id in sorted(ids_by_game.items()):
        picks = load_events(game_id).get("picks", [])
        n_direct = sum(1 for pick in picks if pick.get("ballhandlerId") == player_id and pick.get("direct"))
        if best is None or n_direct > best[0]:
            best = (n_direct, game_id, player_id)
    return (best[1], best[2]) if best else (None, None)


def league_mean_defender_distance():
    """Mean closestDefDist (ft) over every shot in the 10 tracked games, or None."""
    distances = []
    for game_id in game_ids():
        for shot in load_events(game_id).get("shots", []):
            if shot.get("closestDefDist") is not None:
                distances.append(shot["closestDefDist"])
    return mean(distances)


def subject_row(rows):
    """Find the subject's own row in a season table (never the "total" row).

    SUBJECT_TEAM picks the right row for a player who changed teams. Stops
    with a readable message if the player or team name does not match."""
    candidates = [r for r in rows if r["player_name"] == SUBJECT and r["team_name"] != "total"]
    if not candidates:
        raise SystemExit("SUBJECT '%s' not found in the table. Use the exact spelling "
                         "of the 'player_name' column." % SUBJECT)
    if SUBJECT_TEAM:
        on_team = [r for r in candidates if r["team_name"] == SUBJECT_TEAM]
        if not on_team:
            raise SystemExit("SUBJECT '%s' has no row for team '%s'; teams found: %s" % (
                SUBJECT, SUBJECT_TEAM, ", ".join(sorted(r["team_name"] for r in candidates))))
        return on_team[0]
    return candidates[0]


def best_peer_mark(peer_group):
    """Highest PPP any peer handler posts against any one coverage (min 20 picks)."""
    marks = []
    for row in peer_group:
        for cov in COVERAGES:
            ppp = to_float(row.get("handler_points_per_pick_vs_%s" % cov))
            if ppp is not None and num(row, "handler_picks_vs_%s" % cov) >= MIN_COVERAGE_PICKS:
                marks.append(ppp)
    return max(marks) if marks else None


def narrative_notice():
    """Warn when SUBJECT is not the player the step 4-5 wording was written for."""
    if SUBJECT != DEFAULT_SUBJECT:
        print("NOTE: the wording below was written for %s (best coverage 'under', worst"
              % DEFAULT_SUBJECT)
        print("'switch'). Every number is recomputed for %s, but re-read each sentence" % SUBJECT)
        print("before using it - a direction word such as 'falls' or 'rises' may not apply.")
        print("")


# ==========================================================================
# STEP 1 - OBJECTIVE AND HYPOTHESIS
# ==========================================================================

def step1_objective():
    """Print the subject, business question, H1/H0 hypotheses, and the decision rule.

    The numbers in the "why this subject" paragraph are computed from the
    picks aggregate, so the text stays true if SUBJECT is changed."""
    print_section_banner("STEP 1 - OBJECTIVE AND HYPOTHESIS")

    all_pick_rows = real_rows(load_csv(PICKS_FILE))
    subject = subject_row(all_pick_rows)
    subject_picks = num(subject, "handler_total_picks")
    subject_ppp = num(subject, "handler_ppp")
    volume_rank = 1 + sum(1 for r in all_pick_rows if num(r, "handler_total_picks") > subject_picks)
    peer_ppp = [num(r, "handler_ppp") for r in all_pick_rows if num(r, "handler_total_picks") >= PEER_MIN_PICKS]
    ppp_rank = 1 + sum(1 for p in peer_ppp if p > subject_ppp)
    peer_avg = mean(peer_ppp) or 0.0
    if volume_rank == 1 and ppp_rank == 1:
        why_tail = ("Being best at both volume and\n"
                    "  efficiency is unusual, so it is worth asking whether the production is robust\n"
                    "  or whether it depends on opponents defending him a particular way.")
    else:
        why_tail = "It is worth asking whether this production depends on how opponents defend him."

    print("""
SUBJECT
  %s (%s), pick-and-roll ball handler,
  2025-2026 Liga ACB season.

WHY THIS SUBJECT
  Screening all %d player-team rows of the pick-and-roll table, %s handled
  %d direct picks as the ball handler (volume rank %d) at %.3f points per pick
  (rank %d of the %d handlers with at least %d picks). %s

BUSINESS / SPORTING QUESTION
  If you have to play against %s next week, how do you defend
  %s? And if you are %s, which coverage should you attack?

HYPOTHESIS (H1)
  %s production is SCHEME-DEPENDENT: his efficiency varies
  materially by the coverage the defence plays, and at least one common
  coverage suppresses him below the average efficiency of the peer group
  (the high-volume handlers of step 3A).

NULL HYPOTHESIS (H0)
  His efficiency is essentially flat across coverages - he is coverage-proof and
  there is no exploitable defensive answer.

HOW WE WILL DECIDE
  1. Compare his points-per-pick against each of the five coded coverages
     (over / under / switch / ice / blitz) with his own season baseline. Only
     coverages with at least %d picks are trusted.
  2. Benchmark him against the peer group of high-volume handlers so the
     comparison is relative, not absolute.
  3. Check whether the effect is a shot-making fluke or a decision/role change,
     by splitting shooting, passing, assists and turnovers per coverage.
  4. Verify the mechanism on raw 25 fps tracking data in a game we have
     positions for, so the conclusion is not purely aggregate-driven.

DECISION RULE (the one the code applies in step 3B.3)
  We reject H0 if the spread between his best and worst trusted coverage exceeds
  %.2f points per pick (about %.0f%% of the %.3f peer average). Nothing else
  enters the rule. The peer-group cross-check (3B.4) and the Wilson intervals
  (3C.5) are reported next to it to show how far the finding can be trusted: the
  best-minus-worst gap of noisy estimates is biased upwards, so a pass on the
  threshold alone is not proof.
""" % (SUBJECT, SUBJECT_TEAM,
       len(all_pick_rows), SUBJECT_SHORT, subject_picks, volume_rank, subject_ppp,
       ppp_rank, len(peer_ppp), PEER_MIN_PICKS, why_tail,
       SUBJECT_TEAM, SUBJECT_SHORT, SUBJECT_TEAM,
       possessive(SUBJECT_SHORT) + " pick-and-roll",
       MIN_COVERAGE_PICKS,
       SPREAD_THRESHOLD, 100 * SPREAD_THRESHOLD / peer_avg if peer_avg else 0.0, peer_avg))


# ==========================================================================
# STEP 2 - DATA COLLECTION, QUALITY AND PREPARATION
# ==========================================================================

def step2_data_audit():
    """Inventory the data sources and run the data-quality checks: duplicate
    ids, traded-player totals, grain, coverage sums and score reconciliation."""
    print_section_banner("STEP 2 - DATA COLLECTION, QUALITY AND PREPARATION")

    # Step 1: load the three season-aggregate spreadsheets this whole
    # report leans on. Nothing is filtered yet - these still include the
    # "total" roll-up rows for traded players, which get removed below.
    shot_rows = load_csv("acb_shotsaggregates_20252026.csv")
    pick_rows = load_csv(PICKS_FILE)
    drive_rows = load_csv("acb_drivesaggregates_20252026.csv")

    # Step 2: print a plain inventory table (file name, row count, column
    # count) so the reader knows the scale of the data before any numbers
    # are computed from it.
    print_subsection_heading("2.1 Sources inventory")

    print("SkillCorner Open Data - Basketball, Liga ACB 2025-2026 (public dataset).")
    print("%-34s %8s %8s %s" % ("file", "rows", "cols", "grain"))
    for file_name, rows in (("acb_shotsaggregates_20252026.csv", shot_rows),
                            (PICKS_FILE, pick_rows),
                            ("acb_drivesaggregates_20252026.csv", drive_rows)):
        print("%-34s %8d %8d %s" % (file_name, len(rows), len(rows[0]), "player-team-season"))
    all_game_ids = game_ids()
    first_events = load_events(all_game_ids[0])
    n_event_families = sum(1 for value in first_events.values() if isinstance(value, list))
    print("%-34s %8d %8s %s" % ("dynamic_events.json", len(all_game_ids),
                                "%d fam" % n_event_families, "per-game event bundle"))
    print("%-34s %8d %8s %s" % ("tracking_data.jsonl.gz", len(all_game_ids),
                                "%d fps" % TRACKING_FPS, "per-frame positions"))

    print_subsection_heading("2.2 Data quality checks performed")

    # (a) duplicate identity check - some players are logged under two
    # different playerIds. player_id_aliases.csv lists each affected id and
    # its canonical id (the canonical id maps to itself), so 18 rows mean 9
    # people. We also test whether merging them could change the peer group.
    pick_team_rows = real_rows(pick_rows)
    alias_to_canonical = alias_map()
    duplicate_ids = {dup for dup, canon in alias_to_canonical.items() if dup != canon}
    n_people_with_two_ids = len({alias_to_canonical[dup] for dup in duplicate_ids})
    merged_picks = defaultdict(float)
    raw_peer_keys = set()
    for row in pick_team_rows:
        key = (alias_to_canonical.get(row["player_id"], row["player_id"]), row["team_id"])
        merged_picks[key] += num(row, "handler_total_picks")
        if num(row, "handler_total_picks") >= PEER_MIN_PICKS:
            raw_peer_keys.add(key)
    merged_peer_keys = {key for key, total in merged_picks.items() if total >= PEER_MIN_PICKS}
    peer_effect = "does not change" if raw_peer_keys == merged_peer_keys else "CHANGES"
    print("(a) Duplicate player ids .......... %d people carry two ids (%d rows in"
          % (n_people_with_two_ids, len(alias_to_canonical)))
    print("                                    player_id_aliases.csv); merging them")
    print("                                    %s the %d-handler peer group"
          % (peer_effect, len(merged_peer_keys)))

    # (b) traded-player double counting - count how many "total" rows exist
    # so the reader can see exactly how many rows we are deliberately dropping.
    total_rows = [row for row in pick_rows if row["team_name"] == "total"]
    print("(b) Traded-player 'total' rows ..... %d found and EXCLUDED from all sums" % len(total_rows))

    # (c) grain check - confirm each (player, team) pair appears only once.
    # If a pair showed up twice, summing the table would silently double it.
    seen_player_team_keys = set()
    n_duplicate_keys = 0
    for row in pick_team_rows:
        player_team_key = (row["player_id"], row["team_id"])
        if player_team_key in seen_player_team_keys:
            n_duplicate_keys += 1
        seen_player_team_keys.add(player_team_key)
    print("(c) Grain uniqueness .............. %d rows, %d unique player-team keys, %d duplicates"
          % (len(pick_team_rows), len(seen_player_team_keys), n_duplicate_keys))

    # (d) coverage completeness - add up the five coverage-specific pick
    # counts and compare to the stated total. If they don't match closely,
    # the coverage breakdown later in the script would be misleading.
    coverage_pick_columns = ["handler_picks_vs_%s" % cov for cov in COVERAGES]
    total_picks_stated = sum(num(row, "handler_total_picks") for row in pick_team_rows)
    total_picks_summed_by_coverage = sum(
        sum(num(row, col) for col in coverage_pick_columns) for row in pick_team_rows)
    print("(d) Coverage split integrity ...... %d total picks vs %d summed across"
          % (total_picks_stated, total_picks_summed_by_coverage))
    print("                                    coverages (%.2f%% accounted)"
          % (100 * total_picks_summed_by_coverage / total_picks_stated if total_picks_stated else 0))

    # (e) ground-truth validation: for each of the 10 tracked games, add up
    # every made shot (2 or 3 points) and made free throw to rebuild the
    # final score independently of any pre-computed score field, then compare
    # it with the official score in data/matches.json.
    print_subsection_heading("2.3 Ground-truth validation - can we trust the event layer?")
    print("Rebuilding every final score from tracking-derived shots + free throws")
    print("(the dataset's KNOWN_ISSUES.md warns against using chances.ptsScored)")
    print("and comparing it with the official score in data/matches.json.")
    official = official_scores()
    print("%-9s  %-46s %s" % ("gameId", "score rebuilt from events", "vs official"))
    n_games_reconciled_ok = 0
    for game_id in all_game_ids:
        events = load_events(game_id)
        game_data = load_game_data(game_id)
        team_name_by_id = {game_data[side]["teamId"]: game_data[side]["teamName"] for side in ("homeTeam", "awayTeam")}
        score_by_team = defaultdict(int)
        for shot in events["shots"]:
            if shot.get("outcome"):                       # outcome == shot went in
                score_by_team[shot["offTeamId"]] += 3 if shot.get("three") else 2
        for free_throw in events["free_throws"]:
            if free_throw.get("outcome"):
                score_by_team[free_throw["offTeamId"]] += 1
        score_text = " / ".join("%s %d" % (team_name_by_id.get(team_id, team_id), pts)
                                for team_id, pts in sorted(score_by_team.items()))
        expected_score = official.get(game_id)
        if expected_score is None:
            verdict = "n/a"
        elif dict(score_by_team) == expected_score:
            verdict = "OK"
            n_games_reconciled_ok += 1
        else:
            verdict = "DIFF"
        print("%-9s  %-46s %s" % (game_id, score_text[:46], verdict))
    if official:
        print("\n%d of %d games rebuild the official final score exactly."
              % (n_games_reconciled_ok, len(all_game_ids)))
    else:
        print("\nmatches.json not found - official scores could not be compared.")

    print_subsection_heading("2.4 Preparation rules applied throughout this project")
    print("  - Exclude team_name == 'total' rows (traded players) from every aggregation.")
    print("  - Use points per pick / points per shot, never raw FG%, so 2s and 3s compare.")
    print("  - Pick aggregates count DIRECT picks only, per the data dictionary.")
    print("  - Minimum-volume gates: >= %d picks for the peer group, >= %d picks for a coverage."
          % (PEER_MIN_PICKS, MIN_COVERAGE_PICKS))
    print("  - Wilson 95% intervals on the screen-score rates by coverage (3C.5).")
    print("  - Tracking read as a stream; speeds use directly detected positions only")
    print("    (isDetected == 1), distances use every tracked frame with a jump guard.")


# ==========================================================================
# STEP 3 - ANALYSIS
# ==========================================================================

def step3a_context():
    """Where does the subject sit in the league? Establishes he is worth studying.

    Returns (subject_row, peer_group, peer_avg_ppp): the subject's row in the
    picks aggregate, the rows of every handler with PEER_MIN_PICKS+ picks
    (biggest first) and the simple average of their points per pick."""
    print_section_banner("STEP 3A - LEAGUE CONTEXT: IS THE SUBJECT ACTUALLY SPECIAL?")

    # Step 1: load the season picks table, keep only handlers with 250+
    # direct picks (the "peer group" used for every comparison in this
    # report), and sort them by volume, biggest first.
    all_pick_rows = real_rows(load_csv(PICKS_FILE))
    peer_group = [row for row in all_pick_rows if num(row, "handler_total_picks") >= PEER_MIN_PICKS]
    peer_group.sort(key=lambda row: -num(row, "handler_total_picks"))
    if not peer_group:
        raise SystemExit("No handler has %d+ direct picks - nothing to compare against." % PEER_MIN_PICKS)
    subject = subject_row(all_pick_rows)

    # Step 2: print the whole peer group as a table with a bar chart of
    # pick volume, marking our subject's row so he's easy to spot.
    max_picks_in_peer_group = max(num(row, "handler_total_picks") for row in peer_group)
    print_subsection_heading("3A.1 Pick-and-roll usage - handlers with %d+ direct picks (n=%d)"
                             % (PEER_MIN_PICKS, len(peer_group)))

    print("%-24s %-22s %6s %7s  %s" % ("handler", "team", "picks", "PPP", "volume"))
    for row in peer_group:
        subject_marker = " <<<" if row is subject else ""
        print("%-24s %-22s %6.0f %7.3f  %s%s" % (
            row["player_name"][:24], row["team_name"][:22], num(row, "handler_total_picks"),
            num(row, "handler_ppp"),
            ascii_bar(num(row, "handler_total_picks"), max_picks_in_peer_group, 26), subject_marker))
    if subject not in peer_group:
        print("(%s has only %.0f direct picks, so he is not in this peer group.)"
              % (SUBJECT, num(subject, "handler_total_picks")))

    peer_ppp_values = [num(row, "handler_ppp") for row in peer_group]
    peer_avg_ppp = mean(peer_ppp_values)
    subject_ppp = num(subject, "handler_ppp")
    subject_rank = 1 + sum(1 for ppp in peer_ppp_values if ppp > subject_ppp)
    print_subsection_heading("3A.2 Efficiency within that peer group")
    print("peer group average PPP ........ %.3f" % peer_avg_ppp)
    print("peer group best / worst ....... %.3f / %.3f" % (max(peer_ppp_values), min(peer_ppp_values)))
    print("%s ............ %.3f  -> rank %d of %d" % (SUBJECT[:20], subject_ppp, subject_rank, len(peer_group)))
    print("advantage over peer average ... %+.3f PPP (%+.1f%%)" % (
        subject_ppp - peer_avg_ppp, 100 * (subject_ppp / peer_avg_ppp - 1)))
    correlation = pearson_correlation([num(row, "handler_total_picks") for row in peer_group], peer_ppp_values)
    if correlation is None:
        print("\nVolume x efficiency correlation in the peer group: not enough data")
    else:
        print("\nVolume x efficiency correlation in the peer group: r = %.3f" % correlation)
        volume_rank = 1 + sum(1 for row in peer_group
                              if num(row, "handler_total_picks") > num(subject, "handler_total_picks"))
        if volume_rank == 1 and subject_rank == 1:
            print("Interpretation: usage and efficiency are only moderately related, so being")
            print("both the highest-volume AND the most efficient handler is unusual,")
            print("not an artefact of the peer-group cut.")
        else:
            print("Interpretation: volume rank %d, efficiency rank %d - he does not lead both lists."
                  % (volume_rank, subject_rank))
    return subject, peer_group, peer_avg_ppp


def step3b_coverage(subject, peer_group, peer_avg_ppp):
    """The core test of the hypothesis: does the subject's pick-and-roll
    efficiency actually change depending on how the defense covers the
    screen?

    Parameters:
      subject        - the subject's own row from the picks aggregate CSV
                        (as returned by step3a_context()).
      peer_group      - list of rows for every handler with >=250 season
                        picks, used in 3B.4 as a cross-check that any
                        effect found for the subject also shows up (or
                        doesn't) league-wide.
      peer_avg_ppp    - the peer group's average points-per-pick, used as
                        a benchmark to say whether a given coverage drops
                        him below "average handler" territory.

    What it does, step by step:
      3B.1 - prints how often opponents actually chose each of the 5
             coded coverages (over/under/switch/ice/blitz) against him
             this season, as a simple count + % share + ASCII bar.
      3B.2 - for coverages with >=20 picks behind them (a minimum-sample
             reliability gate - smaller samples are dropped as noise),
             prints his points-per-pick (PPP) against each one, and the
             delta versus his own season-long baseline PPP.
      3B.3 - the actual hypothesis test: finds his best and worst
             reliable coverage, computes the PPP spread between them, and
             compares that spread against the SPREAD_THRESHOLD decision
             rule from step1_objective(). If the spread exceeds the
             threshold, H0 ("he is coverage-proof") is rejected, and if
             his worst coverage also drops him below the peer average,
             that is reported too. An approximate standard error of the
             spread is printed next to it.
      3B.4 - a skepticism check: is the "worst coverage" effect something
             real and specific to the subject, or just normal small-sample
             noise that would show up for anyone? Computes the SAME
             (coverage PPP - season PPP) delta for every peer in
             peer_group with >=30 picks against that same worst coverage,
             then reports how many of them are also hurt by it, the mean
             and standard deviation of that delta across the peer group,
             and where the subject's own delta ranks (and its z-score)
             within that distribution. The sampling noise of those deltas
             is estimated too, because it limits how far the z-score can
             be trusted.

    Returns a dict of findings that later steps reuse, so they never
    recompute (or re-type) the numbers:
      worst / best          coverage names
      reliable_ppp / picks  {coverage: PPP} (reliable ones) and {coverage: picks}
      spread, h0_rejected   best-minus-worst PPP and the decision
      peer_n, peer_n_hurt, peer_mean_delta, peer_std_delta   3B.4 summary
      subject_delta, subject_z, subject_rank                   3B.4 subject
    """
    print_section_banner("STEP 3B - HYPOTHESIS TEST: IS THE PRODUCTION SCHEME-DEPENDENT?")

    # Pull his pick count and points-per-pick for each of the 5 coverages.
    picks_by_coverage = {cov: num(subject, "handler_picks_vs_%s" % cov) for cov in COVERAGES}
    ppp_by_coverage = {cov: to_float(subject["handler_points_per_pick_vs_%s" % cov]) for cov in COVERAGES}
    total_picks = sum(picks_by_coverage.values())
    if not total_picks:
        raise SystemExit("%s has no direct picks against any coded coverage." % SUBJECT)

    print_subsection_heading("3B.1 %s - how opponents chose to defend him (%d direct picks)" % (SUBJECT, total_picks))
    max_picks_any_coverage = max(picks_by_coverage.values())
    print("%-8s %7s %7s  %s" % ("coverage", "picks", "share", "frequency"))
    for cov in COVERAGES:
        print("%-8s %7.0f %6.1f%%  %s" % (
            cov, picks_by_coverage[cov], 100 * picks_by_coverage[cov] / total_picks,
            ascii_bar(picks_by_coverage[cov], max_picks_any_coverage, 30)))

    print_subsection_heading("3B.2 His efficiency against each coverage (points per pick)")
    season_baseline_ppp = num(subject, "handler_ppp")
    # Only trust a coverage's PPP if it has at least MIN_COVERAGE_PICKS picks behind it.
    reliable_ppp_by_coverage = {cov: ppp for cov, ppp in ppp_by_coverage.items()
                                if ppp is not None and picks_by_coverage[cov] >= MIN_COVERAGE_PICKS}
    if len(reliable_ppp_by_coverage) < 2:
        raise SystemExit("%s needs at least two coverages with %d+ picks for this test; found %d."
                         % (SUBJECT, MIN_COVERAGE_PICKS, len(reliable_ppp_by_coverage)))
    max_reliable_ppp = max(reliable_ppp_by_coverage.values())
    print("%-8s %7s %8s %9s  %s" % ("coverage", "picks", "PPP", "vs base", "efficiency"))
    for cov in sorted(reliable_ppp_by_coverage, key=lambda c: -reliable_ppp_by_coverage[c]):
        print("%-8s %7.0f %8.3f %+9.3f  %s" % (
            cov, picks_by_coverage[cov], reliable_ppp_by_coverage[cov],
            reliable_ppp_by_coverage[cov] - season_baseline_ppp,
            ascii_bar(reliable_ppp_by_coverage[cov], max_reliable_ppp, 30)))
    suppressed = ["%s n=%.0f" % (cov, picks_by_coverage[cov]) for cov in COVERAGES
                  if cov not in reliable_ppp_by_coverage]
    if suppressed:
        print("\n(coverages under %d picks suppressed as unreliable: %s)" % (
            MIN_COVERAGE_PICKS, ", ".join(suppressed)))

    best_coverage = max(reliable_ppp_by_coverage, key=lambda c: reliable_ppp_by_coverage[c])
    worst_coverage = min(reliable_ppp_by_coverage, key=lambda c: reliable_ppp_by_coverage[c])
    ppp_spread = reliable_ppp_by_coverage[best_coverage] - reliable_ppp_by_coverage[worst_coverage]
    spread_se = math.sqrt(
        points_per_pick_se(reliable_ppp_by_coverage[best_coverage], picks_by_coverage[best_coverage]) ** 2
        + points_per_pick_se(reliable_ppp_by_coverage[worst_coverage], picks_by_coverage[worst_coverage]) ** 2)
    h0_rejected = ppp_spread > SPREAD_THRESHOLD
    print_subsection_heading("3B.3 Verdict on the hypothesis")
    print("best coverage for him ......... %-7s %.3f PPP (n=%.0f)" % (
        best_coverage, reliable_ppp_by_coverage[best_coverage], picks_by_coverage[best_coverage]))
    print("worst coverage for him ........ %-7s %.3f PPP (n=%.0f)" % (
        worst_coverage, reliable_ppp_by_coverage[worst_coverage], picks_by_coverage[worst_coverage]))
    print("SPREAD ........................ %.3f PPP" % ppp_spread)
    print("decision threshold ............ %.3f PPP" % SPREAD_THRESHOLD)
    print("approx. standard error ........ %.3f PPP  (spread / SE = %.1f; assumes the variance" % (
        spread_se, ppp_spread / spread_se if spread_se else float("nan")))
    print("                                of one pick's points is about p*(2-p))")
    print("peer group average ............ %.3f PPP" % peer_avg_ppp)
    print("")
    if h0_rejected:
        print("=> H0 REJECTED. The spread of %.3f exceeds the %.3f threshold." % (ppp_spread, SPREAD_THRESHOLD))
        print("   %s is materially scheme-dependent: defending him with '%s'" % (SUBJECT, worst_coverage))
        print("   costs him %.3f points per pick versus '%s'." % (ppp_spread, best_coverage))
        if reliable_ppp_by_coverage[worst_coverage] < peer_avg_ppp:
            print("   Against '%s' he drops to %.3f, BELOW the %.3f peer average -" % (
                worst_coverage, reliable_ppp_by_coverage[worst_coverage], peer_avg_ppp))
            print("   i.e. the league's best handler becomes a below-average one.")
    else:
        print("=> H0 retained: the spread of %.3f does not exceed %.3f, so he is effectively coverage-proof."
              % (ppp_spread, SPREAD_THRESHOLD))

    print_subsection_heading("3B.4 Is the effect real or a small-sample illusion? Peer-group cross-check")
    print("If '%s' coverage genuinely suppresses handlers, the whole peer group" % worst_coverage)
    print("should show the same direction - not just our subject.")
    peer_rows_and_deltas = []     # (row, delta) for every peer with enough picks vs the worst coverage
    print("%-24s %7s %8s %8s %9s" % ("handler", "n_" + worst_coverage, worst_coverage, "overall", "delta"))
    for row in peer_group:
        picks_vs_worst = num(row, "handler_picks_vs_%s" % worst_coverage)
        ppp_vs_worst = to_float(row.get("handler_points_per_pick_vs_%s" % worst_coverage))
        ppp_overall = to_float(row.get("handler_ppp"))
        if picks_vs_worst >= PEER_COVERAGE_MIN_PICKS and ppp_vs_worst is not None and ppp_overall:
            peer_rows_and_deltas.append((row, ppp_vs_worst - ppp_overall))
            subject_marker = " <<<" if row is subject else ""
            print("%-24s %7.0f %8.3f %8.3f %+9.3f%s" % (
                row["player_name"][:24], picks_vs_worst, ppp_vs_worst, ppp_overall,
                ppp_vs_worst - ppp_overall, subject_marker))
    peer_deltas = [delta for _, delta in peer_rows_and_deltas]
    n_peers = len(peer_deltas)
    n_handlers_hurt = sum(1 for delta in peer_deltas if delta < 0)
    mean_delta = mean(peer_deltas)
    std_delta = (math.sqrt(sum((delta - mean_delta) ** 2 for delta in peer_deltas) / (n_peers - 1))
                 if n_peers > 1 else float("nan"))
    subject_delta = reliable_ppp_by_coverage[worst_coverage] - season_baseline_ppp
    subject_z_score = (subject_delta - mean_delta) / std_delta if std_delta else float("nan")
    # rank among the OTHER qualifying peers (1 = most hurt); the subject's own row is not counted
    others_deltas = [delta for row, delta in peer_rows_and_deltas if row is not subject]
    subject_delta_rank = 1 + sum(1 for delta in others_deltas if delta < subject_delta)
    print("\n%d of %d qualifying handlers are WORSE against '%s' than their own baseline." % (
        n_handlers_hurt, n_peers, worst_coverage))
    print("peer-group mean effect ........ %+.3f PPP (std dev %.3f)" % (mean_delta, std_delta))
    print("%s ............ %+.3f PPP  -> z = %+.2f, rank %d of %d (1 = most hurt)" % (
        SUBJECT[:20], subject_delta, subject_z_score, subject_delta_rank, n_peers))
    # Sampling noise of each handler's delta: the SE of (PPP vs the coverage) - (PPP overall).
    typical_se = mean([points_per_pick_se(num(row, "handler_ppp"), num(row, "handler_picks_vs_%s" % worst_coverage),
                                          num(row, "handler_total_picks"))
                       for row, _ in peer_rows_and_deltas])
    subject_se = points_per_pick_se(season_baseline_ppp, picks_by_coverage[worst_coverage],
                                    num(subject, "handler_total_picks"))
    # the handlers who do BETTER against this coverage than their own baseline (biggest first)
    gainers = sorted(((delta, row["player_name"]) for row, delta in peer_rows_and_deltas
                      if row is not subject and delta > 0), reverse=True)[:2]
    print("")
    print("HONEST READING OF THIS TABLE:")
    print("  The league-wide '%s' effect is SMALL (%+.3f PPP on average) and only" % (worst_coverage, mean_delta))
    print("  %d of %d handlers are hurt by it - so '%s everything' is NOT a general" % (
        n_handlers_hurt, n_peers, worst_coverage))
    print("  answer to ACB pick-and-roll.")
    if gainers:
        print("  Some handlers (%s)" % ", ".join("%s %+.3f" % (name, delta) for delta, name in gainers))
        print("  actually do better against it than their own baseline.")
    if subject_z_score <= -1.5 and subject_delta_rank <= 3:
        print("  What makes the finding interesting is that our subject is an EXTREME case:")
        print("  at %+.3f he is %.2f standard deviations below the peer mean and the" % (
            subject_delta, abs(subject_z_score)))
        print("  %s-most-punished handler of %d. If real, that makes it actionable as a" % (
            ordinal(subject_delta_rank), n_peers))
        print("  scouting instruction rather than a league-wide truism.")
    else:
        print("  At %+.3f he sits %.2f standard deviations from the peer mean (rank %d of %d)," % (
            subject_delta, abs(subject_z_score), subject_delta_rank, n_peers))
        print("  which is not an extreme case among his peers.")
    print("  Noise warning: at these sample sizes one handler's delta carries a standard")
    print("  error of roughly %.2f PPP (his own: %.2f), the same order as the %.2f spread" % (
        typical_se, subject_se, std_delta))
    print("  across handlers. So part of the spread is sampling noise and the z-score above")
    print("  overstates how unusual he is. ml_analysis/ml_project.py (Model 2) shows what")
    print("  a shrinkage estimate does to his number.")
    print("  Caveat: n=%.0f picks vs %s is a moderate sample. The direction is solid;" % (
        picks_by_coverage[worst_coverage], worst_coverage))
    print("  the exact magnitude should be re-checked as more season data arrives.")
    return {
        "worst": worst_coverage, "best": best_coverage,
        "reliable_ppp": reliable_ppp_by_coverage, "picks": picks_by_coverage,
        "spread": ppp_spread, "h0_rejected": h0_rejected,
        "peer_n": n_peers, "peer_n_hurt": n_handlers_hurt,
        "peer_mean_delta": mean_delta, "peer_std_delta": std_delta,
        "subject_delta": subject_delta, "subject_z": subject_z_score, "subject_rank": subject_delta_rank,
    }


def step3c_mechanism(subject, worst_coverage, best_coverage):
    """Why does the coverage hurt him? Shooting vs decision-making.

    Takes the worst/best coverages identified by step3b_coverage() and
    digs into WHY the worst one suppresses the subject's production, by
    printing five independent breakdowns (each restricted to coverages
    with >=20 picks, the same reliability gate used throughout). The worst
    and best coverage are tagged "<- worst" / "<- best" in the tables.

      3C.1 - role split: for each coverage, what % of his picks end with
             him shooting, passing, assisting, turning it over, or
             scoring. Shows whether a coverage changes WHAT he does with
             the ball, not just how well it goes.
      3C.2 - shot profile: his 2pt/3pt attempt rate and field-goal % by
             coverage, to see if a coverage pushes him into worse shots
             (e.g. more 3s) or just makes his normal shots go in less.
      3C.3 - passing quality: assist rate, assists specifically to the
             screener, and "assist opportunity" rate (chances created
             whether or not they were converted), to separate "he stopped
             creating" from "his same creation stopped being finished".
      3C.4 - screen location: compares his PPP and score rate depending
             on WHERE the screen was set (middle / wing / step-up), since
             location is a second lever independent of coverage type.
      3C.5 - Wilson 95% confidence intervals on the score rate by coverage:
             is the gap in 3C.1's score% bigger than small-sample noise?

    Returns nothing - this function's whole output is the printed report
    used by step5_conclusions() to build its causal narrative.
    """

    print_section_banner("STEP 3C - MECHANISM: WHY DOES '%s' WORK ON HIM?" % worst_coverage.upper())

    def tag(cov):
        """Marker text appended to a table row: '<- worst', '<- best' or nothing."""
        return "  <- worst" if cov == worst_coverage else ("  <- best" if cov == best_coverage else "")

    reliable = [cov for cov in COVERAGES if num(subject, "handler_picks_vs_%s" % cov) >= MIN_COVERAGE_PICKS]

    print_subsection_heading("3C.1 Role split - what he does with the ball, by coverage")
    print("%-8s %7s %8s %8s %8s %8s %8s" % (
        "coverage", "picks", "shoot%", "pass%", "assist%", "TO%", "score%"))
    for cov in reliable:
        n_picks = num(subject, "handler_picks_vs_%s" % cov)
        print("%-8s %7.0f %7.1f%% %7.1f%% %7.1f%% %7.1f%% %7.1f%%%s" % (
            cov, n_picks, coverage_rate(subject, "shot_taken", cov), coverage_rate(subject, "pass", cov),
            coverage_rate(subject, "assist", cov), coverage_rate(subject, "turnover", cov),
            coverage_rate(subject, "score", cov), tag(cov)))

    print_subsection_heading("3C.2 Shot profile and conversion, by coverage")
    print("%-8s %9s %9s %8s %8s" % ("coverage", "2pt rate", "3pt rate", "FG2%", "FG3%"))
    for cov in reliable:
        two_pt_rate = to_float(subject.get("handler_shot_rate_2pt_vs_%s" % cov))
        three_pt_rate = to_float(subject.get("handler_shot_rate_3pt_vs_%s" % cov))
        fg2_pct = to_float(subject.get("handler_fg2_pct_vs_%s" % cov))
        fg3_pct = to_float(subject.get("handler_fg3_pct_vs_%s" % cov))
        print("%-8s %8s%% %8s%% %8s %8s%s" % (
            cov,
            ("%.1f" % (100 * two_pt_rate)) if two_pt_rate is not None else "  n/a",
            ("%.1f" % (100 * three_pt_rate)) if three_pt_rate is not None else "  n/a",
            ("%.1f%%" % (100 * fg2_pct)) if fg2_pct is not None else "n/a",
            ("%.1f%%" % (100 * fg3_pct)) if fg3_pct is not None else "n/a", tag(cov)))

    print_subsection_heading("3C.3 Passing quality - does the coverage break the playmaking?")
    print("%-8s %7s %10s %12s %12s" % ("coverage", "picks", "assist%", "to screener%", "assist opp%"))
    for cov in reliable:
        n_picks = num(subject, "handler_picks_vs_%s" % cov)
        print("%-8s %7.0f %9.1f%% %11.1f%% %11.1f%%" % (
            cov, n_picks, coverage_rate(subject, "assist", cov),
            coverage_rate(subject, "assist_to_screener", cov),
            coverage_rate(subject, "assist_opportunity", cov)))

    print_subsection_heading("3C.4 Where the screen is set matters too")
    print("%-10s %8s %9s %9s" % ("location", "picks", "PPP", "score rate"))
    for location in ("middle", "wing", "stepUp"):
        n_picks = num(subject, "handler_picks_at_%s" % location)
        ppp_at_location = to_float(subject.get("handler_ppp_at_%s" % location))
        score_rate_at_location = to_float(subject.get("handler_score_rate_at_%s" % location))
        if n_picks >= MIN_COVERAGE_PICKS and ppp_at_location is not None:
            print("%-10s %8.0f %9.3f %8s" % (
                location, n_picks, ppp_at_location,
                ("%.1f%%" % (100 * score_rate_at_location)) if score_rate_at_location is not None else "n/a"))

    print_subsection_heading("3C.5 Is the gap noise? Wilson 95% confidence intervals on the score rate")
    print("%-8s %7s %9s %18s" % ("coverage", "picks", "score%", "95% interval"))
    intervals = {}
    for cov in reliable:
        n_picks = num(subject, "handler_picks_vs_%s" % cov)
        low, high = wilson_confidence_interval(num(subject, "handler_score_vs_%s" % cov), n_picks)
        intervals[cov] = (low, high)
        print("%-8s %7.0f %8.1f%% %8.1f%% to %5.1f%%%s" % (
            cov, n_picks, coverage_rate(subject, "score", cov), 100 * low, 100 * high, tag(cov)))
    other_lows = [low for cov, (low, _) in intervals.items() if cov != worst_coverage]
    if worst_coverage in intervals and other_lows:
        if intervals[worst_coverage][1] < min(other_lows):
            print("The interval for '%s' lies entirely below all the others: the gap in how often" % worst_coverage)
            print("he scores is not a small-sample illusion.")
        else:
            print("The interval for '%s' overlaps at least one other coverage: part of the gap in" % worst_coverage)
            print("how often he scores could be small-sample noise.")


# ==========================================================================
# STEP 3D - EVENT + TRACKING VERIFICATION ON A SINGLE GAME
# ==========================================================================

def step3d_tracking(worst_coverage):
    """Check the aggregate finding against raw per-game events and 25fps
    tracking data for one tracked game, as a sanity check that the
    season-aggregate conclusion from step3b_coverage() is not purely a
    statistical artefact of the aggregation.

    The game is chosen by pick_deep_dive_game(): the tracked game where the
    subject handled the most direct picks. The subject's playerId is looked up
    for THAT game (ids can differ between games).

    Parameter:
      worst_coverage - the coverage type identified as worst for the
                        subject by step3b_coverage(), used only to label
                        the interpretation text.

    What it does, step by step (skips entirely, printing a short notice,
    if the subject is not found in any of the 10 tracked games' rosters):
      3D.1 - lists every direct pick he handled in the game, with the
             coverage, screen location, and outcome tags, so a reader can
             manually audit individual plays rather than trust aggregate
             math alone.
      3D.2 - a tiny single-game coverage summary: per coverage, how many
             picks carry an FGM or TO outcome tag. The tags describe the
             rest of the chance, so several picks can share one basket; the
             number of distinct chances behind the FGM tags is printed too.
             Labelled "mechanism, not proof" because one game's sample is
             far too small to draw a statistical conclusion from.
      3D.3 - every shot he took in this game with the TRACKING-measured
             defender distance at release, against the league-wide mean
             of the same measure over all 10 games.
      3D.4 - streams the raw 25fps tracking file (gzip, one JSON frame
             per line) for this game to measure his physical movement:
             frames tracked, distance covered (jumps of 2 ft or more in one
             frame are ignored as glitches, and the chain restarts after any
             frame where he is missing), mean/p95/top speed (directly
             detected positions only, since extrapolated ones are less
             trustworthy for a physical metric), and where his p95 speed
             ranks among every other substantially tracked player in the
             same game. One game is thin evidence, so the result is read as
             "consistent with", not as proof.

    Returns a dict {game_id, rank, n_players, percentile, p95} with his speed
    ranking, or None if the step was skipped. step5_conclusions() quotes it.
    """

    print_section_banner("STEP 3D - VERIFICATION ON RAW EVENTS AND 25 FPS TRACKING")

    ids_by_game = subject_ids_by_game()
    game_id, subject_id = pick_deep_dive_game(ids_by_game)
    if subject_id is None:
        print("Subject does not appear in the 10 published games - step skipped.")
        return None
    events = load_events(game_id)
    game_data = load_game_data(game_id)
    print("Game %s: %s vs %s (%s)" % (game_id, game_data["homeTeam"]["teamName"],
                                      game_data["awayTeam"]["teamName"], game_data["date"][:10]))
    print("Subject playerId = %d. This lets us audit the aggregate claim against raw events." % subject_id)

    print_subsection_heading("3D.1 Every pick he handled in this game, with coverage and outcome")
    picks_as_handler = [pick for pick in events["picks"] if pick.get("ballhandlerId") == subject_id]
    direct_picks = [pick for pick in picks_as_handler if pick.get("direct")]
    print("picks involving him as handler: %d (direct: %d)" % (len(picks_as_handler), len(direct_picks)))
    print("%-4s %-7s %-9s %-9s %-10s %s" % ("prd", "clock", "coverage", "location", "region", "outcomes"))
    for pick in direct_picks:
        print("%-4s %-7.1f %-9s %-9s %-10s %s" % (
            pick.get("period"), pick.get("gameClock") or 0, pick.get("bhrDefType"),
            pick.get("locationType"), (pick.get("region") or "")[:10],
            ",".join(pick.get("bhrOutcomes") or []) or "-"))

    picks_by_coverage_this_game = defaultdict(list)
    for pick in direct_picks:
        picks_by_coverage_this_game[pick.get("bhrDefType") or "unknown"].append(pick)
    print_subsection_heading("3D.2 Single-game coverage summary (tiny sample - mechanism, not proof)")
    print("%-9s %7s %11s %10s" % ("coverage", "picks", "tagged FGM", "tagged TO"))
    for cov, picks_in_cov in sorted(picks_by_coverage_this_game.items(), key=lambda kv: -len(kv[1])):
        n_tagged_fgm = sum(1 for pick in picks_in_cov if "FGM" in (pick.get("bhrOutcomes") or []))
        n_tagged_to = sum(1 for pick in picks_in_cov if "TO" in (pick.get("bhrOutcomes") or []))
        print("%-9s %7d %11d %10d" % (cov, len(picks_in_cov), n_tagged_fgm, n_tagged_to))
    # bhrOutcomes lists what the handler did in the rest of the CHANCE, so
    # several picks in one chance carry the same FGM tag for a single basket.
    fgm_tagged_picks = [pick for pick in direct_picks if "FGM" in (pick.get("bhrOutcomes") or [])]
    if fgm_tagged_picks:
        print("Tags cover the rest of the chance, so several picks can share one basket:")
        print("the %d FGM-tagged picks come from %d distinct chances (see 3D.3 for his shots)." % (
            len(fgm_tagged_picks), len({pick.get("chanceId") for pick in fgm_tagged_picks})))

    print_subsection_heading("3D.3 Shots he took in this game, with tracking-measured defender distance")
    subject_shots = [shot for shot in events["shots"] if shot.get("shooterId") == subject_id]
    if subject_shots:
        print("%-4s %-7s %-14s %-7s %8s %9s %8s" % (
            "prd", "clock", "type", "3pt", "dist ft", "defDist", "made"))
        for shot in subject_shots:
            print("%-4s %-7.1f %-14s %-7s %8.1f %9s %8s" % (
                shot.get("period"), shot.get("startGameClock") or 0, (shot.get("complexShotType") or "")[:14],
                "yes" if shot.get("three") else "no", shot.get("distance") or 0,
                ("%.1f" % shot["closestDefDist"]) if shot.get("closestDefDist") is not None else "n/a",
                "YES" if shot.get("outcome") else "no"))
        defender_distances = [shot["closestDefDist"] for shot in subject_shots
                              if shot.get("closestDefDist") is not None]
        subject_mean_dist = mean(defender_distances)
        league_mean_dist = league_mean_defender_distance()
        if subject_mean_dist is not None and league_mean_dist is not None:
            print("\nmean closest-defender distance on his shots: %.2f ft" % subject_mean_dist)
            print("league-wide mean for all shots (from the same 10 games): %.2f ft" % league_mean_dist)
    else:
        print("(he took no shots in this game)")

    print_subsection_heading("3D.4 Tracking-level check: is he physically able to beat a switch?"
                             if worst_coverage == "switch" else
                             "3D.4 Tracking-level check: how fast is he next to the other players?")
    if worst_coverage == "switch":
        print("A switch leaves him isolated against a bigger, slower defender. The counter")
        print("is to attack that mismatch off the dribble, which requires burst speed.")
    else:
        print("Checking how fast he is relative to the other players on the floor.")
    print("Streaming the %d fps tracking file for game %s to measure his movement..." % (TRACKING_FPS, game_id))
    tracking_path = os.path.join(MATCHES, game_id, "%s_tracking_data.jsonl.gz" % game_id)

    subject_speeds_detected = []
    subject_frames_on_court = 0
    subject_distance_covered_ft = 0.0
    subject_previous_position = None
    detected_speeds_by_player = defaultdict(list)
    with gzip.open(tracking_path, "rt", encoding="utf-8") as fh:
        for raw_line in fh:
            frame = json.loads(raw_line)
            subject_seen_this_frame = False
            for team_side in ("homePlayers", "awayPlayers"):
                for player in (frame.get(team_side) or []):
                    player_id = player.get("playerId")
                    speed = player.get("speed")
                    # only trust directly detected positions for speed statistics
                    is_detected = bool(player.get("isDetected")) and speed is not None
                    if is_detected and player_id is not None:
                        detected_speeds_by_player[player_id].append(speed)
                    if player_id != subject_id:
                        continue
                    if is_detected:
                        subject_speeds_detected.append(speed)
                    position_xy = player.get("xyz")
                    if not position_xy:
                        continue
                    subject_seen_this_frame = True
                    subject_frames_on_court += 1
                    if subject_previous_position is not None:
                        step_distance = math.hypot(
                            position_xy[0] - subject_previous_position[0],
                            position_xy[1] - subject_previous_position[1])
                        if step_distance < MAX_STEP_FT:
                            subject_distance_covered_ft += step_distance
                    subject_previous_position = position_xy
            if not subject_seen_this_frame:
                # he is off the floor or untracked: do not bridge the gap with a fake step
                subject_previous_position = None

    print("\nspeed statistics use isDetected == 1 positions only (seen on the broadcast);")
    print("frames and distance use every tracked frame (steps of %.0f ft or more are ignored)." % MAX_STEP_FT)
    print("frames tracked on court ....... %d (%.1f min of video presence)" % (
        subject_frames_on_court, subject_frames_on_court / TRACKING_FPS / 60))
    print("distance covered .............. %.0f ft" % subject_distance_covered_ft)
    if not subject_speeds_detected:
        print("no directly detected speed readings for him - ranking skipped.")
        return None
    print("mean speed .................... %.2f ft/s" % mean(subject_speeds_detected))
    print("p95 speed ..................... %.2f ft/s" % percentile(subject_speeds_detected, 0.95))
    print("top speed (p99.9, outlier-safe) %.2f ft/s" % percentile(subject_speeds_detected, 0.999))

    # position among all substantially tracked players in this game
    p95_speed_by_player = {pid: percentile(speeds, 0.95) for pid, speeds in detected_speeds_by_player.items()
                           if len(speeds) > MIN_SPEED_SAMPLES}
    subject_p95_speed = percentile(subject_speeds_detected, 0.95)
    if subject_id not in p95_speed_by_player:
        print("\nHe has too few directly detected readings (%d or fewer) to be ranked."
              % MIN_SPEED_SAMPLES)
        return None
    n_players_slower = sum(1 for p95 in p95_speed_by_player.values() if p95 < subject_p95_speed)
    n_players_ranked = len(p95_speed_by_player)
    speed_rank = n_players_ranked - n_players_slower     # 1 = fastest
    percent_slower = 100 * n_players_slower / n_players_ranked
    print("\nAmong the %d substantially-tracked players in this game, his p95 speed" % n_players_ranked)
    print("ranks %d of %d - %.0f%% of them are slower (100%% would mean the fastest)." % (
        speed_rank, n_players_ranked, percent_slower))
    print("")
    if percent_slower <= 33:
        print("INTERPRETATION: he is in the slowest third of the players on the floor. That is")
        print("consistent with a physical reason why '%s' works - it removes the screen" % worst_coverage)
        print("advantage and asks him to beat a defender one-on-one with speed he does not")
        print("have. His game is timing, angles and passing, all of which need the screen to")
        print("function. One game is thin evidence, so read this as a hint, not a proof.")
    else:
        print("INTERPRETATION: he is NOT among the slowest players in this game, so the tracking")
        print("data gives no support to a speed explanation for why '%s' works." % worst_coverage)
    return {"game_id": game_id, "rank": speed_rank, "n_players": n_players_ranked,
            "percentile": percent_slower, "p95": subject_p95_speed}


# ==========================================================================
# STEP 4 - VISUALISATION
# ==========================================================================

def ascii_axis_ticks(first_col, n_cols, axis_max, tick_values, label_format):
    """Build the tick-label line that sits under an ASCII axis.

    first_col  - character column where value 0 sits (the first bar column)
    n_cols     - width of the axis in characters
    axis_max   - value at the right end of the axis
    tick_values - values to label; each label STARTS at its value's column
    Returns a string; labels that would overlap are skipped."""
    line = [" "] * (first_col + n_cols + 6)
    last_end = -1
    for value in tick_values:
        col = first_col + int(round(n_cols * value / axis_max))
        label = label_format % value
        if col <= last_end:
            continue
        line[col:col + len(label)] = list(label)
        last_end = col + len(label)
    return "".join(line).rstrip()


def ascii_scatter(points, x_max, y_top, y_bottom, y_step, cell_pct):
    """Print a small data-driven scatter plot.

    points - list of (letter, x_in_percent, y_value)
    The x axis runs 0..x_max percent with one character per `cell_pct` percent;
    the y axis runs from y_top down to y_bottom in steps of `y_step`. Two
    points that land in the same cell are drawn as '*'."""
    n_cols = int(round(x_max / cell_pct)) + 1
    n_rows = int(round((y_top - y_bottom) / y_step)) + 1
    grid = [[" "] * n_cols for _ in range(n_rows)]
    for letter, x_value, y_value in points:
        col = min(n_cols - 1, max(0, int(round(x_value / cell_pct))))
        row = min(n_rows - 1, max(0, int(round((y_top - y_value) / y_step))))
        grid[row][col] = letter if grid[row][col] == " " else "*"
    for row_index, row in enumerate(grid):
        print("  PPP %4.2f |%s" % (y_top - row_index * y_step, "".join(row)))
    print("           +" + "-" * n_cols)
    tick_values = list(range(0, int(x_max) + 1, 10))
    print(ascii_axis_ticks(12, n_cols - 1, x_max, tick_values, "%d%%").rstrip())


def step4_visuals(subject, findings, peer_avg_ppp):
    """Draw ASCII charts: coverage efficiency bars, usage-vs-value table
    and scatter, and a shot-location half-court chart. Pure visualisation
    layer - every number here was already computed by step3b_coverage();
    this function only re-presents it graphically for a reader who wants
    the headline picture without reading every table in Steps 3B/3C.

    Parameters:
      subject      - the subject's own picks-aggregate row.
      findings     - the dict returned by step3b_coverage() (reliable_ppp,
                      picks, worst, best, ...).
      peer_avg_ppp - the peer-group average PPP (reference line in 4.1).

    What it draws:
      4.1 - a horizontal ASCII bar chart of PPP per reliable coverage
            (best first), plus his season baseline and the peer average as
            reference rows. The axis is drawn from the same scale as the
            bars, so every tick label sits under the column it names.
      4.2 - a usage-vs-vulnerability table and a small ASCII scatter plot
            (coverage usage % on x, his PPP on y) to visually show the
            exploitable gap when the coverage that stops him is also the
            one used least often. The plot is computed from the data.
      4.3 - a half-court ASCII shot chart: every shot he took across the
            10 tracked games plotted at its real court (x, y) location,
            rescaled into a fixed grid, marked O for a make, x for a miss,
            * if both occurred in the same grid cell, and H for the hoop.
            Returns early with a short message if no shots are found for
            him (e.g. the subject was swapped for a different player not
            in these games).

    Returns nothing - output is entirely printed to the console.
    """

    print_section_banner("STEP 4 - VISUALISATIONS")
    narrative_notice()
    reliable_ppp_by_coverage = findings["reliable_ppp"]
    picks_by_coverage = findings["picks"]
    best_coverage, worst_coverage = findings["best"], findings["worst"]

    print_subsection_heading("4.1 The headline chart: his efficiency by coverage, best to worst")
    season_baseline_ppp = num(subject, "handler_ppp")
    display_order = sorted(reliable_ppp_by_coverage, key=lambda c: -reliable_ppp_by_coverage[c])
    axis_blocks = 46
    axis_max = max(1.15, math.ceil(max(reliable_ppp_by_coverage.values()) / 0.05) * 0.05)
    block_value = axis_max / axis_blocks
    label_width = max(8, max(len(cov) for cov in display_order))
    print("points per pick, by coverage (each block = %.3f PPP)" % block_value)
    print("")
    for cov in display_order:
        ppp = reliable_ppp_by_coverage[cov]
        print("  %-*s |%-*s %.3f  (n=%.0f)" % (
            label_width, cov, axis_blocks, "#" * int(round(ppp / block_value)), ppp, picks_by_coverage[cov]))
    print("  %-*s |%-*s %.3f" % (label_width, "season", axis_blocks,
                                 "." * int(round(season_baseline_ppp / block_value)), season_baseline_ppp))
    print("  %-*s |%-*s %.3f" % (label_width, "peer avg", axis_blocks,
                                 "." * int(round(peer_avg_ppp / block_value)), peer_avg_ppp))
    axis_start = label_width + 4          # column where the bars start
    print("  " + " " * label_width + " +" + "-" * axis_blocks)
    print(ascii_axis_ticks(axis_start, axis_blocks, axis_max, [0, 0.25, 0.5, 0.75, 1.0], "%.2f"))

    print_subsection_heading("4.2 Usage vs vulnerability - the strategic picture")
    total_picks = sum(picks_by_coverage.values())
    usage = {cov: 100 * picks_by_coverage[cov] / total_picks for cov in display_order}
    other_coverages = [cov for cov in display_order if cov not in (best_coverage, worst_coverage)]
    most_used = max(display_order, key=lambda c: usage[c])
    print("Opponents played the coverage he BEATS (%s, %.3f PPP) %.1f%% of the time," % (
        best_coverage, reliable_ppp_by_coverage[best_coverage], usage[best_coverage]))
    print("and the coverage that STOPS him (%s, %.3f) %s%.1f%% of the time%s" % (
        worst_coverage, reliable_ppp_by_coverage[worst_coverage],
        "only " if usage[worst_coverage] < usage[best_coverage] else "", usage[worst_coverage],
        "," if other_coverages else "."))
    for cov in other_coverages:
        print("while defaulting to '%s' %.1f%% of the time at a neutral %.3f." % (
            cov, usage[cov], reliable_ppp_by_coverage[cov]))
    print("")
    print("%-9s %9s %9s %14s" % ("coverage", "usage", "his PPP", "assessment"))
    for cov in display_order:
        if cov == best_coverage:
            assessment = "GIFT to him"
        elif cov == worst_coverage:
            assessment = "SOLUTION"
        else:
            assessment = "neutral default" if cov == most_used else "neutral"
        print("%-9s %8.1f%% %9.3f %14s" % (cov, usage[cov], reliable_ppp_by_coverage[cov], assessment))
    print("")
    print("Scatter: coverage usage (x) vs his efficiency (y); one row = 0.05 PPP, one column = 2%")
    ppp_values = list(reliable_ppp_by_coverage.values())
    x_max = max(70, int(math.ceil(max(usage.values()) / 10.0)) * 10)
    scatter_points = [(cov[0].upper(), usage[cov], reliable_ppp_by_coverage[cov]) for cov in display_order]
    ascii_scatter(scatter_points, x_max, math.ceil(max(ppp_values) / 0.1) * 0.1,
                  math.floor(min(ppp_values) / 0.1) * 0.1, 0.05, 2)
    print("  " + "   ".join("%s = %s" % (cov[0].upper(), cov) for cov in display_order))
    if usage[worst_coverage] < usage[best_coverage] and usage[worst_coverage] <= min(
            usage[c] for c in display_order if c != worst_coverage) + 5:
        print("  The exploitable gap: %s sits low and to the left. It works, yet it is used"
              % worst_coverage[0].upper())
        print("  on only %.1f%% of his picks (%s: %.1f%%)." % (
            usage[worst_coverage], most_used, usage[most_used]))

    print_subsection_heading("4.3 Shot chart - where his shots come from")
    n_games = len(game_ids())
    print("All shots by %s across the %d tracked games," % (SUBJECT, n_games))
    print("plotted on the half court he attacks.")
    shot_points = []
    games_with_shots = set()      # ids of the tracked games the shots come from
    for game_id, player_id in sorted(subject_ids_by_game().items()):
        for shot in load_events(game_id)["shots"]:
            if shot.get("shooterId") == player_id and shot.get("location"):
                shot_points.append((shot["location"][0], shot["location"][1], bool(shot.get("outcome"))))
                games_with_shots.add(game_id)
    if not shot_points:
        print("(no shots found for him in the %d published games)" % n_games)
        return
    # Court frame: x runs from -47 (the attacked baseline) to 0 (the centre line),
    # y from -25 to +25. The grid puts the baseline on the left and the centre
    # line on the right. A shot beyond the centre line or the sideline is drawn
    # on the nearest edge and counted below.
    COURT_WIDTH, COURT_HEIGHT = 52, 19
    court_grid = [[" "] * COURT_WIDTH for _ in range(COURT_HEIGHT)]
    n_off_grid = 0
    for shot_x, shot_y, was_made in shot_points:
        if shot_x > 0 or abs(shot_y) > HALF_WIDTH_FT:
            n_off_grid += 1
        grid_col = int(round((shot_x + HALF_COURT_FT) / HALF_COURT_FT * (COURT_WIDTH - 1)))
        grid_row = int(round((shot_y + HALF_WIDTH_FT) / (2 * HALF_WIDTH_FT) * (COURT_HEIGHT - 1)))
        grid_col = max(0, min(COURT_WIDTH - 1, grid_col))
        grid_row = max(0, min(COURT_HEIGHT - 1, grid_row))
        existing_mark = court_grid[grid_row][grid_col]
        new_mark = "O" if was_made else "x"
        mark_differs = existing_mark in ("O", "x", "*") and existing_mark != new_mark
        court_grid[grid_row][grid_col] = "*" if mark_differs else new_mark
    print("  O = made, x = missed, * = both at that spot. Hoop marked H.")
    print("  +" + "-" * COURT_WIDTH + "+")
    hoop_col = int(round((HOOP_X_FT + HALF_COURT_FT) / HALF_COURT_FT * (COURT_WIDTH - 1)))
    for row_index, row in enumerate(court_grid):
        if row_index == COURT_HEIGHT // 2:
            row = row[:]
            if row[hoop_col] == " ":
                row[hoop_col] = "H"
        print("  |" + "".join(row) + "|")
    print("  +" + "-" * COURT_WIDTH + "+")
    print("   baseline" + " " * (COURT_WIDTH - 16) + "midcourt")
    n_made = sum(1 for _, _, was_made in shot_points if was_made)
    print("\n%d shots from %d of the %d tracked games (%s), %d made (%.1f%%)." % (
        len(shot_points), len(games_with_shots), n_games, ", ".join(sorted(games_with_shots)),
        n_made, 100 * n_made / len(shot_points)))
    if n_off_grid:
        print("%d of them were taken beyond the centre line or sideline and are drawn on the edge." % n_off_grid)


# ==========================================================================
# STEP 5 - CONCLUSIONS, STRATEGY AND RECOMMENDATIONS
# ==========================================================================

def step5_conclusions(subject, peer_group, peer_avg_ppp, findings, tracking):
    """Print the final verdict, causal explanation, scouting report,
    limitations, and next steps - the closing synthesis of every prior
    step into something a coach or front-office reader can act on.

    Parameters:
      subject      - the subject's own picks-aggregate row.
      peer_group   - the peer-group rows (for the volume/efficiency ranks).
      peer_avg_ppp - the peer-group average PPP.
      findings     - the dict returned by step3b_coverage().
      tracking     - the dict returned by step3d_tracking(), or None.

    Sub-sections printed, in order:
      5.1 - states the final verdict on H1/H0 explicitly, then shows his
            PPP broken into the reliable coverages so the "average"
            headline number is shown to hide very different realities.
      5.2 - the mechanism: walks through the shot rate / pass rate /
            FG% / 3pt rate / turnover rate shifts from step3c_mechanism(),
            plus the speed-ranking finding from step3d_tracking(),
            stitched into one ordered narrative of WHY the worst coverage
            may suppress him, ending with the nuance that his passing/vision
            does not seem to decline (only his own finishing does). These
            are associations in observational data, not proof of cause.
      5.3 - actionable scouting instructions for an opponent coach, plus a
            "points saved per game" estimate computed directly from his
            per-game pick volume and the PPP deltas between coverages.
      5.4 - the counter-adjustments his own team could make in response.
      5.5 - roster/recruitment-level takeaways generalising beyond this
            one opponent matchup.
      5.6 - an honest limitations section (sample sizes, offence-only
            data, coverage-label uncertainty, the peer-group finding that
            this is player-specific, not a league-wide truism).
      5.7 - concrete next-step suggestions for extending the analysis.

    Returns nothing - this is the final function called by main() before
    the script simply exits; its entire purpose is console output.
    """

    print_section_banner("STEP 5 - CONCLUSIONS AND RECOMMENDATIONS")
    narrative_notice()
    reliable_ppp_by_coverage = findings["reliable_ppp"]
    picks_by_coverage = findings["picks"]
    best_coverage, worst_coverage = findings["best"], findings["worst"]
    total_picks = sum(picks_by_coverage.values())
    season_baseline_ppp = num(subject, "handler_ppp")
    reliable_order = sorted(reliable_ppp_by_coverage, key=lambda c: -reliable_ppp_by_coverage[c])
    # the coverage used most often apart from the best and the worst one (his "default")
    default_coverage = max((c for c in reliable_order if c not in (best_coverage, worst_coverage)),
                           key=lambda c: picks_by_coverage[c], default=best_coverage)
    league_best_mark = best_peer_mark(peer_group)

    def rate(field, cov):
        """The subject's percent of picks vs `cov` that carry `field` (None if no picks)."""
        return coverage_rate(subject, field, cov)

    subject_picks = num(subject, "handler_total_picks")
    volume_rank = 1 + sum(1 for row in peer_group if num(row, "handler_total_picks") > subject_picks)
    ppp_rank = 1 + sum(1 for row in peer_group if num(row, "handler_ppp") > season_baseline_ppp)

    print_subsection_heading("5.1 Answer to the original question")
    if findings["h0_rejected"]:
        print("HYPOTHESIS H1 (production is scheme-dependent) is SUPPORTED.")
        print("H0 (coverage-proof) is REJECTED.")
    else:
        print("HYPOTHESIS H1 (production is scheme-dependent) is NOT supported.")
        print("H0 (coverage-proof) is RETAINED.")
    print("")
    if volume_rank == 1 and ppp_rank == 1:
        print("%s is the best pick-and-roll handler in Liga ACB 2025-2026 by" % SUBJECT)
        print("both volume (%.0f direct picks, #1) and efficiency (%.3f PPP, #1 of %d)." % (
            subject_picks, season_baseline_ppp, len(peer_group)))
    else:
        print("%s: %.0f direct picks (volume rank %d of %d) and %.3f PPP (efficiency rank %d of %d)." % (
            SUBJECT, subject_picks, volume_rank, len(peer_group), season_baseline_ppp, ppp_rank, len(peer_group)))
    print("But that number is an average of %d very different situations:" % len(reliable_order))
    for cov in reliable_order:
        ppp = reliable_ppp_by_coverage[cov]
        if league_best_mark is not None and ppp >= league_best_mark - 1e-9:
            verdict = "the best of any peer against any coverage"
        elif ppp >= peer_avg_ppp:
            verdict = "above the %.3f peer average" % peer_avg_ppp
        else:
            verdict = "below the %.3f peer average" % peer_avg_ppp
        print("  - vs %-6s (%.0f picks): %.3f PPP - %s" % (cov.upper(), picks_by_coverage[cov], ppp, verdict))
    print("")
    print("The %.3f PPP gap between his best and worst coverage is %.1fx the" % (
        findings["spread"], findings["spread"] / SPREAD_THRESHOLD))
    print("%.3f decision threshold set in the script." % SPREAD_THRESHOLD)

    print_subsection_heading("5.2 Why it may happen - the mechanism the data is consistent with")
    pass_rate_worst = rate("pass", worst_coverage)
    print("1. %s" % ("A switch removes the screen advantage that his game is built on."
                     if worst_coverage == "switch" else
                     "Defending the screen with '%s' is what holds his production down." % worst_coverage))
    print("2. He stops shooting: shot rate falls from %s (%s) / %s (%s) to" % (
        fmt_pct(rate("shot_taken", default_coverage)), default_coverage,
        fmt_pct(rate("shot_taken", best_coverage)), best_coverage))
    print("   %s vs %s, and his pass rate jumps to %s. He defers, not attacks." % (
        fmt_pct(rate("shot_taken", worst_coverage)), worst_coverage, fmt_pct(pass_rate_worst)))

    def pct100(column):
        """A fraction column of the subject's row (0-1) as a percent, or None if blank."""
        value = to_float(subject.get(column))
        return None if value is None else 100 * value

    print("3. When he does shoot, he finishes worse: 2-point FG drops to %s vs %s," % (
        fmt_pct(pct100("handler_fg2_pct_vs_%s" % worst_coverage)), worst_coverage))
    print("   from %s (%s) and %s (%s) - a big drop, though on few attempts." % (
        fmt_pct(pct100("handler_fg2_pct_vs_%s" % default_coverage)), default_coverage,
        fmt_pct(pct100("handler_fg2_pct_vs_%s" % best_coverage)), best_coverage))
    print("4. His shot mix moves out: his 3-point shot rate rises to %s vs %s" % (
        fmt_pct(pct100("handler_shot_rate_3pt_vs_%s" % worst_coverage)), worst_coverage))
    print("   from %s vs %s - a higher-variance mix of shots." % (
        fmt_pct(pct100("handler_shot_rate_3pt_vs_%s" % default_coverage)), default_coverage))
    print("5. Turnovers rise to %s (from %s vs %s); the cause is not measured." % (
        fmt_pct(rate("turnover", worst_coverage)), fmt_pct(rate("turnover", best_coverage)), best_coverage))
    if tracking and tracking["percentile"] <= 33:
        print("6. Tracking is consistent with a physical reason: his p95 speed ranks %s of %d" % (
            ordinal(tracking["rank"]), tracking["n_players"]))
        print("   tracked players in game %s (one game only, so a hint, not proof)." % tracking["game_id"])
        if worst_coverage == "switch":
            print("   He may struggle to beat a switched big one-on-one.")
    elif tracking:
        print("6. Tracking gives no speed explanation: his p95 speed ranks %s of %d" % (
            ordinal(tracking["rank"]), tracking["n_players"]))
        print("   tracked players in game %s." % tracking["game_id"])
    else:
        print("6. (No tracking evidence: he is not in a tracked game, or too few readings.)")
    print("")
    assist_opportunity_by_cov = {cov: rate("assist_opportunity", cov) or 0.0 for cov in reliable_order}
    worst_is_highest_opportunity = assist_opportunity_by_cov[worst_coverage] >= max(assist_opportunity_by_cov.values())
    print("Note the nuance: his assist rate does NOT fall vs %s (%s vs %s vs %s)," % (
        worst_coverage, fmt_pct(rate("assist", worst_coverage)), fmt_pct(rate("assist", best_coverage)), best_coverage))
    print("and his assist-opportunity rate %s %s%s. He keeps" % (
        "actually RISES to" if worst_is_highest_opportunity else "is",
        fmt_pct(assist_opportunity_by_cov[worst_coverage]), ", his highest" if worst_is_highest_opportunity else ""))
    print("creating chances - they simply get converted less often. So the data suggest the")
    print("coverage does not break his vision; it hurts his own finishing and pushes the")
    print("offence through less reliable shooters. (Association, not proof of cause.)")

    print_subsection_heading("5.3 Scouting report - if you are defending %s" % SUBJECT_TEAM)
    print("PRIMARY INSTRUCTION")
    if worst_coverage == "switch":
        print("  Switch every on-ball screen involving %s, including guard-guard" % SUBJECT_SHORT)
        print("  screens. Accept the size mismatch - the (single-game) tracking evidence")
        print("  hints that he cannot exploit it with speed.")
    else:
        print("  Defend his on-ball screens with '%s'." % worst_coverage)
    print("")
    print("DO NOT")
    best_ppp = reliable_ppp_by_coverage[best_coverage]
    print("  Play '%s' on his screens. It is the worst option for the defence:" % best_coverage)
    print("  %.3f PPP%s." % (
        best_ppp, ", the best of any peer against any coverage"
        if league_best_mark is not None and best_ppp >= league_best_mark - 1e-9 else ""))
    print("  It concedes the two-point shots he converts at %s." % fmt_pct(
        pct100("handler_fg2_pct_vs_%s" % best_coverage)))
    print("")
    locations = []
    for location in ("middle", "wing", "stepUp"):
        n_picks = num(subject, "handler_picks_at_%s" % location)
        ppp_at_location = to_float(subject.get("handler_ppp_at_%s" % location))
        if n_picks >= MIN_COVERAGE_PICKS and ppp_at_location is not None:
            locations.append((location, n_picks, ppp_at_location))
    if len(locations) >= 2:
        busiest = max(locations, key=lambda item: item[1])
        weakest = min(locations, key=lambda item: item[2])
        if busiest[0] != weakest[0]:
            print("SECONDARY")
            print("  Force the screen off-centre. He produces %.3f PPP on %s picks" % (busiest[2], busiest[0]))
            print("  (%.1f%% of his volume) but only %.3f on %s picks (n=%.0f). Deny the %s." % (
                100 * busiest[1] / subject_picks, weakest[2], weakest[0], weakest[1], busiest[0]))
            print("")
    print("EXPECTED VALUE OF THE CHANGE")
    games_played = num(subject, "games_played")
    if games_played:
        picks_per_game = total_picks / games_played
        print("  He runs %.1f direct picks per game; %s." % (picks_per_game, ", ".join(
            "%.1f defended '%s'" % (picks_by_coverage[c] / games_played, c)
            for c in reliable_order if c != worst_coverage)))
        print("  Switching those instead of the current mix would save:" if worst_coverage == "switch"
              else "  Using '%s' on those instead of the current mix would save:" % worst_coverage)
        points_saved_total = 0.0
        for cov in reliable_order:
            if cov == worst_coverage:
                continue
            cov_picks_per_game = picks_by_coverage[cov] / games_played
            ppp_gain = reliable_ppp_by_coverage[cov] - reliable_ppp_by_coverage[worst_coverage]
            points_saved = ppp_gain * cov_picks_per_game
            points_saved_total += points_saved
            print("    - on the '%s' picks%s: %.1f x (%.3f - %.3f) = %.1f pts/game" % (
                cov, " " * max(0, 5 - len(cov)), cov_picks_per_game, reliable_ppp_by_coverage[cov],
                reliable_ppp_by_coverage[worst_coverage], points_saved))
        print("  TOTAL ~%.1f points per game conceded less on his picks alone." % points_saved_total)
        margins = []
        for scores in official_scores().values():
            if len(scores) == 2:
                first, second = scores.values()
                margins.append(abs(first - second))
        if margins:
            close_margins = sorted(m for m in margins if m <= 5)
            print("  Context: the %d sample games were decided by %.1f points on average, and" % (
                len(margins), sum(margins) / len(margins)))
            print("  %d of them by 5 points or fewer (%s), so an intervention worth" % (
                len(close_margins), ", ".join("%d" % m for m in close_margins)))
            print("  ~%.0f points per game is large relative to those margins." % points_saved_total)
    else:
        print("  (games played is missing, so no per-game value can be computed)")
    print("  Caveats: (a) it assumes he does not adapt, and a player of his quality")
    print("  will counter, so treat this as an upper bound for a first meeting;")
    print("  (b) switching creates costs elsewhere (mismatches for the screener,")
    print("  worse rebounding position) that this offence-only data cannot price;")
    print("  (c) the worst coverage was picked after looking at the same data, so part")
    print("  of the gap is selection bias; (d) the empirical-Bayes shrinkage in")
    print("  ml_analysis/ml_project.py (Model 2) shrinks his raw effect, so the figure")
    print("  above is best read as an upper bound.")

    print_subsection_heading("5.4 If you are %s - the counter" % SUBJECT_TEAM)
    print("  - Re-screen immediately after the switch to force a second rotation")
    print("    before the defence settles.")
    print("  - Use him as the SCREENER occasionally, inverting the mismatch.")
    print("  - His assist-opportunity rate vs %s is %s%s, so the" % (
        worst_coverage, fmt_pct(assist_opportunity_by_cov[worst_coverage]),
        ", his highest" if worst_is_highest_opportunity else ""))
    print("    looks are being created. Put better finishers in those spots rather")
    print("    than asking him to score.")
    print("  - Attack switches early in the shot clock before the big is set.")

    print_subsection_heading("5.5 Recruitment / roster relevance")
    print("  - Profile: elite screen-dependent creator, not a self-sufficient isolation")
    print("    scorer. Value is highest on a roster that can set good screens and space")
    print("    the floor, and lowest on a roster that needs a guard to win one-on-one.")
    print("  - Physical risk: speed is measured in one game only, so no trend is known.")
    print("    If he slows down with age, the vulnerability to '%s' could widen -" % worst_coverage)
    print("    a risk to price into a multi-year contract.")
    print("  - The transferable scouting metric here is 'PPP spread across coverages'.")
    print("    A low-spread handler is scheme-proof and safer to acquire; a high-spread")
    print("    handler is matchup-dependent and can be neutralised in a playoff series,")
    print("    where the same opponent gets several games in a row to find the answer.")

    print_subsection_heading("5.6 Limitations - stated honestly")
    unreliable = ["%s (%.0f %s)" % (cov, picks_by_coverage[cov], "pick" if picks_by_coverage[cov] == 1 else "picks")
                  for cov in COVERAGES if cov not in reliable_ppp_by_coverage]
    print("  - Aggregates are offence-only; this says nothing about his defence.")
    print("  - n=%.0f picks vs %s: enough for direction, not for a precise number." % (
        picks_by_coverage[worst_coverage], worst_coverage))
    print("  - Coverage labels come from a model, not a human coach; edge cases")
    print("    (soft switch vs true switch) may be blurred.")
    print("  - The peer-group cross-check shows the '%s' effect is NOT league-wide" % worst_coverage)
    print("    (mean %+.3f PPP). This is a player-specific finding and must not be" % findings["peer_mean_delta"])
    print("    generalised into 'switching beats pick-and-roll'. Even for him, sampling")
    print("    noise on a single delta is about as large as the spread across handlers.")
    if unreliable:
        print("  - Too few picks to judge: %s. We genuinely do not" % ", ".join(unreliable))
        print("    know how he handles them - a real gap for a scouting department to fill.")
    print("  - %d of %d season games are included, so some fixtures are missing." % (
        SEASON_GAMES_INCLUDED, SEASON_GAMES_TOTAL))

    print_subsection_heading("5.7 Next steps")
    print("  1. Split the analysis by opponent to see which coaches already use '%s'." % worst_coverage)
    print("  2. Track a time trend - is his '%s' efficiency falling across the season?" % worst_coverage)
    screener = main_screener(subject_ids_by_game())
    if screener is None:
        print("  3. Extend to his main screener to evaluate the pairing, not the man.")
    else:
        screener_name, n_set_by_screener, n_direct_picks, n_games_scanned = screener
        print("  3. Extend to his main screener, %s (%d of his %d direct" % (
            screener_name, n_set_by_screener, n_direct_picks))
        print("     picks in the tracked %s), to evaluate the pairing, not the man." % (
            "game" if n_games_scanned == 1 else "%d games" % n_games_scanned))
    print("  4. Build the 'coverage spread' metric for all %d handlers as a reusable" % len(peer_group))
    print("     scouting index.")


def main():
    """Run every step of the analysis in order, from objective to conclusions."""
    if not os.path.isdir(MATCHES):
        raise SystemExit("data folder not found: %s" % os.path.abspath(MATCHES))
    step1_objective()
    step2_data_audit()
    subject, peer_group, peer_avg_ppp = step3a_context()
    findings = step3b_coverage(subject, peer_group, peer_avg_ppp)
    step3c_mechanism(subject, findings["worst"], findings["best"])
    tracking = step3d_tracking(findings["worst"])
    step4_visuals(subject, findings, peer_avg_ppp)
    step5_conclusions(subject, peer_group, peer_avg_ppp, findings, tracking)


if __name__ == "__main__":
    main()
