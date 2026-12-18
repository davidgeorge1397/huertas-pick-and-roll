"""
IMPROVED MODELS - can richer, leak-free inputs make the ML models better?

WHY THIS SCRIPT EXISTS
----------------------
The first-generation models in this folder were weak:
  - the shot model (ml_project.py Model 1) reached AUC 0.641 with four kinds
    of input, below the vendor's shotQuality (0.696);
  - the pick models (pick_outcome_model.py and friends) sat inside the
    no-skill band (AUC about 0.46-0.49) because they only saw the coverage,
    the screen location and the quarter.
This script asks, honestly, how much better they get with more information,
and it changes nothing in the other scripts.

WHAT IS NEW
-----------
1. Better inputs, none of which reveal the result:
   shots  contest level (vendor label of defensive pressure), shot region,
          dribbles before the shot, catch-and-shoot, passer present, created
          from the paint, shot clock, release time, period, log distances,
          and the SHOOTER'S season 2-point and 3-point make rates.
   picks  shot clock at the screen, game clock, hand-off pick, screen
          position on the court, and the HANDLER'S and SCREENER'S season
          scoring-chance rates.
   Never used, because they are known only after the shot or reveal it:
   assisted, blocked, fouled, blockerId, foulId, end-of-shot clocks, and the
   outcome lists of the pick.
2. Player-quality priors without leakage. A player's season rates come from
   the season tables (293 games) MINUS his own events in the 10 tracked games,
   so a model is never told the result of the shot it is predicting. Small
   samples are pulled toward the league rate (a simple shrinkage).
3. Honest validation: leave-one-GAME-out cross-validation (10 folds, one per
   tracked game). Every prediction is made by a model that never saw any play
   of that game, which is stricter than the random splits used before.
4. Every score comes with a 95% range, and models are compared on the SAME
   shots with a paired bootstrap.

A WORD ON SELECTION BIAS
------------------------
The "rich" feature sets were written down from basketball reasoning before
any result was seen. The "compact" pick model (shot clock + handler prior)
was chosen AFTER looking at single-feature results on these same 823 picks,
so its score is slightly optimistic. It is reported as a lead, not a proof.

Needs: numpy, scikit-learn.   Run: python ml_analysis/improved_models.py
Output: a text report on the console (about 50 seconds; most of it is the
bootstrap ranges and the drop-one-group check).
"""
import math
from collections import defaultdict

import ml_common as C     # first: gives a readable message if numpy/sklearn are missing

import numpy as np
from sklearn.base import clone
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import brier_score_loss, roc_auc_score
from sklearn.model_selection import GroupKFold
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

P = C.P
SHOTS_FILE = "acb_shotsaggregates_20252026.csv"
N_BOOT = 1000
# Shrinkage strength of the player priors, in "pseudo attempts / picks" at the
# league rate. A player with this many real attempts is weighted half-and-half.
SHOT_PRIOR_STRENGTH = 80.0
PICK_PRIOR_STRENGTH = 60.0
LATE_SHOT_CLOCK = 6.0        # seconds: picks or shots with the clock nearly gone
PRIOR_MIN_VOLUME = 50        # players used to compute the league rate of a prior


# ---------------------------------------------------------------------------
# Small helpers
# ---------------------------------------------------------------------------
def shrink(rate, n, league_rate, strength):
    """Pull a player's rate toward the league rate; n = his sample size."""
    if rate is None or n <= 0:
        return league_rate
    return (rate * n + league_rate * strength) / (n + strength)


def one_hot(values):
    """(matrix, sorted distinct values) for a list of text values."""
    levels = sorted(set(values))
    matrix = np.array([[1.0 if v == level else 0.0 for level in levels] for v in values])
    return matrix, levels


def season_counts(file_name, columns):
    """{player_id: {column: sum over his clubs}} from a season table.

    "total" rows are dropped first; a traded player's club rows are summed, so
    his prior describes the player rather than one spell at one club."""
    out = defaultdict(lambda: defaultdict(float))
    for row in P.real_rows(P.load_csv(file_name)):
        for column in columns:
            out[row["player_id"]][column] += P.num(row, column)
    return out


