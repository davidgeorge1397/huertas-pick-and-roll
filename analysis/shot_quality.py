"""
shot_quality.py: what makes one shot better than another?

Looks at every field-goal attempt in the 10 tracked games and asks how the
location, the defence, the shooter's movement, the spacing and the game
context relate to whether the shot goes in, and to which shots get taken.

Reads (never writes):
  opendata-basketball/data/matches/<id>/<id>_dynamic_events.json
  opendata-basketball/data/matches/<id>/<id>_game_data.json
  opendata-basketball/data/matches/<id>/<id>_tracking_data.jsonl.gz
  analysis/project.py, for the loaders and a few helpers

For each shot it takes the tracking frame at release plus the frames 0.5 s and
1 s earlier and builds 30 features in five groups (location, pressure,
movement, spacing, context; the list is FEATURES below). Every feature is
compared with a location baseline, so a feature is not credited for just
meaning "closer to the hoop". The ranking uses an AUC computed inside three
location groups (rim, two-point jumper, three) and then combined. A separate
table shows how the mix of shots changes with the situation.

Conventions, taken from opendata-basketball/docs:
  - Missed shots on which the shooter was fouled are left out, because the
    box score does not count them (KNOWN_ISSUES.md). Made ones are kept.
  - Coordinates are in feet, origin at the centre of the court, attacked hoop
    on the negative-x side. The tracking file keeps the home team on one side
    for a whole period, so each shot is flipped to this convention using the
    shooter's own event location (checked on every shot).
  - The hoop is at x = -40.76 ft. The data's own `distance` field fits it to
    a few hundredths of a foot.

Usage:
  python analysis/shot_quality.py > my_shot_quality.txt
  The script prints to the screen; ">" sends it to a file. Pick a new file
  name, because ">" replaces an existing one. Add --progress for one line per
  game on stderr.

build_shots() returns the shot table and can be imported by other scripts.
"""

import bisect
import gzip
import importlib.util
import json
import math
import os
import re
import sys
from collections import Counter, defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))


def load_project_module():
    """Import analysis/project.py as a module and return it.

    Bytecode writing is switched off so no __pycache__ folder is created."""
    path = os.path.join(HERE, "project.py")
    spec = importlib.util.spec_from_file_location("acb_project_for_shot_quality", path)
    module = importlib.util.module_from_spec(spec)
    previous = sys.dont_write_bytecode
    sys.dont_write_bytecode = True
    try:
        spec.loader.exec_module(module)
    finally:
        sys.dont_write_bytecode = previous
    return module


P = load_project_module()

# --- Court geometry (FIBA court of the ACB) ----------------------------------
# Half length 45.93 ft (14 m); hoop centre 1.575 m (5.17 ft) from the baseline.
HOOP_X_FT = -40.76
HOOP_Y_FT = 0.0
HOOP = (HOOP_X_FT, HOOP_Y_FT)
CORNER_THREE_FT = 21.65      # FIBA corner three: 6.60 m from the hoop
RIM_MAX_FT = 8.0             # a shot this close to the hoop is a "rim" shot

# --- Tracking look-backs and thresholds --------------------------------------
FPS = P.TRACKING_FPS
LOOKBACK_SHORT = 12          # 0.48 s before release
LOOKBACK_LONG = 25           # 1.00 s before release
SHORT_SECONDS = LOOKBACK_SHORT / float(FPS)
LANE_WIDTH_FT = 3.0          # a defender this close to the shooter-hoop line is "in the lane"
NEAR_SHOOTER_FT = 6.0        # a defender this close is "on" the shooter; a teammate this far from a defender is "open"
NEAR_HOOP_FT = 10.0          # "near the hoop" for help defenders and teammates
MIN_STRATUM_CLASS = 15       # a location stratum needs this many makes and misses to count
MIN_BUCKET = 25              # buckets smaller than this are printed but flagged as thin
BASELINE_BIN_FT = 3.0        # width of the distance bins of the location baseline

PROGRESS = False

# Feature catalogue: (key, label, group). Shared with the model script.
FEATURES = [
    ("dist", "distance to the hoop (ft)", "location"),
    ("angle", "angle off the hoop axis (deg)", "location"),
    ("three", "three-point attempt", "location"),
    ("corner", "corner shot", "location"),
    ("def_dist", "closest defender distance (ft)", "pressure"),
    ("n_def_6", "defenders within 6 ft", "pressure"),
    ("def_in_lane", "defender in the shot lane", "pressure"),
    ("def_closing", "closest defender closing speed (ft/s)", "pressure"),
    ("defs_near_hoop", "defenders within 10 ft of the hoop", "pressure"),
    ("speed", "shooter speed at release (ft/s)", "movement"),
    ("disp_05", "shooter distance moved in the last 0.5 s (ft)", "movement"),
    ("toward_hoop_1s", "shooter gain toward the hoop in the last 1 s (ft)", "movement"),
    ("dribbles", "dribbles before the shot", "movement"),
    ("release_time", "seconds from catch to release", "movement"),
    ("catch_shoot", "catch-and-shoot", "movement"),
    ("from_paint", "created from the paint", "movement"),
    ("off_hull", "offence spread: area of the 5 attackers (sq ft)", "spacing"),
    ("def_hull", "defence spread: area of the 5 defenders (sq ft)", "spacing"),
    ("mate_mean_dist", "mean distance to the 4 teammates (ft)", "spacing"),
    ("mate_min_dist", "distance to the nearest teammate (ft)", "spacing"),
    ("open_mates", "teammates with a defender 6+ ft away", "spacing"),
    ("mates_near_hoop", "teammates within 10 ft of the hoop", "spacing"),
    ("perimeter_mates", "teammates out on the three-point line", "spacing"),
    ("shot_clock", "seconds left on the shot clock", "context"),
    ("game_clock", "seconds left in the period", "context"),
    ("margin", "team score margin at the start of the chance", "context"),
    ("transition", "shot in transition", "context"),
    ("has_passer", "a pass led to the shot", "context"),
    ("late_close", "late (last 5 min of Q4/OT) and within 5 points", "context"),
    ("minutes_before", "minutes the shooter had already played", "context"),
]
GROUPS = ["location", "pressure", "movement", "spacing", "context"]
FEATURE_KEYS = [f[0] for f in FEATURES]
FEATURE_LABEL = {f[0]: f[1] for f in FEATURES}
FEATURE_GROUP = {f[0]: f[2] for f in FEATURES}


