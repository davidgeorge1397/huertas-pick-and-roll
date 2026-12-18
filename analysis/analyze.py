"""
EXPLORATORY SCAN OF THE SKILLCORNER ACB OPEN DATA (stdlib only).

This is the first script of the project. It looks at the whole dataset broadly
("what is in here, and can it be trusted?") before analysis/project.py zooms in
on one player. It prints three independent sections and writes nothing:

  1. section_shots     season shot aggregates (whole league, 293 games)
  2. section_events    event-level analysis of the 10 fully tracked games
  3. section_tracking  25 fps tracking quality and physical load, one game

Run:   python analysis/analyze.py
Save:  python analysis/analyze.py > my_analyze_report.txt
       (the script itself never writes a file; ">" is the shell redirect.
       It replaces an existing file, so do not point it at
       analysis/report.txt, the saved reference copy of this output.)
Takes about 10 seconds.

Needs: Python 3 only (no pandas / numpy).
Reads: ../opendata-basketball/data/** (read-only).

Notes on the data that the sections below rely on:
  - Aggregate tables have one row per player-team-season. Players traded
    mid-season also get an extra row whose team_name is "total"; it is dropped
    wherever rows are summed.
  - In the pick tables, a "direct" pick is one where the ball handler or the
    screener shot, assisted or was fouled directly after the screen (see
    opendata-basketball/docs/data_dictionary/picks.md). About half of all pick
    events are direct, and the pick aggregates count direct picks only.
  - A handful of players carry two player_id values (player_id_aliases.csv).
"""
import csv
import gzip
import json
import math
import os
from collections import defaultdict

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "opendata-basketball", "data")
AGG = os.path.join(ROOT, "aggregates")
MATCHES = os.path.join(ROOT, "matches")
csv.field_size_limit(10**7)

# Tracking files are delivered at 25 frames per second (data_dictionary/tracking_data.md).
TRACKING_FPS = 25


# ---------------------------------------------------------------------------
# HELPER: turn a text value from a CSV cell into a real number
# ---------------------------------------------------------------------------
def to_float(text_value):
    """Safely convert a CSV text cell to a float.

    Returns None (instead of raising) when the cell is empty or not a
    valid number, so downstream code can use `x or 0` / `is not None`
    checks instead of wrapping every access in try/except.
    """
    try:
        return float(text_value)
    except (TypeError, ValueError):
        return None



# ---------------------------------------------------------------------------
# HELPER: division that never crashes on an empty slice
# ---------------------------------------------------------------------------
def safe_div(numerator, denominator):
    """Return numerator / denominator, or NaN when the denominator is zero.

    Used for report lines so that an empty slice of data prints "nan"
    instead of stopping the whole script with ZeroDivisionError."""
    return numerator / denominator if denominator else float("nan")


# ---------------------------------------------------------------------------
# HELPER: read one CSV file into a list of row-dictionaries
# ---------------------------------------------------------------------------
def load_csv(path):
    """Read a CSV file fully into memory as a list of dict rows (one dict per row,
    keyed by column header). utf-8-sig strips a possible byte-order-mark that
    spreadsheet tools sometimes add to the first column name."""
    with open(path, encoding="utf-8-sig", newline="") as fh:
        return list(csv.DictReader(fh))


# ---------------------------------------------------------------------------
# HELPER: map duplicate player ids (a known data glitch) back to one real person
# ---------------------------------------------------------------------------
def aliases():
    """Build a lookup table {player_id: canonical_player_id}.

    Nine players carry two player_id values across the season (usually with a
    slightly different name spelling). player_id_aliases.csv lists every
    affected id, including the canonical one (which maps to itself), in the
    columns: player_id, player_name, canonical_player_id,
    canonical_player_name, acb_player_id. Columns are read BY NAME: the
    second column of the file is a player NAME, not an id, so reading by
    position would silently build a wrong table.

    Usage: canonical = aliases().get(pid, pid)  # pid itself if not listed.
    Returns an empty dict if the aliases file does not exist."""
    path = os.path.join(ROOT, "player_id_aliases.csv")
    alias_to_canonical_id = {}
    if not os.path.exists(path):
        return alias_to_canonical_id
    for row in load_csv(path):
        alias_to_canonical_id[row["player_id"]] = row["canonical_player_id"]
    return alias_to_canonical_id