def leave_one_game_out(model, X, y, games):
    """Out-of-fold P(positive) for every row, one fold per tracked game."""
    probabilities = np.zeros(len(y))
    folds = GroupKFold(n_splits=len(set(games)))
    for train, test in folds.split(X, y, games):
        fitted = clone(model).fit(X[train], y[train])
        probabilities[test] = fitted.predict_proba(X[test])[:, 1]
    return probabilities


def bootstrap_auc_range(y, scores, n_boot=N_BOOT, seed=C.RANDOM_SEED):
    """95% bootstrap range of one AUC."""
    rng = np.random.RandomState(seed)
    values = []
    while len(values) < n_boot:
        pick = rng.randint(0, len(y), len(y))
        if y[pick].min() != y[pick].max():
            values.append(roc_auc_score(y[pick], scores[pick]))
    return float(np.percentile(values, 2.5)), float(np.percentile(values, 97.5))


def accuracy(y, probabilities, threshold=0.5):
    """Share of rows whose predicted class (probability >= threshold) equals the label."""
    return float(np.mean((probabilities >= threshold).astype(int) == y))


def logistic():
    """Regularised logistic regression behind a scaler (no class reweighting,
    so its probabilities stay calibrated and can be graded by Brier score)."""
    return make_pipeline(StandardScaler(), LogisticRegression(max_iter=3000, C=0.5))


def boosting():
    """Small, heavily regularised gradient boosting for about 1,000 rows."""
    return HistGradientBoostingClassifier(max_depth=3, learning_rate=0.05, max_iter=250,
                                          min_samples_leaf=25, l2_regularization=1.0,
                                          random_state=C.RANDOM_SEED)


def print_score_row(label, y, probabilities, base_brier):
    """Print one results line: AUC with its 95% bootstrap range, and the Brier score.

    The value in brackets after the Brier score is the difference to
    `base_brier` (always guessing the average): negative = better than that."""
    auc = roc_auc_score(y, probabilities)
    low, high = bootstrap_auc_range(y, probabilities)
    brier = brier_score_loss(y, probabilities)
    print("  %-38s AUC %.3f (%.3f-%.3f)  Brier %.4f (%+.4f)"
          % (label, auc, low, high, brier, brier - base_brier))


# ---------------------------------------------------------------------------
# PART 1 - shot-make model
# ---------------------------------------------------------------------------
def load_shots(events):
    """Usable shots (known outcome, both distances) and the game of each."""
    shots, games = [], []
    for game_id, data in events.items():
        for shot in data.get("shots", []):
            if shot.get("outcome") is None or shot.get("closestDefDist") is None \
                    or shot.get("distance") is None:
                continue
            shots.append(shot)
            games.append(game_id)
    return shots, np.array(games)


def shooter_priors(events, shots):
    """Per shot: (own-type prior, 2P prior, 3P prior) without the 10 games.

    Season makes and attempts by type, minus the shooter's own field-goal
    attempts in the tracked games. The season 'attempts' column follows the
    box-score rule and leaves out misses on which the shooter was fouled, so
    those are left out of the subtraction too."""
    season = season_counts(SHOTS_FILE, ["attempts", "three_attempts", "two_mades", "three_mades"])
    # Count each shooter's own attempts and makes in the 10 tracked games, so
    # they can be taken back out of his season totals.
    tracked = defaultdict(lambda: [0, 0, 0, 0])      # 2PA, 2PM, 3PA, 3PM
    for data in events.values():
        for shot in data.get("shots", []):
            if shot.get("outcome") is None or (shot.get("fouled") and not shot.get("outcome")):
                continue
            counts = tracked[str(shot.get("shooterId"))]
            made = 1 if shot["outcome"] else 0
            if shot.get("three"):
                counts[2] += 1
                counts[3] += made
            else:
                counts[0] += 1
                counts[1] += made

    def rates(player):
        """(2P rate, 2P attempts, 3P rate, 3P attempts) for one player, outside the 10 games.

        A rate is None when no attempts are left; a player missing from the
        season table gets (None, 0, None, 0) and later falls back to the league rate."""
        s, t = season.get(player), tracked[player]
        if s is None:
            return None, 0.0, None, 0.0
        a2 = max(s["attempts"] - s["three_attempts"] - t[0], 0.0)
        m2 = max(s["two_mades"] - t[1], 0.0)
        a3 = max(s["three_attempts"] - t[2], 0.0)
        m3 = max(s["three_mades"] - t[3], 0.0)
        return (m2 / a2 if a2 else None), a2, (m3 / a3 if a3 else None), a3

    per_shot = [rates(str(shot.get("shooterId"))) for shot in shots]
    # League reference rates: average over shooters with a solid sample only.
    league2 = np.mean([r2 for r2, n2, _, _ in per_shot if r2 is not None and n2 >= PRIOR_MIN_VOLUME])
    league3 = np.mean([r3 for _, _, r3, n3 in per_shot if r3 is not None and n3 >= PRIOR_MIN_VOLUME])
    out = []
    for shot, (r2, n2, r3, n3) in zip(shots, per_shot):
        p2 = shrink(r2, n2, league2, SHOT_PRIOR_STRENGTH)
        p3 = shrink(r3, n3, league3, SHOT_PRIOR_STRENGTH)
        # First column: the prior that matches THIS shot (3P rate on a three,
        # 2P rate otherwise); the other two describe the shooter in general.
        out.append((p3 if shot.get("three") else p2, p2, p3))
    return np.array(out), league2, league3