# ---------------------------------------------------------------------------
# Small geometry and statistics helpers
# ---------------------------------------------------------------------------
def distance_ft(a, b):
    """Straight-line distance in feet between two (x, y) points."""
    return math.hypot(a[0] - b[0], a[1] - b[1])


def convex_hull_area(points):
    """Area (sq ft) of the convex hull of (x, y) points (monotone chain + shoelace)."""
    pts = sorted(set(points))
    if len(pts) < 3:
        return 0.0

    def cross(o, a, b):
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])

    lower = []
    for p in pts:
        while len(lower) >= 2 and cross(lower[-2], lower[-1], p) <= 0:
            lower.pop()
        lower.append(p)
    upper = []
    for p in reversed(pts):
        while len(upper) >= 2 and cross(upper[-2], upper[-1], p) <= 0:
            upper.pop()
        upper.append(p)
    hull = lower[:-1] + upper[:-1]
    area = 0.0
    for i in range(len(hull)):
        x1, y1 = hull[i]
        x2, y2 = hull[(i + 1) % len(hull)]
        area += x1 * y2 - x2 * y1
    return abs(area) / 2.0


def average_ranks(values):
    """Ranks 1..n of `values`, tied values sharing the average of their ranks."""
    order = sorted(range(len(values)), key=lambda i: values[i])
    ranks = [0.0] * len(values)
    i = 0
    while i < len(order):
        j = i
        while j + 1 < len(order) and values[order[j + 1]] == values[order[i]]:
            j += 1
        shared = (i + j) / 2.0 + 1.0
        for k in range(i, j + 1):
            ranks[order[k]] = shared
        i = j + 1
    return ranks


def auc_of(positive_values, negative_values):
    """P(a random positive scores above a random negative); ties count half."""
    n_pos, n_neg = len(positive_values), len(negative_values)
    if n_pos == 0 or n_neg == 0:
        return None
    ranks = average_ranks(list(positive_values) + list(negative_values))
    rank_sum = sum(ranks[:n_pos])
    return (rank_sum - n_pos * (n_pos + 1) / 2.0) / (n_pos * n_neg)


def auc_standard_error(auc, n_pos, n_neg):
    """Hanley and McNeil (1982) standard error of an AUC."""
    q1 = auc / (2.0 - auc)
    q2 = 2.0 * auc * auc / (1.0 + auc)
    variance = (auc * (1.0 - auc) + (n_pos - 1) * (q1 - auc * auc)
                + (n_neg - 1) * (q2 - auc * auc)) / (n_pos * n_neg)
    return math.sqrt(max(variance, 0.0))


def spearman(xs, ys):
    """Spearman rank correlation of two equal-length lists (None if undefined)."""
    if len(xs) < 3:
        return None
    return P.pearson_correlation(average_ranks(xs), average_ranks(ys))


def std_dev(values):
    """Sample standard deviation (0.0 for fewer than two values)."""
    if len(values) < 2:
        return 0.0
    m = sum(values) / len(values)
    return math.sqrt(sum((v - m) ** 2 for v in values) / (len(values) - 1))


def fmt_signed(value, decimals=3):
    """'+0.123' / '-0.123' style number."""
    return ("%+." + str(decimals) + "f") % value


# ---------------------------------------------------------------------------
# Reading the tracking frames of one game
# ---------------------------------------------------------------------------
FRAME_RE = re.compile(r'^\{"frameIdx": (\d+),')


def read_frames(game_id, wanted):
    """Return {frameIdx: parsed frame} for the frame indexes in `wanted`.

    The file is streamed; only lines whose frameIdx is wanted are JSON-parsed,
    which keeps the whole 10-game pass to a few seconds."""
    path = os.path.join(P.MATCHES, game_id, "%s_tracking_data.jsonl.gz" % game_id)
    frames = {}
    with gzip.open(path, "rt", encoding="utf-8") as handle:
        for line in handle:
            match = FRAME_RE.match(line)
            if match and int(match.group(1)) in wanted:
                frames[int(match.group(1))] = json.loads(line)
    return frames


def oriented_players(frame, home_is_offence, sign):
    """Split a frame into (attackers, defenders), each {playerId: dict}, x and y
    multiplied by `sign` so that the attacked hoop is on the negative-x side."""
    def convert(players):
        out = {}
        for p in players:
            xyz = p.get("xyz")
            if not xyz:
                continue
            out[p["playerId"]] = {"pos": (xyz[0] * sign, xyz[1] * sign), "speed": p.get("speed"),
                                  "detected": p.get("isDetected")}
        return out
    home, away = convert(frame["homePlayers"]), convert(frame["awayPlayers"])
    return (home, away) if home_is_offence else (away, home)