# ---------------------------------------------------------------------------
# METHOD: section_shots
# WHAT IT DOES: prints a whole-league report on shooting, built from the
# season shot-aggregate spreadsheet. Shows league totals, which court zones
# are most valuable, how much a closer defender hurts shooting, who the
# most efficient high-volume scorers are, and who creates their own shot
# most often (off the dribble) versus relying on a pass.
# ---------------------------------------------------------------------------
def section_shots():
    """Season-long shot-aggregate report (one row per player-team-season).

    Math performed, all derived by summing raw counting stats across the
    filtered rows and then taking ratios (never averaging percentages
    directly, which would be mathematically wrong when sample sizes differ):
      - FG% = makes / attempts
      - PPS (points per shot) = total_points / attempts  -- this is the
        single most important efficiency metric used throughout the file,
        because it accounts for the extra value of a 3-pointer, unlike FG%.
      - zone/contest breakdowns: same FG%/PPS math, just re-summed over the
        attempts/makes/points columns restricted to one court zone or one
        defensive-contest bucket, plus "share" = that zone's attempts as a
        percentage of all attempts (how much of the offense happens there).
      - eFG% (effective FG%) and 3PAr (3-point attempt rate) are read
        straight from the source CSV (already computed upstream); printed
        only for a top-12 ranking by PPS among high-volume shooters
        (>=150 FGA, a minimum-sample filter to avoid small-sample flukes).
      - "off-dribble" (OD) share / PPS vs. "catch & shoot" (C&S) PPS: splits
        a player's shot diet by how the shot was created, to see who creates
        their own offense versus relies on others.
    """
    # Step 1: load the raw spreadsheet. Every row is one player's whole
    # season with one team (one player who was traded mid-season gets two
    # rows, one per team, plus an extra combined "total" row).
    all_rows = load_csv(os.path.join(AGG, "acb_shotsaggregates_20252026.csv"))
    # Rows with team_name == "total" are season-wide roll-ups automatically
    # generated for players traded mid-season (sum of their two team rows).
    # They must be excluded or every such player's stats would be double
    # counted when we sum across "team_rows".
    team_rows = [row for row in all_rows if row["team_name"] != "total"]
    # Step 2: print a quick inventory so the reader can see exactly how
    # many rows exist and how many were filtered out, before any numbers
    # are computed from them.
    print("=" * 78)
    print("1. SEASON SHOT AGGREGATES  (Liga ACB 2025-2026, 293 games)")
    print("=" * 78)
    print("rows total          : %d" % len(all_rows))
    print("player-team rows    : %d" % len(team_rows))
    print("season-total rows   : %d (traded players)" % (len(all_rows) - len(team_rows)))
    alias_to_canonical_id = aliases()
    n_duplicate_ids = sum(1 for dup, canon in alias_to_canonical_id.items() if dup != canon)
    print("distinct player ids : %d" % len({row["player_id"] for row in all_rows}))
    print("distinct people     : %d  (after merging %d duplicate ids from player_id_aliases.csv)" % (
        len({alias_to_canonical_id.get(row["player_id"], row["player_id"]) for row in all_rows}),
        n_duplicate_ids))
    print("distinct teams      : %d" % len({row["team_id"] for row in team_rows}))

    # Step 3: League-wide totals. Add up every player's raw counting
    # numbers (attempts, makes, points, 3-point attempts/makes) across
    # the whole league, then derive FG% = makes/attempts and
    # 3PT accuracy = three_makes/three_attempts from those sums - never
    # by averaging each player's own percentage, which would silently
    # give a bench player's 10 shots the same weight as a star's 900.
    league_attempts = sum(to_float(row["attempts"]) or 0 for row in team_rows)
    league_makes = sum(to_float(row["mades"]) or 0 for row in team_rows)
    league_points = sum(to_float(row["total_points"]) or 0 for row in team_rows)
    league_three_attempts = sum(to_float(row["three_attempts"]) or 0 for row in team_rows)
    league_three_makes = sum(to_float(row["three_mades"]) or 0 for row in team_rows)
    print("\nLeague totals: %d FGA, %d FGM (%.1f%%), %d points" % (
        league_attempts, league_makes, 100 * safe_div(league_makes, league_attempts), league_points))
    print("3PT: %d attempts (%.1f%% of all FGA), %.1f%% accuracy" % (
        league_three_attempts, 100 * safe_div(league_three_attempts, league_attempts),
        100 * safe_div(league_three_makes, league_three_attempts)))

    # Step 4: break the same totals down by court zone, to see which
    # areas of the floor are worth the most points per shot league-wide.
    print("\n-- Shot value by zone (league-wide, points per shot) --")

    zones = [
        ("restricted area", "zone_restricted_area"),
        ("paint non-RA", "zone_paint_non_ra"),
        ("mid range", "zone_mid_range"),
        ("corner 3", "zone_corner_3"),
        ("above break 3", "zone_above_break_3"),
    ]
    print("%-18s %8s %8s %8s %8s" % ("zone", "FGA", "FG%", "PPS", "share"))
    for zone_label, column_prefix in zones:
        # For each court zone, re-sum attempts/makes/points restricted to
        # that zone's columns, then compute FG% = makes/attempts,
        # PPS = points/attempts (the true "value" of that zone), and
        # share = zone_attempts/league_attempts (what fraction of all
        # league shots come from this zone).
        zone_attempts = sum(to_float(row[column_prefix + "_attempts"]) or 0 for row in team_rows)
        zone_makes = sum(to_float(row[column_prefix + "_mades"]) or 0 for row in team_rows)
        zone_points = sum(to_float(row[column_prefix + "_total_points"]) or 0 for row in team_rows)
        if zone_attempts:
            print("%-18s %8d %7.1f%% %8.3f %7.1f%%" % (
                zone_label, zone_attempts, 100 * zone_makes / zone_attempts,
                zone_points / zone_attempts, 100 * zone_attempts / league_attempts))

    # Step 5: same math again, but bucketed by how tightly a defender
    # contested each shot, to see how much a defense can take away from
    # shooting efficiency purely by closing out harder.
    print("\n-- Effect of defensive pressure (contest level) --")
    print("%-12s %8s %8s %8s %8s" % ("contest", "FGA", "FG%", "PPS", "share"))

    contest_levels = [("open", "cl_open"), ("light", "cl_light"), ("average", "cl_average"),
                      ("plus", "cl_plus"), ("blocked", "cl_blocked")]
    for contest_label, column_prefix in contest_levels:
        # Same FG%/PPS/share math as above, but bucketed by how closely a
        # defender contested the shot (open -> blocked), to show how much
        # efficiency a defense can take away purely through contest level.
        contest_attempts = sum(to_float(row[column_prefix + "_attempts"]) or 0 for row in team_rows)
        contest_makes = sum(to_float(row[column_prefix + "_mades"]) or 0 for row in team_rows)
        contest_points = sum(to_float(row[column_prefix + "_total_points"]) or 0 for row in team_rows)
        if contest_attempts:
            print("%-12s %8d %7.1f%% %8.3f %7.1f%%" % (
                contest_label, contest_attempts, 100 * contest_makes / contest_attempts,
                contest_points / contest_attempts, 100 * contest_attempts / league_attempts))

    # Step 6: rank individual players (not the league) by efficiency,
    # filtered to a minimum volume so one lucky hot streak on few shots
    # cannot out-rank a full season of real production.
    print("\n-- Top 12 scorers (>=150 FGA) by points per shot --")
    # Minimum-volume filter (>=150 attempts) avoids ranking players who look
    # efficient purely because they have taken very few shots (small-sample
    # noise). Sorted descending by points_per_shot (pre-computed upstream).
    high_volume_shooters = [row for row in team_rows if (to_float(row["attempts"]) or 0) >= 150]
    high_volume_shooters.sort(key=lambda row: -(to_float(row["points_per_shot"]) or 0))
    print("%-26s %-22s %5s %5s %6s %6s %6s" % ("player", "team", "GP", "FGA", "PPS", "eFG%", "3PAr"))
    for row in high_volume_shooters[:12]:
        print("%-26s %-22s %5s %5d %6.3f %5.1f%% %5.1f%%" % (
            row["player_name"][:26], row["team_name"][:22], row["games_played"], to_float(row["attempts"]),
            to_float(row["points_per_shot"]) or 0, 100 * (to_float(row["efg_percentage"]) or 0),
            100 * (to_float(row["three_pa_rate"]) or 0)))

    # Step 7: a second, different ranking - not "who scores efficiently"
    # but "who creates their own shot most often" (off-the-dribble share),
    # with their efficiency on self-created shots vs assisted ones shown
    # side by side, so volume and quality of self-creation are both visible.
    print("\n-- Most 'created' shot diets: highest off-dribble share (>=200 FGA) --")
    # od_attempt_rate = fraction of a player's shots taken off the dribble
    # (self-created) rather than catch-and-shoot (C&S, assisted/spot-up).
    # Ranks players by that rate (>=200 FGA minimum sample) to surface the
    # most self-sufficient scorers, then shows their efficiency split
    # between the two shot types (OD PPS vs C&S PPS) so volume and quality
    # of self-creation can be judged together.
    most_self_created_shooters = [row for row in team_rows if (to_float(row["attempts"]) or 0) >= 200]
    most_self_created_shooters.sort(key=lambda row: -(to_float(row["od_attempt_rate"]) or 0))
    print("%-26s %-22s %5s %8s %8s %8s" % ("player", "team", "FGA", "OD share", "OD PPS", "C&S PPS"))
    for row in most_self_created_shooters[:10]:
        print("%-26s %-22s %5d %7.1f%% %8.3f %8s" % (
            row["player_name"][:26], row["team_name"][:22], to_float(row["attempts"]),
            100 * (to_float(row["od_attempt_rate"]) or 0), to_float(row["od_points_per_shot"]) or 0,
            ("%.3f" % to_float(row["cns_points_per_shot"])) if to_float(row["cns_points_per_shot"]) is not None else "n/a"))