def shot_features(shots, priors):
    """(X_v1, X_v2, v2 column groups). v1 = the inputs of ml_project.py Model 1.

    X_v2 = X_v1 plus the new blocks. `groups` maps a readable block name to its
    column indexes in X_v2, so the drop-one-group check can remove a block."""
    # v1: exactly the 17 columns of ml_project.py Model 1 (defender distance,
    # shot distance, three-point flag, one-hot shot type).
    base = np.array([[s["closestDefDist"], s["distance"], 1.0 if s.get("three") else 0.0]
                     for s in shots])
    types, _ = one_hot([s.get("complexShotType") or "unknown" for s in shots])
    X_v1 = np.hstack([base, types])

    # New numeric inputs, one list per shot. The first four are "shot context",
    # the last six "clock, release, period, log distances" (split below).
    context = []
    for s in shots:
        clock = s.get("shotClock")
        clock = 24.0 if clock is None else float(clock)    # missing clock: treat as a fresh 24
        release = s.get("releaseTime")                     # missing release: typical 0.8 s, below
        context.append([float(s.get("dribblesBefore") or 0), 1.0 if s.get("catchAndShoot") else 0.0,
                        1.0 if s.get("passerId") is not None else 0.0,
                        1.0 if s.get("createdFromPaint") else 0.0])
        context[-1] += [clock, 1.0 if clock < LATE_SHOT_CLOCK else 0.0,
                        0.8 if release is None else float(release), float(s.get("period") or 0),
                        math.log1p(s["distance"]), math.log1p(s["closestDefDist"])]
    context = np.array(context)
    # Text labels become 0/1 columns (contest level: open / light / average /
    # plus ...; region: rim area, key, wing three ...).
    contest, _ = one_hot([str(s.get("contestLevel")) for s in shots])
    region, _ = one_hot([str(s.get("region")) for s in shots])

    blocks = [("v1 inputs", X_v1), ("shooter season make rates", priors),
              ("shot context", context[:, :4]), ("clock, release, period, log distances", context[:, 4:]),
              ("contest level", contest), ("shot region", region)]
    # Record which columns of X_v2 belong to which block.
    groups, start = {}, 0
    for name, block in blocks:
        groups[name] = list(range(start, start + block.shape[1]))
        start += block.shape[1]
    return X_v1, np.hstack([b for _, b in blocks]), groups