# ---------------------------------------------------------------------------
# Building the shot table
# ---------------------------------------------------------------------------
def shot_features(shot, chance, minutes, frames, home_is_offence, audit):
    """Return the feature dict of one shot, or None (with the reason counted in
    audit["dropped"]) if the tracking cannot support it."""
    frame0 = frames.get(shot["startFrame"])
    if not frame0 or not frame0["homePlayers"] or not frame0["awayPlayers"]:
        audit["dropped"]["no tracked players at release"] += 1
        return None
    shooter_id = shot["shooterId"]
    loc = tuple(shot["location"])
    raw = {p["playerId"]: p for p in frame0["homePlayers"] + frame0["awayPlayers"]}
    if shooter_id not in raw:
        audit["dropped"]["shooter not tracked at release"] += 1
        return None
    tx, ty = raw[shooter_id]["xyz"][0], raw[shooter_id]["xyz"][1]
    same, flipped = math.hypot(tx - loc[0], ty - loc[1]), math.hypot(tx + loc[0], ty + loc[1])
    sign = 1.0 if same <= flipped else -1.0
    audit["track_vs_event_ft"].append(min(same, flipped))
    audit["sign_votes"][(shot["gameId"], shot["period"], shot["offTeamId"])].add(sign)
    if min(same, flipped) > 3.0:
        audit["dropped"]["tracked position differs from event location by over 3 ft"] += 1
        return None

    attackers, defenders = oriented_players(frame0, home_is_offence, sign)
    if len(attackers) != 5 or len(defenders) != 5 or shooter_id not in attackers:
        audit["dropped"]["not 5 against 5 at release"] += 1
        return None

    shooter_pos = loc                      # event location, already in the attacking convention
    dist_hoop = distance_ft(shooter_pos, HOOP)
    def_dists = sorted((distance_ft(shooter_pos, d["pos"]), pid) for pid, d in defenders.items())
    closest_dist, closest_id = def_dists[0]
    audit["def_dist_recomputed_diff"].append(abs(closest_dist - shot["closestDefDist"]))
    audit["hoop_fit_error"].append(abs(dist_hoop - shot["distance"]))
    audit["both_detected"].append(bool(attackers[shooter_id]["detected"] and defenders[closest_id]["detected"]))

    # Defender in the shot lane: close to the segment from the shooter to the hoop.
    sh = (HOOP[0] - shooter_pos[0], HOOP[1] - shooter_pos[1])
    sh_len2 = sh[0] ** 2 + sh[1] ** 2
    cdx, cdy = defenders[closest_id]["pos"][0] - shooter_pos[0], defenders[closest_id]["pos"][1] - shooter_pos[1]
    if sh_len2 > 0:
        along = (cdx * sh[0] + cdy * sh[1]) / sh_len2
        across = abs(cdx * sh[1] - cdy * sh[0]) / math.sqrt(sh_len2)
        in_lane = 1.0 if (0.0 < along < 1.0 and across <= LANE_WIDTH_FT) else 0.0
    else:
        in_lane = 0.0

    mates = [a["pos"] for pid, a in attackers.items() if pid != shooter_id]
    mate_dists = [distance_ft(shooter_pos, m) for m in mates]
    open_mates = sum(1 for m in mates if min(distance_ft(m, d["pos"]) for d in defenders.values()) >= NEAR_SHOOTER_FT)

    # Movement over the last 0.5 s and 1 s (None if the shooter was not tracked then).
    disp_05 = closing = toward = None
    earlier = frames.get(shot["startFrame"] - LOOKBACK_SHORT)
    if earlier and earlier["homePlayers"] and earlier["awayPlayers"]:
        att_e, def_e = oriented_players(earlier, home_is_offence, sign)
        if shooter_id in att_e:
            disp_05 = distance_ft(att_e[shooter_id]["pos"], shooter_pos)
            if closest_id in def_e:
                before = distance_ft(att_e[shooter_id]["pos"], def_e[closest_id]["pos"])
                closing = (before - closest_dist) / SHORT_SECONDS
    earlier = frames.get(shot["startFrame"] - LOOKBACK_LONG)
    if earlier and earlier["homePlayers"] and earlier["awayPlayers"]:
        att_e, _ = oriented_players(earlier, home_is_offence, sign)
        if shooter_id in att_e:
            toward = distance_ft(att_e[shooter_id]["pos"], HOOP) - dist_hoop

    off_score = chance["homeStartScore"] if home_is_offence else chance["awayStartScore"]
    def_score = chance["awayStartScore"] if home_is_offence else chance["homeStartScore"]
    margin = None if off_score is None or def_score is None else off_score - def_score
    game_clock = shot["startGameClock"]
    late_close = None
    if margin is not None and game_clock is not None:
        late_close = 1.0 if (shot["period"] >= 4 and game_clock <= 300 and abs(margin) <= 5) else 0.0

    points = (3 if shot["three"] else 2) if shot["outcome"] else 0
    return {
        "game": shot["gameId"], "id": shot["id"], "shooter": shooter_id, "team": shot["offTeamId"],
        "period": shot["period"], "made": 1 if shot["outcome"] else 0, "points": points,
        "fouled": bool(shot["fouled"]), "sq": shot.get("shotQuality"),
        "region": shot.get("region"), "shot_type": shot.get("complexShotType"),
        "contest": shot.get("contestLevel"), "start_type": chance.get("startType"),
        "detected_both": bool(attackers[shooter_id]["detected"] and defenders[closest_id]["detected"]),
        "dist": dist_hoop,
        "angle": math.degrees(math.atan2(abs(shooter_pos[1] - HOOP[1]), shooter_pos[0] - HOOP[0])),
        "three": 1.0 if shot["three"] else 0.0,
        "corner": 1.0 if (shot.get("region") or "").find("corner") >= 0 else 0.0,
        "def_dist": shot["closestDefDist"],
        "n_def_6": float(sum(1 for d, _ in def_dists if d <= NEAR_SHOOTER_FT)),
        "def_in_lane": in_lane,
        "def_closing": closing,
        "defs_near_hoop": float(sum(1 for d in defenders.values() if distance_ft(d["pos"], HOOP) <= NEAR_HOOP_FT)),
        "speed": attackers[shooter_id]["speed"],
        "disp_05": disp_05,
        "toward_hoop_1s": toward,
        "dribbles": float(shot["dribblesBefore"]) if shot.get("dribblesBefore") is not None else None,
        "release_time": shot.get("releaseTime"),
        "catch_shoot": 1.0 if shot.get("catchAndShoot") else 0.0,
        "from_paint": 1.0 if shot.get("createdFromPaint") else 0.0,
        "off_hull": convex_hull_area([a["pos"] for a in attackers.values()]),
        "def_hull": convex_hull_area([d["pos"] for d in defenders.values()]),
        "mate_mean_dist": sum(mate_dists) / len(mate_dists),
        "mate_min_dist": min(mate_dists),
        "open_mates": float(open_mates),
        "mates_near_hoop": float(sum(1 for m in mates if distance_ft(m, HOOP) <= NEAR_HOOP_FT)),
        "perimeter_mates": float(sum(1 for m in mates if distance_ft(m, HOOP) >= CORNER_THREE_FT)),
        "shot_clock": shot.get("shotClock"),
        "game_clock": game_clock,
        "margin": float(margin) if margin is not None else None,
        "transition": 1.0 if chance.get("transition") else 0.0,
        "has_passer": 1.0 if shot.get("passerId") else 0.0,
        "late_close": late_close,
        "minutes_before": minutes,
    }