# ---------------------------------------------------------------------------
# HELPER: list the 10 fully-tracked sample games
# ---------------------------------------------------------------------------
def game_ids():
    """List the folder names under data/matches/ - each one is the numeric
    gameId of one of the 10 fully-tracked sample games (events + 25fps
    tracking data are only published for these 10)."""
    return sorted(d for d in os.listdir(MATCHES) if os.path.isdir(os.path.join(MATCHES, d)))


# ---------------------------------------------------------------------------
# HELPER: load one game's event file (shots, picks, drives, etc)
# ---------------------------------------------------------------------------
def load_events(game_id):
    """Load one game's dynamic_events.json: the structured, human-labelled
    event stream (shots, picks, drives, chances, possessions, free throws,
    etc) derived from tracking data for a single tracked game."""
    events_path = os.path.join(MATCHES, game_id, "%s_dynamic_events.json" % game_id)
    with open(events_path, encoding="utf-8") as fh:
        return json.load(fh)


# ---------------------------------------------------------------------------
# HELPER: load one game's metadata file (teams, rosters, date)
# ---------------------------------------------------------------------------
def load_game_data(game_id):
    """Load one game's game_data.json: team names/ids, rosters and metadata
    (date, home/away) for a single tracked game."""
    game_data_path = os.path.join(MATCHES, game_id, "%s_game_data.json" % game_id)
    with open(game_data_path, encoding="utf-8") as fh:
        return json.load(fh)



# ---------------------------------------------------------------------------
# HELPER: official final scores of the 10 tracked games
# ---------------------------------------------------------------------------
def official_scores():
    """Return {gameId (str): {teamId: official final score}} from data/matches.json.

    Used by section_events to check that the score rebuilt from shot and free
    throw events equals the real result. Returns {} if matches.json is absent
    (the check is then reported as n/a instead of failing)."""
    path = os.path.join(ROOT, "matches.json")
    if not os.path.exists(path):
        return {}
    with open(path, encoding="utf-8") as fh:
        matches = json.load(fh)
    return {str(m["id"]): {m["home_team"]["id"]: m["home_score"],
                           m["away_team"]["id"]: m["away_score"]}
            for m in matches}