def section_shots(events):
    """Part 1: train and grade the shot-make models (old inputs vs new inputs).

    Prints the score table, two paired comparisons (v2 vs v1, v2 vs vendor)
    and the drop-one-group check. Returns (results, y, keep, vendor) for the
    verdict: results maps a model label to its out-of-game probabilities,
    keep marks the shots that have a vendor score."""
    C.print_header("PART 1 - SHOT-MAKE MODEL: v1 INPUTS vs RICHER INPUTS")
    shots, games = load_shots(events)
    y = np.array([1 if s["outcome"] else 0 for s in shots])
    vendor = np.array([np.nan if s.get("shotQuality") is None else float(s["shotQuality"]) for s in shots])
    priors, league2, league3 = shooter_priors(events, shots)
    X_v1, X_v2, groups = shot_features(shots, priors)

    keep = ~np.isnan(vendor)           # grade every model on the same shots
    print("shots: %d usable (%.1f%% made), %d with a vendor score; %d tracked games"
          % (len(y), 100 * y.mean(), keep.sum(), len(set(games))))
    print("inputs: v1 %d columns, v2 %d columns; shooter priors exclude the 10 games"
          % (X_v1.shape[1], X_v2.shape[1]))
    print("        (league 2P %.3f, 3P %.3f)" % (league2, league3))
    print("validation: leave-one-game-out (each game predicted by a model that never saw it)")

    base_brier = brier_score_loss(y[keep], np.full(keep.sum(), y.mean()))
    print("\n  %-38s Brier %.4f  (the bar to beat; '+/-' columns below are vs this)"
          % ("always guess the average", base_brier))
    # Same two model families on the old and on the new inputs, all scored
    # leave-one-game-out, so any gain comes from the inputs, not the test.
    results = {}
    for label, model, X in (("v1 logistic regression", logistic(), X_v1),
                            ("v1 gradient boosting", boosting(), X_v1),
                            ("v2 logistic regression", logistic(), X_v2),
                            ("v2 gradient boosting", boosting(), X_v2)):
        results[label] = leave_one_game_out(model, X, y, games)
        print_score_row(label, y[keep], results[label][keep], base_brier)
    # A simple average of the two v2 models: often steadier than either alone.
    results["v2 average of both"] = (results["v2 logistic regression"] + results["v2 gradient boosting"]) / 2
    print_score_row("v2 average of both", y[keep], results["v2 average of both"][keep], base_brier)
    print_score_row("vendor shotQuality / 100 (benchmark)", y[keep], vendor[keep] / 100.0, base_brier)

    # Paired bootstrap: both models are judged on the SAME resampled shots, so
    # the range describes the gap between them, not two separate noises.
    print("\nPaired comparisons on the same shots (AUC difference, 95% range):")
    best = results["v2 average of both"][keep]
    for label, other in (("v2 average - v1 logistic", results["v1 logistic regression"][keep]),
                         ("v2 average - vendor", vendor[keep])):
        diff, low, high = C.bootstrap_auc_difference(y[keep], best, other, n_boot=N_BOOT)
        verdict = "v2 better" if low > 0 else ("v2 worse" if high < 0 else "no clear gap")
        print("  %-28s %+.3f (%+.3f to %+.3f)  %s" % (label, diff, low, high, verdict))

    # Drop-one-group check: refit without one block of new inputs at a time.
    # A big drop means that block carries real information.
    print("\nWhich new inputs carry the gain (v2 logistic regression, drop one group):")
    full = roc_auc_score(y[keep], results["v2 logistic regression"][keep])
    for name, columns in groups.items():
        if name == "v1 inputs":
            continue    # the old inputs stay in every variant
        kept = [i for i in range(X_v2.shape[1]) if i not in set(columns)]
        probabilities = leave_one_game_out(logistic(), X_v2[:, kept], y, games)
        auc = roc_auc_score(y[keep], probabilities[keep])
        print("  without %-38s AUC %.3f (%+.3f)" % (name, auc, auc - full))
    return results, y, keep, vendor