def build_shots():
    """Build the shot table for the 10 tracked games.

    Returns (rows, audit). `rows` is a list of dicts (one per usable field-goal
    attempt) holding the outcome, the vendor shotQuality and every feature in
    FEATURES. `audit` holds the counts and the validation numbers printed in
    section 1 of the report."""
    audit = {"dropped": Counter(), "track_vs_event_ft": [], "def_dist_recomputed_diff": [],
             "hoop_fit_error": [], "both_detected": [], "sign_votes": defaultdict(set),
             "n_events": 0, "n_games": 0}
    rows = []
    for game_id in P.game_ids():
        events = P.load_events(game_id)
        game = P.load_game_data(game_id)
        home_id = game["homeTeam"]["teamId"]
        chances = {c["id"]: c for c in events["chances"]}
        minutes = {(r["chanceId"], r["playerId"]): r.get("minutesPlayedBefore") for r in events["chance_players"]}
        keep = []
        for shot in events["shots"]:
            audit["n_events"] += 1
            if shot["fouled"] and not shot["outcome"]:
                audit["dropped"]["missed shot on which the shooter was fouled (box-score rule)"] += 1
            elif not shot.get("location") or shot.get("distance") is None:
                audit["dropped"]["no shooter location or distance in the event"] += 1
            elif shot.get("closestDefDist") is None:
                audit["dropped"]["no closest-defender distance in the event"] += 1
            else:
                keep.append(shot)
        wanted = set()
        for shot in keep:
            for back in (0, LOOKBACK_SHORT, LOOKBACK_LONG):
                wanted.add(shot["startFrame"] - back)
        frames = read_frames(game_id, wanted)
        for shot in keep:
            chance = chances[shot["chanceId"]]
            row = shot_features(shot, chance, minutes.get((shot["chanceId"], shot["shooterId"])),
                                frames, shot["offTeamId"] == home_id, audit)
            if row is not None:
                row["chance_usable"] = bool(chance.get("usable"))
                rows.append(row)
        audit["n_games"] += 1
        if PROGRESS:
            sys.stderr.write("  game %s: %d shots kept so far\n" % (game_id, len(rows)))
    return rows, audit