# ---------------------------------------------------------------------------
# METHOD: section_events
# WHAT IT DOES: looks at every recorded event (shot, pick, drive, free
# throw...) across the 10 tracked games. Checks that the event data is
# trustworthy by rebuilding the final score from scratch, checks whether
# the vendor's own "shot quality" prediction actually matches real shooting
# results, and breaks down pick-and-roll defense (coverage) and drives.
# ---------------------------------------------------------------------------
def section_events():
    """Event-level report across the 10 fully-tracked sample games.

    Builds several independent breakdowns, all driven by counting events
    and dividing by totals (never raw percentages of percentages):

      - event volume per family (shots/picks/drives/...): simple counts,
        averaged by dividing by the number of games (10) to get "per game"
        rates comparable across event types.
      - score reconciliation: rebuilds each game's final score purely from
        made shots (2 or 3 pts, based on the "three" flag) plus made free
        throws (1 pt each), grouped by offensive team id, and compares it
        with the official final score in data/matches.json. This is a
        cross-check that the shot/FT event data is complete and correct -
        if it didn't match the real final score, the rest of the event
        analysis could not be trusted.
      - defender-distance buckets: shots are grouped into 5 fixed distance
        ranges (closestDefDist in feet) and for each bucket we compute
        FG% = makes/attempts, PPS = points/attempts, and the average of
        the dataset's own precomputed "shotQuality" score, to see whether
        shotQuality tracks real conversion as contest tightens.
      - shotQuality deciles: all shots with a shotQuality score are sorted
        by that score and split into 10 equal-size buckets (deciles). FG%
        and PPS are computed per decile. If the model is well-calibrated,
        FG%/PPS should rise monotonically from decile 1 (worst predicted
        shots) to decile 10 (best predicted shots) - this is a direct
        validation of the vendor's shot-quality model against real outcomes.
      - shot type effectiveness: shots grouped by complexShotType (e.g.
        pull-up, catch-and-shoot, layup...), FG%/PPS/avg distance computed
        per type, restricted to types with >=20 attempts across the 10
        tracked games to avoid noisy small-sample types.
      - pick-and-roll coverage tables (cov_table): picks restricted to
        "direct" ones (the ball handler or screener shot, assisted or was
        fouled directly after the screen - see data_dictionary/picks.md)
        are grouped by a chosen field (ball-handler defender type, screener
        defender type, or screen location). For each group we report its
        share of all direct picks, the ball-handler turnover rate (fraction
        of picks in that group tagged "TO" in bhrOutcomes), and the share of
        picks with ANY screener outcome tag in scrOutcomes (a tag can be a
        miss or a pass, so this is "screener involved", not "screener
        succeeded").
      - outcome tag frequency: simple counts of every handler/screener
        outcome tag across all direct picks, ranked by frequency.
      - drive endings: for each drive event, the first non-null of
        outcome/endType/result is taken as its ending reason, tallied and
        shown as a percentage of all drives.
    """
    print("\n" + "=" * 78)
    print("2. EVENT-LEVEL ANALYSIS  (10 sample games, Dynamic Events)")
    print("=" * 78)

    all_game_ids = game_ids()
    if not all_game_ids:
        print("no tracked games found under %s - section skipped" % MATCHES)
        return
    event_counts_by_family = defaultdict(int)
    shots_all, picks_all, drives_all = [], [], []
    per_game_summary = []

    # Step 1: read every game's event file and pool everything together,
    # while also rebuilding each game's final score independently (from
    # made shots + made free throws) as a trust check on the event data.
    for game_id in all_game_ids:
        events = load_events(game_id)
        for event_family, event_list in events.items():
            if isinstance(event_list, list):
                event_counts_by_family[event_family] += len(event_list)
        shots_this_game = events.get("shots", [])
        shots_all.extend(shots_this_game)
        picks_all.extend(events.get("picks", []))
        drives_all.extend(events.get("drives", []))
        # score from shots + free throws (per KNOWN_ISSUES guidance)
        score_by_team = defaultdict(int)
        for shot in shots_this_game:
            if shot.get("outcome"):
                score_by_team[shot.get("offTeamId")] += 3 if shot.get("three") else 2
        for free_throw in events.get("free_throws", []):
            if free_throw.get("outcome"):
                score_by_team[free_throw.get("offTeamId")] += 1
        per_game_summary.append((game_id, len(events.get("chances", [])), len(events.get("possessions", [])),
                                 len(shots_this_game), dict(score_by_team)))

    # Step 2: print how many of each event type exist, in total and per
    # game, so the reader has a feel for the scale of the data before any
    # analysis is done on it.
    print("\n-- Event volume across all 10 games --")
    for event_family in sorted(event_counts_by_family, key=lambda name: -event_counts_by_family[name]):
        print("  %-18s %7d  (%6.1f per game)" % (
            event_family, event_counts_by_family[event_family],
            event_counts_by_family[event_family] / len(all_game_ids)))

    # Step 3: show, game by game, the rebuilt score next to chance/
    # possession counts - the key trust check that the event data is
    # complete (a human can scan 10 rows and sanity-check the scores).
    print("\n-- Per game: chances vs possessions, and score rebuilt from events --")
    official = official_scores()
    print("%-9s %8s %11s %7s   %-24s %s" % (
        "gameId", "chances", "possessions", "shots", "score (teamId:pts)", "vs official"))
    n_scores_match = 0
    for game_id, n_chances, n_possessions, n_shots, score_by_team in per_game_summary:
        score_text = " ".join("%s:%d" % (team_id, pts) for team_id, pts in sorted(score_by_team.items()))
        expected_score = official.get(game_id)
        if expected_score is None:
            verdict = "n/a"
        elif score_by_team == expected_score:
            verdict = "OK"
            n_scores_match += 1
        else:
            verdict = "DIFF"
        print("%-9s %8d %11d %7d   %-24s %s" % (
            game_id, n_chances, n_possessions, n_shots, score_text, verdict))
    if official:
        print("%d of %d games rebuild the official final score exactly." % (
            n_scores_match, len(per_game_summary)))


    # Step 4: group shots by how close the nearest defender was, to see
    # whether real shooting (and the vendor's own predicted shot quality)
    # actually gets worse as a defender closes in.
    print("\n-- Shot quality model inputs: defender distance vs. conversion --")
    # Defender-distance buckets (feet), lower bound inclusive and upper bound
    # exclusive. The last bucket is open-ended so that no shot with a valid
    # distance can fall outside every bucket. For each bucket we compute
    # FG% = made/attempts, PPS = points/attempts (points counted as 3 or 2
    # depending on the "three" flag), and the mean of the vendor-provided
    # shotQuality field, to see how both real conversion and the model's own
    # prediction decay as the defender gets closer.
    distance_buckets = [(0, 2, "<2 ft"), (2, 4, "2-4 ft"), (4, 6, "4-6 ft"), (6, 10, "6-10 ft"),
                        (10, float("inf"), "10+ ft")]
    print("%-10s %7s %7s %8s %10s" % ("def dist", "FGA", "FG%", "PPS", "avg SQ"))
    for min_dist, max_dist, bucket_label in distance_buckets:
        shots_in_bucket = [shot for shot in shots_all if shot.get("closestDefDist") is not None
                          and min_dist <= shot["closestDefDist"] < max_dist]
        if not shots_in_bucket:
            continue
        made_shots = [shot for shot in shots_in_bucket if shot.get("outcome")]
        points_made = sum(3 if shot.get("three") else 2 for shot in made_shots)
        quality_scores = [shot["shotQuality"] for shot in shots_in_bucket if shot.get("shotQuality") is not None]
        print("%-10s %7d %6.1f%% %8.3f %10.1f" % (
            bucket_label, len(shots_in_bucket), 100 * len(made_shots) / len(shots_in_bucket),
            points_made / len(shots_in_bucket),
            sum(quality_scores) / len(quality_scores) if quality_scores else float("nan")))

    # Step 5: a more rigorous version of step 4 - split ALL shots into 10
    # equal-size buckets by the model's own shotQuality score (not fixed
    # distance ranges), and check real FG%/PPS rises bucket to bucket.
    print("\n-- Does the shotQuality model track reality? (deciles of shotQuality) --")
    # Sort every shot with a known shotQuality by that score, then slice
    # the sorted list into 10 equal-count groups (deciles) using integer
    # index arithmetic (i*n//10 .. (i+1)*n//10). Each decile's FG%/PPS is
    # computed the same way as above. A well-calibrated model should show
    # FG%/PPS increasing monotonically from decile 1 to decile 10.
    shots_sorted_by_quality = sorted((shot for shot in shots_all if shot.get("shotQuality") is not None),
                                     key=lambda shot: shot["shotQuality"])
    n_shots_with_quality = len(shots_sorted_by_quality)
    print("%-8s %9s %7s %7s %8s" % ("decile", "SQ range", "FGA", "FG%", "PPS"))
    for decile_index in range(10):
        decile_shots = shots_sorted_by_quality[
            decile_index * n_shots_with_quality // 10:(decile_index + 1) * n_shots_with_quality // 10]
        if not decile_shots:
            continue
        made_shots = [shot for shot in decile_shots if shot.get("outcome")]
        points_made = sum(3 if shot.get("three") else 2 for shot in made_shots)
        print("%-8d %4.0f-%4.0f %7d %6.1f%% %8.3f" % (
            decile_index + 1, decile_shots[0]["shotQuality"], decile_shots[-1]["shotQuality"], len(decile_shots),
            100 * len(made_shots) / len(decile_shots), points_made / len(decile_shots)))

    # Step 6: a third way of slicing shots - not by distance or quality
    # score, but by the labelled TYPE of shot, to see which shot types
    # convert best across the 10 tracked games.
    print("\n-- Shot type effectiveness (all 10 games, min 20 attempts) --")
    # Group every shot by its labelled complexShotType (e.g. "layup",
    # "dribblePullUp", "catchAndShoot"...), keep only types with >=20
    # attempts (minimum sample size), and report FG%, PPS and average shot
    # distance per type.
    shots_by_type = defaultdict(list)
    for shot in shots_all:
        shots_by_type[shot.get("complexShotType") or "unknown"].append(shot)
    print("%-18s %7s %7s %8s %9s" % ("complexShotType", "FGA", "FG%", "PPS", "avg dist"))
    for shot_type, shots_of_this_type in sorted(shots_by_type.items(), key=lambda kv: -len(kv[1])):
        if len(shots_of_this_type) < 20:
            continue
        made_shots = [shot for shot in shots_of_this_type if shot.get("outcome")]
        points_made = sum(3 if shot.get("three") else 2 for shot in made_shots)
        distances = [shot["distance"] for shot in shots_of_this_type if shot.get("distance") is not None]
        print("%-18s %7d %6.1f%% %8.3f %9.1f" % (
            shot_type, len(shots_of_this_type), 100 * len(made_shots) / len(shots_of_this_type),
            points_made / len(shots_of_this_type),
            sum(distances) / len(distances) if distances else float("nan")))


    # Step 7: switch focus from shots to screens (picks). Only "direct"
    # picks count, and they are grouped by three different fields in turn
    # (handler coverage, screener coverage, screen location) to see how
    # each defensive choice relates to handler turnovers and to how often
    # the screener gets any outcome tag (involvement, not success).
    print("\n-- Pick-and-roll: defensive coverage frequency and outcome --")
    # "direct" picks are the ones where the ball handler or the screener
    # shot, assisted or was fouled directly after the screen. This is the
    # same filter the season pick aggregates use (about half of all pick
    # events), so the event-level numbers stay comparable with them.
    direct_picks = [pick for pick in picks_all if pick.get("direct")]
    print("total pick events: %d, of which direct: %d (%.1f%%)" % (
        len(picks_all), len(direct_picks), 100 * len(direct_picks) / max(1, len(picks_all))))

    def cov_table(title, field_name, picks_pool):
        """Print one small table that answers: "when the defense makes
        choice X (over/under/switch/... or wherever the screen is set),
        how often does it happen, and how well does it work?"

        `picks_pool` is the list of direct-pick events to analyse (always
        `direct_picks` in this file - every direct pick in all 10 games).
        `field_name` is the name of the event property to group by - we
        call this same function three times below, once per field we
        care about (bhrDefType, scrDefType, locationType).
        `title` is just the heading printed above the table.

        Step-by-step, in plain terms:
          1. Walk through every pick in `picks_pool` and sort it into a
             bucket keyed by whatever value it has for `field_name` (e.g.
             every pick defended "over" goes in the "over" bucket). If a
             pick is missing that field entirely, it goes into an
             "unknown" bucket instead of being silently dropped.
          2. For every bucket (largest first), compute and print four
             numbers:
               - count       = how many picks landed in this bucket
               - share       = count as a % of ALL picks in `picks_pool`
                               (so the reader can see how often defenses
                               actually choose this option)
               - handler TO  = of the picks in this bucket, what % of
                               them have the string "TO" (turnover)
                               somewhere in their bhrOutcomes list - i.e.
                               how often does the ball handler cough the
                               ball up when defended this way?
               - scr tag     = of the picks in this bucket, what % of
                               them have ANY tag at all in scrOutcomes -
                               i.e. how often is the screener involved in
                               a recorded action afterwards. A tag can be
                               a miss (FGX) or a pass, so this is NOT a
                               success rate.
        """
        if not picks_pool:
            print("\n  %s\n  (no direct picks)" % title)
            return
        # 1. Bucket every pick in `picks_pool` by its value for `field_name`.
        picks_by_group = defaultdict(list)
        for pick in picks_pool:
            picks_by_group[pick.get(field_name) or "unknown"].append(pick)
        print("\n  %s" % title)
        print("  %-16s %7s %7s %9s %9s" % ("type", "count", "share", "hdlr TO", "scr tag"))
        # 2. For each bucket, biggest first, print count/share/TO%/screener%.
        for group_value, picks_in_group in sorted(picks_by_group.items(), key=lambda kv: -len(kv[1])):
            # "TO" in bhrOutcomes means the ball handler turned it over
            # on this specific pick; count how many picks in this bucket
            # have that tag, then divide by the bucket size for a rate.
            n_turnovers = sum(1 for pick in picks_in_group if "TO" in (pick.get("bhrOutcomes") or []))
            # scrOutcomes being non-empty (truthy) means SOME outcome was
            # recorded for the screener on this pick (any tag counts);
            # count how many picks in this bucket qualify, same rate math.
            n_screener_positive = sum(1 for pick in picks_in_group if pick.get("scrOutcomes"))
            print("  %-16s %7d %6.1f%% %8.1f%% %8.1f%%" % (
                group_value, len(picks_in_group), 100 * len(picks_in_group) / len(picks_pool),
                100 * n_turnovers / len(picks_in_group), 100 * n_screener_positive / len(picks_in_group)))

    # Call cov_table three times, once per question we want answered:
    # "how does the HANDLER's defender play it", "how does the
    # SCREENER's defender play it", and "WHERE on the court is the
    # screen set" - each produces its own independent mini-table above.
    cov_table("Ball-handler defender coverage (bhrDefType)", "bhrDefType", direct_picks)
    cov_table("Screener defender coverage (scrDefType)", "scrDefType", direct_picks)
    cov_table("Where the pick is set (locationType)", "locationType", direct_picks)

    # Step 8: a simple frequency count of every labelled outcome tag
    # (make, miss, turnover, assist...) across all direct picks, to see
    # which outcomes are most common overall - a different question from
    # cov_table above (that asked "by defense type"; this asks "overall,
    # across every defense type combined, what happens most often?").
    print("\n  Direct-pick outcome tags (bhrOutcomes / scrOutcomes)")
    # Each direct pick can carry a LIST of outcome tags in two separate
    # fields: bhrOutcomes (things that happened to/because of the ball
    # handler, e.g. "TO" for turnover, "FGM" for a made shot) and
    # scrOutcomes (things that happened to/because of the screener).
    # A single pick can have more than one tag (e.g. a shot attempt that
    # was also fouled), which is why we loop over the list rather than
    # treating each pick as having just one outcome.
    #
    # `outcome_tag_counts` is a single combined frequency table for BOTH
    # fields at once. Each tag is prefixed with "handler:" or "screener:"
    # so a turnover tag from bhrOutcomes ("handler:TO") is never confused
    # with a same-named tag that happened to the screener.
    outcome_tag_counts = defaultdict(int)
    for pick in direct_picks:
        for tag in (pick.get("bhrOutcomes") or []):
            outcome_tag_counts["handler:" + tag] += 1
        for tag in (pick.get("scrOutcomes") or []):
            outcome_tag_counts["screener:" + tag] += 1
    # Finally, sort every "handler:X" / "screener:X" key by how many
    # times it occurred (most frequent first) and print only the top 14,
    # each shown as a percentage of the total number of direct picks
    # (not as a percentage of all tags - a pick with 2 tags still only
    # counts once in the denominator, len(direct_picks)).
    for tag_name in sorted(outcome_tag_counts, key=lambda name: -outcome_tag_counts[name])[:14]:
        print("  %-22s %6d (%5.1f%% of direct picks)" % (
            tag_name, outcome_tag_counts[tag_name],
            100 * outcome_tag_counts[tag_name] / max(1, len(direct_picks))))


    # Step 9: the last event-type breakdown - drives to the basket - and
    # how each one ends (score, foul, turnover, pass out...).
    print("\n-- Drives: how they end --")
    # For each drive, take the first populated field among
    # outcome/endType/result (whichever the data happened to fill in) as
    # its "ending reason", tally those reasons, and show the top 12 as a
    # percentage of all drives recorded across the 10 games.
    drive_ending_counts = defaultdict(int)
    for drive in drives_all:
        for field_name in ("outcome", "endType", "result"):
            if drive.get(field_name) is not None:
                drive_ending_counts["%s=%s" % (field_name, drive[field_name])] += 1
                break
    for ending_label in sorted(drive_ending_counts, key=lambda name: -drive_ending_counts[name])[:12]:
        print("  %-28s %6d (%5.1f%%)" % (
            ending_label, drive_ending_counts[ending_label],
            100 * drive_ending_counts[ending_label] / max(1, len(drives_all))))
    print("total drives: %d (%.1f per game)" % (len(drives_all), len(drives_all) / len(all_game_ids)))



# ---------------------------------------------------------------------------
# METHOD: section_tracking
# WHAT IT DOES: reads one game's raw 25-frames-per-second player-position
# file (very large, so it is streamed line by line instead of loaded whole)
# and reports two things: (1) is the tracking data itself trustworthy
# (detection rate, error estimates, plausible speeds), and (2) how much
# ground did each player physically cover during the game.
# ---------------------------------------------------------------------------
def section_tracking(game_id, max_frames=None):
    """Stream one gzipped 25fps tracking file (one JSON object per line =
    one video frame) and compute two kinds of metrics without ever loading
    the whole file into memory.

    Parameters:
      game_id    - folder name of the tracked game to read.
      max_frames - optional int; stop after exactly this many frames (a
                   quick-test switch). None (default) reads the whole file.

    (1) Data-quality metrics:
      - frames with players / frames with ball: how often each entity
        actually has a reported position, as a sanity check on coverage.
      - "directly detected" % = n_directly_detected /
        total_position_readings: SkillCorner either
        directly detects a player in the broadcast frame (isDetected=1) or
        extrapolates/interpolates their position when occluded; this is
        the fraction that are real detections versus guesses.
      - predError (prediction error, in feet): the model's own estimate of
        how far off a position reading might be. We report the overall
        mean and the p50/p95 percentiles (see pct() below), plus the mean
        separately for detected vs extrapolated points, since extrapolated
        points should carry more error.
      - speed: mean/p95/max of the reported per-player speed field
        (ft/s), as a smoothness/plausibility check (recommended to be
        smoothed further before any serious physical analysis).
      - ball height (z): mean/p95/max, a basic plausibility check that the
        3D ball tracking is physically sensible.
      - frames per period: a simple histogram of which game period
        (quarter/half) each frame belongs to.

    (2) Physical-load metrics (distance covered per player):
      - For every consecutive pair of frames in which the SAME player id
        appears, Euclidean distance is added via math.hypot(dx, dy) (plan
        view, x/y only, ignoring height).
      - Guard clause: if that frame-to-frame distance is >= 2.0 ft, it is
        discarded as a tracking glitch, not real movement. Reasoning: at
        25 fps, 2 ft between consecutive frames is already a 50 ft/s
        instantaneous speed, which is faster than any real player can
        move, so a bigger jump is almost certainly a mis-detection
        "teleport" rather than genuine motion - including it would wreck
        the cumulative distance total.
      - `frames_on_court[pid]` counts frames the player has a valid
        position in, which converts to tracked time on court via
        frames / TRACKING_FPS / 60 = minutes.

    Finally, the top 10 players by cumulative tracked distance are printed
    alongside their minutes on floor, cross-referencing names from the
    game's roster file (load_game_data).
    """
    print("\n" + "=" * 78)
    print("3. TRACKING DATA QUALITY & LOAD  (game %s, %d fps)" % (game_id, TRACKING_FPS))
    print("=" * 78)

    # Step 1: set up counters/accumulators that will be filled in while
    # streaming the file below. Nothing is computed yet - these just hold
    # running totals so the file only needs to be read once.
    path = os.path.join(MATCHES, game_id, "%s_tracking_data.jsonl.gz" % game_id)


    frames = 0
    frames_with_players = 0
    frames_with_ball = 0
    total_position_readings = 0
    n_directly_detected = 0
    sum_prediction_error = 0.0
    errors_when_detected = []
    errors_when_extrapolated = []
    all_player_speeds = []
    distance_covered_ft = defaultdict(float)   # playerId -> feet travelled
    frames_on_court = defaultdict(int)         # playerId -> frames present
    jersey_number = {}
    period_frames = defaultdict(int)
    ball_z = []
    last_position_by_player = {}      # playerId -> last-seen xyz list; only x and y are used for step distance


    # Stream the file one line (= one video frame) at a time, so even a
    # very large compressed file never has to be loaded fully into memory.
    # "Streaming" means: read one line, process it completely, throw it
    # away, read the next line - at no point does the whole 30-45 MB
    # compressed (several-hundred-MB uncompressed) file sit in RAM at once.
    with gzip.open(path, "rt", encoding="utf-8") as fh:
        for raw_line in fh:
            # Each line of the file is one complete JSON object describing
            # one video frame: the ball's position, and every player's
            # position, at one instant in time (there are 25 of these
            # frames for every second of the game).
            # Optional early-exit for testing/debugging: if the caller
            # passed max_frames, stop once that many frames have been fully
            # processed. The check runs BEFORE the next frame is counted, so
            # exactly max_frames frames end up in every statistic below.
            if max_frames is not None and frames >= max_frames:
                break
            frame = json.loads(raw_line)
            frames += 1
            # Track which quarter/half ("period") this frame belongs to,
            # just as a simple histogram printed later.
            period_frames[frame.get("period")] += 1

            # --- the ball's position in this frame -----------------------
            ball = frame.get("ball") or {}
            if ball.get("xyz"):
                # xyz = [x, y, z] in feet; z (the 3rd value) is height off
                # the floor. We only need the height here, to sanity-check
                # later that the ball's vertical position looks physical.
                frames_with_ball += 1
                ball_z.append(ball["xyz"][2])

            # --- every player's position in this frame --------------------
            # The frame separates players into two lists (home team,
            # away team); we don't care which team for this report, so
            # they are simply concatenated into one combined list.
            players_in_frame = (frame.get("homePlayers") or []) + (frame.get("awayPlayers") or [])
            if players_in_frame:
                frames_with_players += 1
            # `players_seen_this_frame` collects every player id that
            # appears in THIS frame, used right after the loop to clean
            # up `last_position_by_player` (see below).
            players_seen_this_frame = set()
            for player in players_in_frame:
                player_id = player.get("playerId")
                position_xyz = player.get("xyz")
                # Skip this player entirely for this frame if we don't
                # know who they are or where they are - nothing useful
                # can be computed from a missing id or missing position.
                if player_id is None or not position_xyz:
                    continue
                players_seen_this_frame.add(player_id)
                # frames_on_court[player_id] simply counts "how many
                # frames did we have a valid position for this player" -
                # this becomes their tracked time on court later
                # (frames / TRACKING_FPS / 60 = minutes).
                frames_on_court[player_id] += 1
                jersey_number[player_id] = player.get("jersey")
                total_position_readings += 1
                # is_directly_detected: True if the broadcast software
                # actually SAW this player in this frame; False means the
                # position was estimated/interpolated because they were
                # temporarily out of camera view or occluded by another
                # player.
                is_directly_detected = player.get("isDetected")
                # prediction_error_ft: the model's own estimate (in feet)
                # of how wrong this particular position reading might be.
                # We sum it (for an overall average) and also keep every
                # single value in one of two separate lists - detected
                # positions tend to be more accurate than extrapolated
                # ones, so we want to be able to report them separately
                # further down.
                prediction_error_ft = player.get("predError")
                if prediction_error_ft is not None:
                    sum_prediction_error += prediction_error_ft
                    (errors_when_detected if is_directly_detected else errors_when_extrapolated).append(
                        prediction_error_ft)
                if is_directly_detected:
                    n_directly_detected += 1
                # player_speed_ft_per_s: the player's instantaneous speed
                # (ft/s) as reported directly by the data for this frame;
                # collected into a flat list so we can compute
                # mean/percentiles later.
                player_speed_ft_per_s = player.get("speed")
                if player_speed_ft_per_s is not None:
                    all_player_speeds.append(player_speed_ft_per_s)
                # --- distance travelled since the LAST frame we saw this
                # same player in, guarding against "teleport" glitches ---
                # last_position_by_player remembers, for each player id,
                # where they were the last time we saw them (could be this
                # same frame's predecessor, or several frames back if they
                # briefly disappeared from view).
                previous_position = last_position_by_player.get(player_id)
                if previous_position is not None:
                    # Straight-line ("as the crow flies") distance between
                    # the old (previous_position) and new (position_xyz)
                    # position, in the flat x/y plane only -
                    # math.hypot(dx, dy) is just sqrt(dx**2 + dy**2), the
                    # standard distance formula.
                    step_distance_ft = math.hypot(
                        position_xyz[0] - previous_position[0],
                        position_xyz[1] - previous_position[1])
                    if step_distance_ft < 2.0:   # >50 ft/s at 25fps is a tracking glitch, skip
                        # Only add the distance to the running total if it
                        # is physically plausible. 2 feet between two
                        # 1/25-second-apart frames would already mean the
                        # player moved at 50 feet per second, faster than
                        # any real human - so a bigger jump almost
                        # certainly means the tracker "lost" the player and
                        # picked them back up somewhere else (a glitch),
                        # not 50 feet of real movement. Those glitch jumps
                        # are silently excluded rather than added.
                        distance_covered_ft[player_id] += step_distance_ft
                # Whether or not the distance was added, always remember
                # this frame's position as the new "last seen" position
                # for next time, so the comparison is always against the
                # most recent frame this player actually appeared in.
                last_position_by_player[player_id] = position_xyz
            # After processing every player in this frame: for any player
            # id that was being tracked in last_position_by_player but did
            # NOT appear in THIS frame (i.e. not in
            # players_seen_this_frame), forget their last position.
            # Why this matters: if a player disappears for, say, 50 frames
            # and then reappears, we do NOT want to treat their reappearing
            # position as "adjacent" to a position from 2 seconds ago -
            # that would make a long-distance jump look like one single
            # frame-to-frame step and silently add a huge, fake distance.
            # Forgetting them means the next time they DO reappear,
            # previous_position will be None, so no distance is added for
            # that first frame back - a small, safe underestimate instead
            # of a large, wrong one.
            for player_id in list(last_position_by_player):
                if player_id not in players_seen_this_frame:
                    last_position_by_player.pop(player_id, None)



    def pct(values, fraction):
        """Nearest-rank percentile: sort the values and take the one at
        index fraction*len(values) (clamped to the last index).
        fraction=0.5 -> median, fraction=0.95 -> 95th percentile.
        Returns NaN for an empty list."""
        if not values:
            return float("nan")
        sorted_values = sorted(values)
        return sorted_values[min(len(sorted_values) - 1, int(fraction * len(sorted_values)))]

    # Step 2: print the data-quality metrics accumulated during the
    # frame-by-frame loop above (detection rate, error estimates, speed
    # plausibility, ball height, and how frames are split across periods).
    if frames == 0:
        print("tracking file contains no frames - section skipped")
        return
    print("frames parsed          : %d  (%.1f min of video)" % (frames, frames / TRACKING_FPS / 60))
    print("frames with players    : %d (%.1f%%)" % (frames_with_players, 100 * frames_with_players / frames))
    print("frames with ball       : %d (%.1f%%)" % (frames_with_ball, 100 * frames_with_ball / frames))
    print("player position rows   : %d" % total_position_readings)
    print("directly detected      : %.1f%%  (rest extrapolated)" % (
        100 * n_directly_detected / max(1, total_position_readings)))
    print("mean predError         : %.2f ft   (p50 %.2f / p95 %.2f)" % (
        sum_prediction_error / max(1, total_position_readings),
        pct(errors_when_detected + errors_when_extrapolated, 0.50),
        pct(errors_when_detected + errors_when_extrapolated, 0.95)))
    if errors_when_detected:
        print("  detected positions   : mean %.2f ft" % (sum(errors_when_detected) / len(errors_when_detected)))
    if errors_when_extrapolated:
        print("  extrapolated         : mean %.2f ft" % (
            sum(errors_when_extrapolated) / len(errors_when_extrapolated)))
    print("speed: mean %.2f ft/s, p95 %.2f, max %.2f  <- smooth before use" % (
        sum(all_player_speeds) / max(1, len(all_player_speeds)), pct(all_player_speeds, 0.95),
        max(all_player_speeds) if all_player_speeds else 0))
    if ball_z:
        print("ball height z: mean %.2f ft, p95 %.2f, max %.2f" % (
            sum(ball_z) / len(ball_z), pct(ball_z, 0.95), max(ball_z)))
    print("frames per period      : %s" % dict(sorted(period_frames.items(), key=lambda kv: (kv[0] is None, kv[0]))))

    # Step 3: print the physical-load ranking (distance covered per
    # player) accumulated during the same frame loop, with player names
    # looked up from the game's roster file.
    print("\n-- Physical load: top 10 by distance covered (tracked frames only) --")

    game_data = load_game_data(game_id)
    player_names_by_id = {}
    # game_data.json schema: homeTeam / awayTeam, each with a "players" list
    # of {playerId, firstName, lastName, jersey}.
    for team_key in ("homeTeam", "awayTeam"):
        team = game_data.get(team_key) or {}
        for roster_entry in team.get("players", []):
            this_player_id = roster_entry.get("playerId")
            if this_player_id is not None:
                player_names_by_id[this_player_id] = ("%s %s" % (
                    roster_entry.get("firstName", ""), roster_entry.get("lastName", ""))).strip()
    top_10_by_distance = sorted(distance_covered_ft.items(), key=lambda kv: -kv[1])[:10]
    print("%-26s %7s %10s %10s %9s" % ("player", "jersey", "frames", "minutes", "dist (ft)"))
    for player_id, distance_ft in top_10_by_distance:
        minutes_on_court = frames_on_court[player_id] / TRACKING_FPS / 60
        print("%-26s %7s %10d %10.1f %9.0f" % (
            (player_names_by_id.get(player_id) or "id %s" % player_id)[:26],
            jersey_number.get(player_id), frames_on_court[player_id], minutes_on_court, distance_ft))
    print("\nplayers tracked at least once: %d" % len(frames_on_court))




# ---------------------------------------------------------------------------
# ENTRY POINT: run every section, in order, when the file is executed
# directly. section_shots -> section_events -> section_tracking (first game).
# ---------------------------------------------------------------------------
def main():
    """Entry point: run all three independent report sections in sequence -
    season shot aggregates (section_shots), event-level analysis across the
    10 tracked games (section_events), and a tracking-data quality/physical
    load report for just the first tracked game id (section_tracking)."""
    if not os.path.isdir(MATCHES):
        raise SystemExit("data folder not found: %s" % os.path.abspath(MATCHES))
    section_shots()
    section_events()
    tracked_games = game_ids()
    if tracked_games:
        section_tracking(tracked_games[0])
    else:
        print("\nno tracked games found - tracking section skipped")
    print("\n" + "=" * 78)
    print("Done.")
    print("=" * 78)


if __name__ == "__main__":
    main()