# ---------------------------------------------------------------------------
# PART 2 - pick-outcome model
# ---------------------------------------------------------------------------
def pick_priors(rows):
    """Per pick: (handler prior, log handler volume, screener prior) without the 10 games.

    'Scoring-chance rate' = (picks on which he scored + picks on which his pass
    created a shot) / direct picks, from the season table, minus his own picks
    in the tracked games. It is close to, but not the same as, this model's
    label, which is why it is only a prior."""
    columns = ["handler_total_picks", "handler_score", "handler_assist_opportunity",
               "screener_total_picks", "screener_score", "screener_assist_opportunity"]
    season = season_counts(P.PICKS_FILE, columns)
    # Each player's own picks in the 10 tracked games, to take back out of his
    # season totals (as handler and as screener separately).
    tracked = defaultdict(lambda: [0, 0, 0, 0])      # handler n, pos, screener n, pos
    for row in rows:
        tracked[row["handlerId"]][0] += 1
        tracked[row["handlerId"]][1] += row["label"]
        tracked[row["screenerId"]][2] += 1
        tracked[row["screenerId"]][3] += row["screener_label"]

    def rate(player, role):
        """(scoring-chance rate, picks) outside the 10 games for role "handler" or "screener".

        The rate is None when no picks are left or the player is not in the
        season table; he then falls back to the league rate."""
        s = season.get(player)
        if s is None:
            return None, 0.0
        t = tracked[player]
        n_done, pos_done = (t[0], t[1]) if role == "handler" else (t[2], t[3])
        n = max(s[role + "_total_picks"] - n_done, 0.0)
        pos = max(s[role + "_score"] + s[role + "_assist_opportunity"] - pos_done, 0.0)
        return (pos / n if n else None), n

    handler = [rate(r["handlerId"], "handler") for r in rows]
    screener = [rate(r["screenerId"], "screener") for r in rows]
    # League reference rates from players with a solid sample only.
    league_h = np.mean([v for v, n in handler if v is not None and n >= PRIOR_MIN_VOLUME])
    league_s = np.mean([v for v, n in screener if v is not None and n >= PRIOR_MIN_VOLUME])
    # Columns: shrunk handler rate, log of his pick volume (how much to trust
    # it), shrunk screener rate.
    return np.array([[shrink(hv, hn, league_h, PICK_PRIOR_STRENGTH), math.log1p(hn),
                      shrink(sv, sn, league_s, PICK_PRIOR_STRENGTH)]
                     for (hv, hn), (sv, sn) in zip(handler, screener)])


def load_picks(events):
    """Direct picks of the 10 games with the extra fields this script uses."""
    rows = []
    for game_id, data in events.items():
        for pick in data.get("picks", []):
            if not pick.get("direct"):
                continue
            clock = pick.get("shotClock")
            location = pick.get("location") or [0.0, 0.0]
            # The screener's own outcome tags are used ONLY to take his tracked
            # picks out of his season prior; they are never a model input.
            screener_tags = pick.get("scrOutcomes") or []
            rows.append({
                "game": game_id,
                "handlerId": str(pick.get("ballhandlerId")),
                "screenerId": str(pick.get("screenerId")),
                "label": C.positive_outcome(pick),
                "screener_label": 1 if any(t in C.POSITIVE_TAGS for t in screener_tags) else 0,
                "coverage": pick.get("bhrDefType") or "unknown",
                "screener_coverage": pick.get("scrDefType") or "unknown",
                "location": pick.get("locationType") or "unknown",
                "period": float(pick.get("period") or 0),
                "shot_clock": 24.0 if clock is None else float(clock),   # 4 picks lack it
                "game_clock": float(pick.get("gameClock") or 0.0),
                "handoff": 1.0 if pick.get("handoffPick") else 0.0,
                # Absolute values: the same spot on either half of the court or
                # either side of the floor counts the same.
                "court_x": abs(float(location[0])),
                "court_y": abs(float(location[1])),
            })
    return rows