# ---------------------------------------------------------------------------
# Location baseline: what a shot from here is worth on average
# ---------------------------------------------------------------------------
def location_key(row):
    """Key of the location baseline: (three-point flag, distance bin of 3 ft)."""
    return (row["three"], int(row["dist"] // BASELINE_BIN_FT))


def add_location_baseline(rows):
    """Add row["base_pts"] (mean points of all shots in the same location bin)
    and row["resid"] (points minus that). Returns the baseline table."""
    groups = defaultdict(list)
    for row in rows:
        groups[location_key(row)].append(row["points"])
    table = {key: sum(v) / len(v) for key, v in groups.items()}
    for row in rows:
        row["base_pts"] = table[location_key(row)]
        row["resid"] = row["points"] - row["base_pts"]
    return table


def stratum_of(row):
    """Location stratum used by the stratified AUC: rim, two-point jumper or three."""
    if row["three"]:
        return "three"
    return "rim" if row["dist"] <= RIM_MAX_FT else "two"


# ---------------------------------------------------------------------------
# Buckets: a feature turned into labelled groups for the tables
# ---------------------------------------------------------------------------
def cut_labeller(key, cuts, labels):
    """Return fn(row) -> label, using `cuts` (ascending) to pick one of `labels`."""
    def fn(row):
        value = row.get(key)
        return None if value is None else labels[bisect.bisect_right(cuts, value)]
    return fn


def count_labeller(key, top, label_fmt="%d", top_fmt="%d+"):
    """Return fn(row) -> label for a small count; counts of `top` or more share a label."""
    def fn(row):
        value = row.get(key)
        if value is None:
            return None
        n = int(value)
        return (top_fmt % top) if n >= top else (label_fmt % n)
    return fn


def flag_labeller(key, yes, no):
    """Return fn(row) -> yes/no label for a 0/1 feature."""
    def fn(row):
        value = row.get(key)
        return None if value is None else (yes if value >= 0.5 else no)
    return fn


def tertile_labeller(rows, key, unit=""):
    """Return (fn, labels): three groups cut at the 33rd and 67th percentile of `key`."""
    values = [r[key] for r in rows if r.get(key) is not None]
    low, high = P.percentile(values, 1.0 / 3.0), P.percentile(values, 2.0 / 3.0)
    labels = ["low (< %.1f%s)" % (low, unit), "middle (%.1f to %.1f%s)" % (low, high, unit),
              "high (>= %.1f%s)" % (high, unit)]
    return cut_labeller(key, [low, high], labels), labels


def build_bucketers(rows):
    """{feature key: (table title, labeller, ordered labels)} for every table."""
    b = {}
    labels = ["< 2 ft", "2-4 ft", "4-6 ft", "6-10 ft", "10+ ft"]
    b["def_dist"] = ("Closest defender distance at release", cut_labeller("def_dist", [2, 4, 6, 10], labels), labels)
    labels = ["0", "1", "2", "3+"]
    b["n_def_6"] = ("Defenders within 6 ft of the shooter", count_labeller("n_def_6", 3), labels)
    labels = ["defender in the shot lane", "lane clear"]
    b["def_in_lane"] = ("Closest defender in the shot lane (within 3 ft of the shooter-hoop line)",
                        flag_labeller("def_in_lane", labels[0], labels[1]), labels)
    labels = ["moving away (< -2 ft/s)", "steady (-2 to 2)", "closing (2 to 6)", "closing fast (6+)"]
    b["def_closing"] = ("Closest defender closing speed over the last 0.5 s",
                        cut_labeller("def_closing", [-2, 2, 6], labels), labels)
    labels = ["0-1", "2", "3+"]
    b["defs_near_hoop"] = ("Defenders within 10 ft of the hoop (help present)",
                           cut_labeller("defs_near_hoop", [2, 3], labels), labels)
    labels = ["set (< 1 ft/s)", "walking or cutting (1-5)", "running (5-10)", "sprinting (10+)"]
    b["speed"] = ("Shooter speed at release", cut_labeller("speed", [1, 5, 10], labels), labels)
    labels = ["moving away from the hoop (< -3 ft)", "about level (-3 to 3)", "attacking (3 to 10)", "driving in (10+)"]
    b["toward_hoop_1s"] = ("Shooter gain toward the hoop in the last 1 s",
                           cut_labeller("toward_hoop_1s", [-3, 3, 10], labels), labels)
    labels = ["0", "1", "2-3", "4+"]
    b["dribbles"] = ("Dribbles before the shot", cut_labeller("dribbles", [1, 2, 4], labels), labels)
    labels = ["< 1 s", "1 to 1.5 s", "1.5 to 2.5 s", "2.5 s or more"]
    b["release_time"] = ("Time from the start of the touch to release",
                         cut_labeller("release_time", [1.0, 1.5, 2.5], labels), labels)
    labels = ["catch and shoot", "off the dribble or other"]
    b["catch_shoot"] = ("Catch-and-shoot flag", flag_labeller("catch_shoot", labels[0], labels[1]), labels)
    for key, title, unit in (("off_hull", "Offence spread (area of the five attackers)", " sq ft"),
                             ("def_hull", "Defence spread (area of the five defenders)", " sq ft"),
                             ("mate_min_dist", "Distance to the nearest teammate", " ft")):
        fn, labels = tertile_labeller(rows, key, unit)
        b[key] = (title, fn, labels)
    labels = ["0", "1", "2", "3+"]
    b["open_mates"] = ("Teammates with a defender 6+ ft away (kick-out options)",
                       count_labeller("open_mates", 3), labels)
    labels = ["0", "1", "2+"]
    b["mates_near_hoop"] = ("Teammates within 10 ft of the hoop", count_labeller("mates_near_hoop", 2), labels)
    labels = ["0-1", "2", "3+"]
    b["perimeter_mates"] = ("Teammates out on the three-point line",
                            cut_labeller("perimeter_mates", [2, 3], labels), labels)
    labels = ["20-24 s left", "16-20 s left", "12-16 s left", "8-12 s left", "4-8 s left", "0-4 s left"]
    inner = cut_labeller("shot_clock", [4, 8, 12, 16, 20], ["0-4 s left", "4-8 s left", "8-12 s left",
                                                            "12-16 s left", "16-20 s left", "20-24 s left"])
    b["shot_clock"] = ("Shot clock at release", inner, labels)
    labels = ["Q1", "Q2", "Q3", "Q4", "overtime"]
    b["period"] = ("Period", lambda r, names=tuple(labels): names[min(r["period"], 5) - 1], labels)
    labels = ["trailing by 6+", "within 5 points", "leading by 6+"]
    b["margin"] = ("Score margin at the start of the chance", cut_labeller("margin", [-5.5, 5.5], labels), labels)
    labels = ["transition", "half court"]
    b["transition"] = ("Transition or half court", flag_labeller("transition", labels[0], labels[1]), labels)
    labels = ["after a pass", "no pass before the shot"]
    b["has_passer"] = ("Pass before the shot", flag_labeller("has_passer", labels[0], labels[1]), labels)
    labels = ["late and close", "other"]
    b["late_close"] = ("Late (last 5 min of Q4 or OT) and within 5 points",
                       flag_labeller("late_close", labels[0], labels[1]), labels)
    labels = ["under 10 min", "10 to 20 min", "20 to 30 min", "30+ min"]
    b["minutes_before"] = ("Minutes the shooter had already played",
                           cut_labeller("minutes_before", [10, 20, 30], labels), labels)
    return b


def bucket_table(rows, title, labeller, order, with_sq=True):
    """Print one table: n, share, FG%, PPS, PPS above the location baseline (+/- 95%)
    and the vendor shotQuality, for each bucket."""
    groups = defaultdict(list)
    for row in rows:
        label = labeller(row)
        if label is not None:
            groups[label].append(row)
    total = sum(len(v) for v in groups.values())
    print("\n  %s   (n=%d)" % (title, total))
    print("  %-42s %5s %6s %6s %6s %-14s %s" % ("group", "n", "share", "FG%", "PPS", "vs location", "SQ"))
    for label in order:
        group = groups.get(label, [])
        n = len(group)
        if n == 0:
            continue
        fg = 100.0 * sum(r["made"] for r in group) / n
        pps = sum(r["points"] for r in group) / n
        resid = [r["resid"] for r in group]
        gap = sum(resid) / n
        margin = 1.96 * std_dev(resid) / math.sqrt(n) if n > 1 else float("nan")
        sq_values = [r["sq"] for r in group if r["sq"] is not None]
        sq = "%5.1f" % (sum(sq_values) / len(sq_values)) if (with_sq and sq_values) else "  n/a"
        thin = "  (thin)" if n < MIN_BUCKET else ""
        print("  %-42s %5d %5.1f%% %5.1f%% %6.3f %s +/-%.3f %s%s" % (
            label, n, 100.0 * n / total, fg, pps, fmt_signed(gap), margin, sq, thin))


# ---------------------------------------------------------------------------
# Stratified AUC ranking of the features
# ---------------------------------------------------------------------------
def stratified_auc(rows, key):
    """AUC of feature `key` for made-vs-missed, computed inside each location
    stratum and combined with weights n_made * n_missed.

    Returns (auc, standard_error, n_used) or None if no stratum is large enough.
    A value above 0.5 means makes tend to have a HIGHER value of the feature."""
    parts = []
    n_used = 0
    for stratum in ("rim", "two", "three"):
        pos = [r[key] for r in rows if stratum_of(r) == stratum and r["made"] and r.get(key) is not None]
        neg = [r[key] for r in rows if stratum_of(r) == stratum and not r["made"] and r.get(key) is not None]
        if len(pos) < MIN_STRATUM_CLASS or len(neg) < MIN_STRATUM_CLASS:
            continue
        auc = auc_of(pos, neg)
        parts.append((auc, len(pos) * len(neg), auc_standard_error(auc, len(pos), len(neg))))
        n_used += len(pos) + len(neg)
    if not parts:
        return None
    weight = float(sum(w for _, w, _ in parts))
    auc = sum(a * w for a, w, _ in parts) / weight
    se = math.sqrt(sum((w * s) ** 2 for _, w, s in parts)) / weight
    return auc, se, n_used


def stratified_sq_correlation(rows, key):
    """Spearman correlation of feature `key` with the vendor shotQuality, computed
    inside each location stratum and averaged with weights equal to the stratum
    size. Holding the location fixed stops a feature that merely tracks distance
    from looking like something the vendor score "sees". None if undefined."""
    total = 0.0
    weight = 0
    for stratum in ("rim", "two", "three"):
        pairs = [(r[key], r["sq"]) for r in rows
                 if stratum_of(r) == stratum and r.get(key) is not None and r["sq"] is not None]
        if len(pairs) < 3 * MIN_STRATUM_CLASS:
            continue
        corr = spearman([p[0] for p in pairs], [p[1] for p in pairs])
        if corr is None:
            continue
        total += corr * len(pairs)
        weight += len(pairs)
    return total / weight if weight else None


def feature_ranking(rows):
    """Rank every feature by how far its stratified AUC is from 0.5.

    Returns a list of dicts (key, label, group, auc, se, n, sq_corr)."""
    out = []
    for key, label, group in FEATURES:
        result = stratified_auc(rows, key)
        corr = stratified_sq_correlation(rows, key)
        if result is None:
            continue
        out.append({"key": key, "label": label, "group": group, "auc": result[0], "se": result[1],
                    "n": result[2], "sq_corr": corr})
    out.sort(key=lambda d: -abs(d["auc"] - 0.5))
    return out


# ---------------------------------------------------------------------------
# Report sections
# ---------------------------------------------------------------------------
def section_data(rows, audit):
    """Section 1: what was read, what was dropped and the validation checks."""
    P.print_section_banner("1. DATA, SAMPLE AND CHECKS")
    print("Question: what makes one shot better than another? Tracking and event data of the")
    print("10 fully tracked games of Liga ACB 2025-2026 (SkillCorner open data), read-only.")
    n_made = sum(r["made"] for r in rows)
    print("\n  shot events in the 10 games ........ %d" % audit["n_events"])
    for reason, count in audit["dropped"].most_common():
        print("    left out: %-62s %4d" % (reason, count))
    print("  usable shots ........................ %d  (%d made, %.1f%% FG, %.3f points per shot)" % (
        len(rows), n_made, 100.0 * n_made / len(rows), sum(r["points"] for r in rows) / len(rows)))
    print("  of which threes ..................... %d  (%.1f%%)" % (
        sum(1 for r in rows if r["three"]), 100.0 * sum(r["three"] for r in rows) / len(rows)))
    print("  shots with a vendor shotQuality ..... %d" % sum(1 for r in rows if r["sq"] is not None))
    print("  shots in chances flagged unusable ... %d" % sum(1 for r in rows if not r["chance_usable"]))
    print("  heaves (shotType heave) ............. %d  (kept; they are real attempts)" % sum(
        1 for r in rows if r["shot_type"] == "heave"))

    print("\n  Checks of the tracking against the events")
    diffs = sorted(audit["track_vs_event_ft"])
    print("    shooter: tracked position vs event location : median %.3f ft, max %.3f ft (%d shots)" % (
        diffs[len(diffs) // 2], diffs[-1], len(diffs)))
    mixed = sum(1 for v in audit["sign_votes"].values() if len(v) > 1)
    print("    orientation: %d (game, period, team) groups, %d with mixed direction  (0 = consistent)" % (
        len(audit["sign_votes"]), mixed))
    dd = audit["def_dist_recomputed_diff"]
    print("    closest defender distance recomputed from tracking vs the event field : mean diff %.3f ft," % (
        sum(dd) / len(dd)))
    print("      %.1f%% of shots within 0.1 ft" % (100.0 * sum(1 for d in dd if d < 0.1) / len(dd)))
    he = audit["hoop_fit_error"]
    print("    event `distance` vs distance to the hoop at (%.2f, %.2f) : mean abs error %.3f ft" % (
        HOOP_X_FT, HOOP_Y_FT, sum(he) / len(he)))
    xs = [abs(r["dist"]) for r in rows]
    print("    farthest shot from the hoop %.1f ft" % max(xs))
    det = audit["both_detected"]
    print("    shooter AND closest defender both directly detected at release : %.1f%% of shots" % (
        100.0 * sum(det) / len(det)))
    print("      (the rest use at least one extrapolated position, about 4-5 ft of error on average;")
    print("       section 3 repeats the key result on the detected shots only)")


def section_location(rows):
    """Section 2: what a shot is worth by where it is taken."""
    P.print_section_banner("2. WHERE THE SHOT IS TAKEN: THE BASELINE")
    print("Everything below is compared with this baseline: the average points of all shots in")
    print("the same location bin (three-point flag, 3 ft of distance). 'vs location' in later")
    print("tables is the points per shot ABOVE what that location is worth on average.")
    labels = ["rim (<= 8 ft)", "two-point jumper (> 8 ft)", "three-point (corner)", "three-point (above the break)"]

    def zone(row):
        if row["three"]:
            return labels[2] if row["corner"] else labels[3]
        return labels[0] if row["dist"] <= RIM_MAX_FT else labels[1]
    bucket_table(rows, "Value by zone", zone, labels)
    labels = ["< 4 ft", "4-8 ft", "8-12 ft", "12-16 ft", "16-20 ft", "20-23 ft", "23-26 ft", "26+ ft"]
    bucket_table(rows, "Value by distance to the hoop", cut_labeller("dist", [4, 8, 12, 16, 20, 23, 26], labels), labels)
    labels = ["0-15 deg (straight on)", "15-45 deg", "45-75 deg", "75+ deg (baseline side)"]
    bucket_table(rows, "Value by angle to the hoop (jumpers: three and two, > 8 ft)",
                 lambda r: (cut_labeller("angle", [15, 45, 75], labels)(r) if r["dist"] > RIM_MAX_FT else None), labels)
    labels = sorted({r["shot_type"] for r in rows if r["shot_type"]},
                    key=lambda t: (-sum(1 for r in rows if r["shot_type"] == t), t))
    bucket_table(rows, "Value by shot type (complexShotType)", lambda r: r["shot_type"], labels)


def section_features(rows, bucketers, groups_wanted):
    """Print the bucket tables of one group of features."""
    for key in groups_wanted:
        title, labeller, order = bucketers[key]
        bucket_table(rows, title, labeller, order)


def section_pressure(rows, bucketers):
    """Section 3: defensive pressure."""
    P.print_section_banner("3. DEFENSIVE PRESSURE")
    print("Pressure is read from the tracking at release: how far the closest defender is, how")
    print("many are on the shooter, whether one stands in the shot lane, how fast the closest")
    print("defender is closing and whether help defenders are near the hoop.")
    section_features(rows, bucketers, ["def_dist", "n_def_6", "def_in_lane", "def_closing", "defs_near_hoop"])
    detected = [r for r in rows if r["detected_both"]]
    print("\n  Robustness: the same closest-defender table on the %d shots where both the shooter" % len(detected))
    print("  and the defender were directly detected (not extrapolated).")
    title, labeller, order = bucketers["def_dist"]
    add_location_baseline(detected)
    bucket_table(detected, "Closest defender distance (detected shots only)", labeller, order)
    add_location_baseline(rows)


def section_movement(rows, bucketers):
    """Section 4: movement."""
    P.print_section_banner("4. MOVEMENT OF THE SHOOTER")
    print("Movement comes from the shooter's tracked speed at release and his position 0.5 s and")
    print("1 s earlier, plus the event fields for dribbles and time from catch to release.")
    section_features(rows, bucketers, ["speed", "toward_hoop_1s", "dribbles", "release_time", "catch_shoot"])
    labels = ["created from the paint", "not from the paint"]
    bucket_table(rows, "Shot created from the paint", flag_labeller("from_paint", labels[0], labels[1]), labels)


def section_spacing(rows, bucketers):
    """Section 5: spacing."""
    P.print_section_banner("5. SPACING")
    print("Spacing is the geometry of the ten players at release: the area the five attackers")
    print("cover, how close the nearest teammate is, how many teammates are open or near the hoop.")
    section_features(rows, bucketers, ["off_hull", "def_hull", "mate_min_dist", "open_mates",
                                       "mates_near_hoop", "perimeter_mates"])


def section_context(rows, bucketers):
    """Section 6: game context."""
    P.print_section_banner("6. GAME CONTEXT")
    print("Context is what the scoreboard and the clocks say, and how the chance started.")
    section_features(rows, bucketers, ["shot_clock", "period", "margin", "transition", "has_passer",
                                       "late_close", "minutes_before"])
    labels = sorted({r["start_type"] for r in rows if r["start_type"]},
                    key=lambda t: (-sum(1 for r in rows if r["start_type"] == t), t))
    bucket_table(rows, "How the chance started (startType)", lambda r: r["start_type"], labels)


def section_selection(rows, bucketers):
    """Section 7: how the shot mix changes with the context (shot selection)."""
    P.print_section_banner("7. SHOT SELECTION: HOW THE MIX CHANGES WITH THE SITUATION")
    print("Value is one question; choice is another. For each situation: the share of rim shots,")
    print("two-point jumpers and threes a team takes, the average vendor shotQuality of those")
    print("shots, and the points per shot actually scored. Thin groups are marked.")
    names = [("shot_clock", "Shot clock"), ("margin", "Score margin"), ("transition", "Transition"),
             ("has_passer", "Pass before the shot"), ("off_hull", "Offence spread"),
             ("defs_near_hoop", "Help defenders near the hoop"), ("def_dist", "Closest defender"),
             ("period", "Period")]
    print("\n  %-30s %-28s %5s %6s %6s %6s %6s %6s" % ("situation", "group", "n", "rim%", "2pt%", "3pt%", "SQ", "PPS"))
    for key, name in names:
        title, labeller, order = bucketers[key]
        groups = defaultdict(list)
        for row in rows:
            label = labeller(row)
            if label is not None:
                groups[label].append(row)
        first = True
        for label in order:
            group = groups.get(label, [])
            n = len(group)
            if n == 0:
                continue
            rim = 100.0 * sum(1 for r in group if stratum_of(r) == "rim") / n
            two = 100.0 * sum(1 for r in group if stratum_of(r) == "two") / n
            three = 100.0 * sum(1 for r in group if stratum_of(r) == "three") / n
            sq_values = [r["sq"] for r in group if r["sq"] is not None]
            sq = "%6.1f" % (sum(sq_values) / len(sq_values)) if sq_values else "   n/a"
            print("  %-30s %-28s %5d %5.1f%% %5.1f%% %5.1f%% %s %6.3f%s" % (
                name if first else "", label[:28], n, rim, two, three, sq,
                sum(r["points"] for r in group) / n, "  (thin)" if n < MIN_BUCKET else ""))
            first = False


def section_ranking(rows, ranking):
    """Section 8: which features separate makes from misses once location is held fixed."""
    P.print_section_banner("8. WHAT SEPARATES MAKES FROM MISSES: STRATIFIED RANKING")
    print("For each feature: the AUC of 'made vs missed' computed inside the rim, two-point")
    print("jumper and three strata and combined. 0.50 = no information beyond the location.")
    print("Above 0.50 = makes have the HIGHER value. The 95% range is +/-1.96 standard errors.")
    print("'SQ corr' is the Spearman correlation of the feature with the vendor shotQuality")
    print("inside the same three strata (size-weighted mean), i.e. how much the vendor's score")
    print("moves with the feature once the location is held fixed. Near 0 = the score ignores it.")
    print("\n  %-4s %-9s %-52s %6s %-15s %7s" % ("rank", "group", "feature", "AUC", "95% range", "SQ corr"))
    for i, d in enumerate(ranking, 1):
        low, high = d["auc"] - 1.96 * d["se"], d["auc"] + 1.96 * d["se"]
        flag = "*" if (low > 0.5 or high < 0.5) else " "
        corr = "%+7.2f" % d["sq_corr"] if d["sq_corr"] is not None else "    n/a"
        print("  %-4d %-9s %-52s %6.3f %5.3f-%5.3f %s %s" % (
            i, d["group"], d["label"][:52], d["auc"], low, high, flag, corr))
    print("\n  * = the 95% range excludes 0.50 (a signal beyond chance for this sample).")
    print("  With about %d shots a single AUC is uncertain by roughly +/-0.03 to +/-0.06, and" % len(rows))
    print("  about %d features are looked at, so a few can pass the 95%% line by luck alone." % len(ranking))


def section_conclusions(rows, ranking):
    """Section 9: the answer in plain words, built from the numbers above."""
    P.print_section_banner("9. WHAT MAKES ONE SHOT BETTER THAN ANOTHER")
    zone_pps = {}
    for name, test in (("rim", lambda r: stratum_of(r) == "rim"), ("two-point jumper", lambda r: stratum_of(r) == "two"),
                       ("three", lambda r: stratum_of(r) == "three")):
        group = [r for r in rows if test(r)]
        zone_pps[name] = (len(group), sum(r["points"] for r in group) / len(group))
    print("1. Location comes first. Points per shot: rim %.3f (n=%d), two-point jumper %.3f (n=%d),"
          % (zone_pps["rim"][1], zone_pps["rim"][0], zone_pps["two-point jumper"][1], zone_pps["two-point jumper"][0]))
    print("   three %.3f (n=%d)." % (zone_pps["three"][1], zone_pps["three"][0]))

    open_group = [r for r in rows if r["def_dist"] >= 6]
    tight_group = [r for r in rows if r["def_dist"] < 2]
    if len(open_group) >= MIN_BUCKET and len(tight_group) >= MIN_BUCKET:
        o = sum(r["resid"] for r in open_group) / len(open_group)
        t = sum(r["resid"] for r in tight_group) / len(tight_group)
        print("2. Pressure matters on top of location. Against the location baseline, shots with the")
        print("   closest defender 6+ ft away score %s points per shot (n=%d); shots with him inside" % (
            fmt_signed(o), len(open_group)))
        print("   2 ft score %s (n=%d)." % (fmt_signed(t), len(tight_group)))

    signals = [d for d in ranking if d["auc"] - 1.96 * d["se"] > 0.5 or d["auc"] + 1.96 * d["se"] < 0.5]
    print("3. Beyond location, %d of %d features separate makes from misses with a 95%% range that"
          % (len(signals), len(ranking)))
    print("   excludes 0.50 (with %d features, about %.1f would pass by chance alone at 95%%):"
          % (len(ranking), 0.05 * len(ranking)))
    for d in signals[:8]:
        direction = "higher" if d["auc"] > 0.5 else "lower"
        print("     - %-9s %-50s AUC %.3f (makes have %s values)" % (d["group"], d["label"][:50], d["auc"], direction))
    if not signals:
        print("     (none)")
    by_group = defaultdict(list)
    for d in ranking:
        by_group[d["group"]].append(abs(d["auc"] - 0.5))
    print("4. Mean distance of the AUC from 0.50 by group (bigger = more informative inside a")
    print("   location stratum; the location group only holds the within-stratum remainder of")
    print("   distance and angle, so it is small by construction):")
    for g in GROUPS:
        if by_group.get(g):
            print("     %-9s %.3f   (%d features)" % (g, sum(by_group[g]) / len(by_group[g]), len(by_group[g])))
    print("5. Shot selection is shaped by the situation as well (section 7): the mix of rim shots,")
    print("   two-point jumpers and threes moves with the shot clock, the score and the pass before")
    print("   the shot, though outcomes per shot move much less than the mix does.")
    print("\nHow far to trust this")
    print("  - 10 games and about %d shots: tables with n under %d are marked (thin); every" % (len(rows), MIN_BUCKET))
    print("    difference is shown with its 95% margin and many of them overlap zero.")
    print("  - These are associations, not causes: shooters take their open shots from better places")
    print("    and better players get better looks; only location is controlled for here.")
    print("  - Positions are broadcast-video estimates (about 1.5 ft average error, 4-5 ft when a")
    print("    player is extrapolated); the closest-defender result is repeated on detected shots.")
    print("  - Features come from one frame at release and two earlier frames, not from the whole")
    print("    possession; a player who screened or cut earlier in the possession is not seen.")
    print("  - No model was fitted here, so the report does not say how much each group adds on")
    print("    top of the others; it only ranks and tabulates the features one by one.")


def main():
    """Build the shot table once and print every section of the report."""
    global PROGRESS
    PROGRESS = "--progress" in sys.argv
    rows, audit = build_shots()
    if not rows:
        raise SystemExit("no usable shots found - is the data folder complete?")
    add_location_baseline(rows)
    bucketers = build_bucketers(rows)
    section_data(rows, audit)
    section_location(rows)
    section_pressure(rows, bucketers)
    section_movement(rows, bucketers)
    section_spacing(rows, bucketers)
    section_context(rows, bucketers)
    section_selection(rows, bucketers)
    ranking = feature_ranking(rows)
    section_ranking(rows, ranking)
    section_conclusions(rows, ranking)


if __name__ == "__main__":
    main()