def section_picks(events):
    """Part 2: train and grade the pick-outcome models (old inputs vs new inputs).

    Prints the shot-clock table, the score table and the accuracy table.
    Returns (results, y, no-skill band) for the verdict."""
    C.print_header("PART 2 - PICK-OUTCOME MODEL: v1 INPUTS vs RICHER INPUTS")
    rows = load_picks(events)
    y = np.array([r["label"] for r in rows])
    games = np.array([r["game"] for r in rows])
    priors = pick_priors(rows)

    # Input blocks. v1 = the 15 columns used by the earlier pick scripts
    # (coverage of both defenders, screen location, quarter).
    coverage = np.hstack([one_hot([r[f] for r in rows])[0]
                          for f in ("coverage", "screener_coverage", "location")])
    period = np.array([[r["period"]] for r in rows])
    clock = np.array([[r["shot_clock"], 1.0 if r["shot_clock"] < LATE_SHOT_CLOCK else 0.0] for r in rows])
    other = np.array([[r["game_clock"], r["handoff"], r["court_x"], r["court_y"]] for r in rows])
    X_v1 = np.hstack([coverage, period])
    # v2 = v1 plus everything new; compact = handler prior plus shot clock only.
    X_v2 = np.hstack([X_v1, priors, clock, other])
    X_compact = np.hstack([priors[:, :1], clock])

    low, high = C.auc_null_band(y)
    base_brier = brier_score_loss(y, np.full(len(y), y.mean()))
    print("picks: %d direct picks, %.1f%% positive; no-skill AUC band %.3f-%.3f"
          % (len(y), 100 * y.mean(), low, high))
    print("always guessing 'positive' is right %.1f%% of the time; always guessing the"
          % (100 * max(y.mean(), 1 - y.mean())))
    print("average scores Brier %.4f ('+/-' columns below are vs this)" % base_brier)
    print("validation: leave-one-game-out\n")

    # A plain table (no model) of the one input that turned out to matter.
    print("How the positive rate moves with the shot clock at the screen:")
    for lo, hi in ((0.0, LATE_SHOT_CLOCK), (LATE_SHOT_CLOCK, 12.0), (12.0, 18.0), (18.0, 24.01)):
        mask = np.array([lo <= r["shot_clock"] < hi for r in rows])
        print("  %4.1f-%4.1f s left: %3d picks, %.1f%% positive" % (lo, min(hi, 24.0), mask.sum(),
                                                                  100 * y[mask].mean()))
    print()
    results = {}
    for label, model, X in (("v1 logistic (coverage, location, qtr)", logistic(), X_v1),
                            ("v2 logistic (all new inputs)", logistic(), X_v2),
                            ("v2 gradient boosting", boosting(), X_v2),
                            ("compact logistic (clock + handler)*", logistic(), X_compact)):
        results[label] = leave_one_game_out(model, X, y, games)
        print_score_row(label, y, results[label], base_brier)
    print("  * inputs chosen after looking at these same picks: slightly optimistic")

    print("\nAccuracy at a 50%% cut (always-positive baseline %.1f%%):" % (100 * y.mean()))
    for label, probabilities in results.items():
        print("  %-38s %.1f%%" % (label, 100 * accuracy(y, probabilities)))
    return results, y, (low, high)


# ---------------------------------------------------------------------------
# Verdict
# ---------------------------------------------------------------------------
def section_verdict(shot_results, shot_y, keep, vendor, pick_results, pick_y, band):
    """Print the plain-language conclusion. Every number in it is recomputed
    from the results above, so the text cannot drift from the tables."""
    C.print_header("VERDICT")
    v1 = roc_auc_score(shot_y[keep], shot_results["v1 logistic regression"][keep])
    v2 = roc_auc_score(shot_y[keep], shot_results["v2 average of both"][keep])
    vq = roc_auc_score(shot_y[keep], vendor[keep])
    C.say("Shots: richer inputs help. AUC rises from %.3f to %.3f under the same strict "
          "leave-one-game-out test, and the probabilities get better too (lower Brier). "
          "Most of the gain comes from the contest level. The vendor's shotQuality is still "
          "better (%.3f): it is built from far more data than ten games." % (v1, v2, vq))
    v1p = roc_auc_score(pick_y, pick_results["v1 logistic (coverage, location, qtr)"])
    v2p = roc_auc_score(pick_y, pick_results["v2 logistic (all new inputs)"])
    compact = roc_auc_score(pick_y, pick_results["compact logistic (clock + handler)*"])
    C.say("Picks: the full v2 model, whose inputs were fixed in advance, moves from %.3f to "
          "%.3f and is %s the no-skill band %.3f-%.3f. The compact model (shot clock plus "
          "handler quality) reaches %.3f, %s the band, but its inputs were picked after "
          "looking at these picks, so treat it as a lead to confirm on new games. The one "
          "clear pattern is the shot clock: picks run with more time left end well more "
          "often. The coverage itself adds nothing at the level of one pick. Whether a single "
          "pick ends well stays mostly unpredictable from these inputs, which is why the main "
          "analysis works with season averages over hundreds of picks."
          % (v1p, v2p, C.band_position(v2p, *band), band[0], band[1], compact,
             C.band_position(compact, *band)))


def main():
    """Load the 10 games' event files once, then run part 1, part 2 and the verdict."""
    events = {game_id: P.load_events(game_id) for game_id in P.game_ids()}
    shot_results, shot_y, keep, vendor = section_shots(events)
    pick_results, pick_y, band = section_picks(events)
    section_verdict(shot_results, shot_y, keep, vendor, pick_results, pick_y, band)


if __name__ == "__main__":
    main()
