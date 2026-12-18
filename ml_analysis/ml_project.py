"""
ML COMPANION ANALYSIS - two machine-learning checks on the questions answered
by analysis/project.py. Kept in its own folder so the original script stays
stdlib-only and runnable on a bare machine.

Needs: numpy, scikit-learn  (pip install numpy scikit-learn)

WHAT THIS SCRIPT DOES
---------------------
MODEL 1 - Can we build a better shot-make model than the vendor's?
  The data ships a ready-made "shotQuality" score for every shot. Here we
  TRAIN our own shot-make classifiers (logistic regression and gradient
  boosting) from shot-level features - defender distance, shot distance,
  three-point flag, shot type - on the 10 tracked games, and grade them and
  the vendor score on the same held-out shots (AUC and Brier score), with an
  estimate of how uncertain each number is.

MODEL 2 - How much of the "switch" penalty is just noise?
  project.py step 3B.4 compares each ball handler's points per pick (PPP)
  against a switch with his own season PPP. Players with few picks against a
  switch have noisy deltas, and the most extreme delta in a group of 26 is
  usually partly luck. Empirical-Bayes shrinkage pulls every delta toward
  the group mean by the amount its sampling noise deserves, and the script
  shows how much of the subject's delta survives.

HOW THE EMPIRICAL-BAYES STEP WORKS (Model 2)
--------------------------------------------
For each handler i:
  raw_i  = PPP against switch - season PPP            (his raw delta)
  v_i    = sampling variance of raw_i. From the same formula as
           points_per_pick_se() in project.py: PPP*(2-PPP)*(1/n_switch - 1/n_all)
  The delta spread across handlers has two parts: real differences between
  handlers (tau2) and sampling noise (v_i):
  tau2   = max( variance(raw) - mean(v_i), 0 )
  w_i    = tau2 / (tau2 + v_i)                 weight on the handler's own number
  shrunk = group_mean + w_i * (raw_i - group_mean)
A handler with a noisy delta (large v_i) gets a small w_i and is pulled hard
toward the group mean. If tau2 is 0, the data show no real differences between
handlers at all and everyone collapses to the group mean.
The v_i rest on the p*(2-p) variance assumption, which is only approximate,
so the script also prints a sensitivity table that rescales every v_i.

HOW THE SCRIPT IS ORGANISED (read top to bottom)
------------------------------------------------
  build_shot_dataset        assemble the shot-level training table
  section_shot_model        train Model 1, compare it with the vendor score
  empirical_bayes           the shrinkage arithmetic, as a small function
  section_shrinkage_model   compute Model 2 from the aggregate picks table
  main()                    run both sections in order

Shared code (file paths, subject, thresholds, loaders, AUC helpers) comes
from ml_common.py and, through it, from analysis/project.py.

Run:  python ml_analysis/ml_project.py
Output: a text report on the console (takes roughly 5-15 seconds).
"""
import ml_common as C     # first: gives a readable message if numpy/sklearn are missing

import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import brier_score_loss, roc_auc_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

P = C.P
TEST_FRACTION = 0.30
# Rescaling factors applied to the assumed sampling variance in the Model 2
# sensitivity table (1.00 = the formula as written).
VARIANCE_SCALES = (0.6, 0.75, 1.0, 1.25, 1.5)


# ---------------------------------------------------------------------------
# MODEL 1 - shot-make probability model, trained from raw shot-level features
# ---------------------------------------------------------------------------
def build_shot_dataset():
    """Collect every usable shot of the 10 tracked games into model-ready arrays.

    Features (the things a coach can see or control):
      def_dist   closestDefDist, feet to the nearest defender at the shot
      dist       distance, feet from the hoop
      three      1 for a three-point attempt, else 0
      type_*     complexShotType, one 0/1 column per shot type

    A shot is skipped when its outcome (made or missed) is unknown or when the
    defender distance or shot distance is missing: a model cannot learn from,
    or be graded on, a shot without a label or without its features.

    The vendor's shotQuality (a 0-100 score) is kept SEPARATELY and is never a
    feature, so the comparison below is "our model vs their number", not "our
    model trained on their number".

    Returns (X, y, vendor_quality, feature_names, counts):
      X               float array, one row per usable shot
      y               1 = made, 0 = missed
      vendor_quality  float array parallel to y; nan where the vendor gave none
      feature_names   one name per column of X
      counts          (shots in the files, no outcome, missing a feature)"""
    shots = []
    n_in_files = n_no_outcome = n_no_feature = 0
    for game_id in P.game_ids():
        for shot in P.load_events(game_id).get("shots", []):
            n_in_files += 1
            if shot.get("outcome") is None:
                n_no_outcome += 1
                continue
            def_dist = shot.get("closestDefDist")
            dist = shot.get("distance")
            if def_dist is None or dist is None:
                n_no_feature += 1
                continue
            vendor = shot.get("shotQuality")
            shots.append({
                "def_dist": def_dist,
                "dist": dist,
                "three": 1.0 if shot.get("three") else 0.0,
                "shot_type": shot.get("complexShotType") or "unknown",
                "made": 1 if shot["outcome"] else 0,
                "vendor": float(vendor) if vendor is not None else float("nan"),
            })

    if not shots:
        raise SystemExit("no usable shots found - is the data folder complete?")

    shot_types = sorted({shot["shot_type"] for shot in shots})
    feature_names = ["def_dist", "dist", "three"] + ["type_" + name for name in shot_types]
    X = np.array([[shot["def_dist"], shot["dist"], shot["three"]]
                  + [1.0 if shot["shot_type"] == name else 0.0 for name in shot_types]
                  for shot in shots])
    y = np.array([shot["made"] for shot in shots])
    vendor_quality = np.array([shot["vendor"] for shot in shots])
    return X, y, vendor_quality, feature_names, (n_in_files, n_no_outcome, n_no_feature)


def paired_verdict(low, high):
    """Plain-English reading of a 95% range for an AUC difference."""
    if low > 0:
        return "first better"
    if high < 0:
        return "second better"
    return "no clear gap"


def section_shot_model():
    """Train and grade our own shot-make models next to the vendor's score."""
    C.print_header("MODEL 1 - LEARNED SHOT-MAKE PROBABILITY MODEL")
    print("Training on shot-level features from the 10 tracked games (defender\n"
          "distance, shot distance, three-point flag, shot type) and grading the\n"
          "result against the vendor's pre-computed 'shotQuality' on the same shots.")

    X, y, vendor_quality, feature_names, counts = build_shot_dataset()
    n_in_files, n_no_outcome, n_no_feature = counts
    print("\nshots in the event files          : %d" % n_in_files)
    print("  skipped, outcome unknown        : %d" % n_no_outcome)
    print("  skipped, distance data missing  : %d" % n_no_feature)
    print("usable shots                      : %d  (%.1f%% made)" % (len(y), 100 * y.mean()))
    print(C.wrap_names("feature columns (%d)" % len(feature_names), feature_names))

    # Hold out 30% of the shots as a test set that the models never see in
    # training. stratify=y keeps the made/missed ratio the same in both parts.
    X_train, X_test, y_train, y_test, _, vendor_test = train_test_split(
        X, y, vendor_quality, test_size=TEST_FRACTION, random_state=C.RANDOM_SEED, stratify=y)

    # Model A: logistic regression - a weighted sum of the features squeezed
    # through a sigmoid into a probability. The scaler gives the columns equal
    # footing, so the coefficients printed below are comparable in size.
    logreg = make_pipeline(StandardScaler(), LogisticRegression(max_iter=1000))
    logreg.fit(X_train, y_train)
    logreg_probs = logreg.predict_proba(X_test)[:, 1]

    # Model B: gradient boosting - a sequence of small trees, each one fitted to
    # the errors of the trees before it. Can capture interactions (for example
    # "distance matters less on a dunk") at the cost of being harder to read.
    # The settings are the shared recipe in ml_common.py (same as the other
    # scripts use), so they cannot drift apart.
    gbm = C.make_gradient_boosting()
    gbm.fit(X_train, y_train)
    gbm_probs = gbm.predict_proba(X_test)[:, 1]

    # The vendor score runs 0-100; dividing by 100 reads it as a make
    # probability, which is how a quality score of this kind is meant to be
    # used. Shots without a vendor score are left out of ALL comparisons below
    # (not given a made-up value), so every model is graded on the same shots.
    has_vendor = ~np.isnan(vendor_test)
    n_without_vendor = int((~has_vendor).sum())
    y_eval = y_test[has_vendor]
    candidates = [("logistic regression (ours)", logreg_probs[has_vendor]),
                  ("gradient boosting (ours)", gbm_probs[has_vendor])]
    if has_vendor.any():
        candidates.append(("vendor shotQuality / 100", vendor_test[has_vendor] / 100.0))

    # Two complementary scores:
    #   AUC    how well the model RANKS makes above misses. 0.5 = guessing,
    #          1.0 = perfect. It ignores whether the probabilities are sized
    #          correctly.
    #   Brier  mean squared gap between the predicted probability and the 0/1
    #          result. 0 = perfect, lower is better. It rewards well-sized
    #          probabilities and punishes confident mistakes.
    # "+/-" is the approximate 95% margin of the AUC (Hanley-McNeil standard
    # error x 1.96): differences smaller than it are not meaningful.
    n_pos = int(y_eval.sum())
    n_neg = len(y_eval) - n_pos
    base_brier = brier_score_loss(y_eval, np.full(len(y_eval), y_train.mean()))
    print("\n-- Held-out test shots (n=%d, %d made%s) --" % (
        len(y_eval), n_pos,
        "; %d test shots had no vendor score and were left out" % n_without_vendor
        if n_without_vendor else ""))
    print("%-28s %7s %7s %20s" % ("model", "AUC", "+/-", "Brier (lower better)"))
    briers = {}
    for label, probs in candidates:
        auc = roc_auc_score(y_eval, probs)
        margin = 1.96 * C.auc_standard_error(auc, n_pos, n_neg)
        briers[label] = brier_score_loss(y_eval, probs)
        print("%-28s %7.3f %7.3f %20.3f" % (label, auc, margin, briers[label]))
    print("%-28s %7s %7s %20.3f" % ("always predict the base rate", "0.500", "-", base_brier))

    # Are the AUC differences real? Resample the test shots 1000 times and
    # score both models on every resample (paired comparison).
    print("\nAUC differences with a 95% bootstrap range (first minus second):")
    short_names = ["logistic reg.", "grad. boosting", "vendor score"]
    pairs = [(0, 1), (0, 2), (1, 2)] if len(candidates) == 3 else [(0, 1)]
    verdicts = {}
    for first, second in pairs:
        diff, low, high = C.bootstrap_auc_difference(y_eval, candidates[first][1], candidates[second][1])
        verdicts[(first, second)] = (diff, low, high)
        print("  %-14s - %-14s %+.3f  [%+.3f, %+.3f]  %s" % (
            short_names[first], short_names[second], diff, low, high, paired_verdict(low, high)))

    # Which features do the models lean on? Printed so the score table is not
    # the only thing a reader has to trust.
    coefficients = logreg.named_steps["logisticregression"].coef_[0]
    print("\nLogistic regression coefficients (standardised: one unit = one standard\n"
          "deviation of that column; sign = direction), largest first:")
    for name, coef in sorted(zip(feature_names, coefficients), key=lambda item: -abs(item[1])):
        print("  %-20s %+.3f" % (name, coef))

    print("\nGradient boosting feature importances (share of the splitting work):")
    for name, importance in sorted(zip(feature_names, gbm.feature_importances_), key=lambda item: -item[1]):
        print("  %-20s %.3f" % (name, importance))

    print("\nINTERPRETATION")
    if len(candidates) == 3:
        lr_vs_vendor = verdicts[(0, 2)]
        gbm_vs_vendor = verdicts[(1, 2)]
        for label, (diff, low, high) in (("logistic regression", lr_vs_vendor),
                                         ("gradient boosting", gbm_vs_vendor)):
            if low > 0:
                outcome = "ranks shots better than"
            elif high < 0:
                outcome = "ranks shots worse than"
            else:
                outcome = "cannot be told apart from"
            print("  Our %s %s the vendor score" % (label, outcome))
            print("    (AUC difference %+.3f, 95%% range %+.3f to %+.3f)." % (diff, low, high))
        if lr_vs_vendor[2] < 0 and gbm_vs_vendor[2] < 0:
            print("  So training our own model from these few features does not add value\n"
                  "  over the shipped shotQuality field. That is not surprising: the vendor\n"
                  "  score can draw on more information than the four kinds used here.")
        elif lr_vs_vendor[1] > 0 or gbm_vs_vendor[1] > 0:
            print("  At least one of our models ranks shots better than the shipped score.")
        else:
            print("  Nothing here shows our own model adding accuracy; the shipped score is\n"
                  "  the simpler choice.")
    for label, probs in candidates:
        if briers[label] >= base_brier - 0.001:
            C.say("By Brier score, %s is no better than always guessing the base "
                  "rate (%.3f vs %.3f): its ranking may be fine, but its probabilities "
                  "add nothing." % (label, briers[label], base_brier))
    C.say("Caveat: one split of %d test shots is a small sample. The +/- column "
          "shows how far an AUC can move by chance alone." % len(y_eval))


# ---------------------------------------------------------------------------
# MODEL 2 - empirical-Bayes shrinkage of the switch-coverage effect
# ---------------------------------------------------------------------------
def empirical_bayes(raw_deltas, sampling_variances):
    """Shrink noisy per-handler deltas toward the group mean.

    raw_deltas          numpy array, one raw delta per handler
    sampling_variances  numpy array, the sampling variance v_i of each delta

    Returns (group_mean, spread, tau2, weights, shrunk):
      group_mean  plain average of the raw deltas
      spread      variance of the raw deltas across handlers
      tau2        the part of the spread that is NOT sampling noise, floored at 0
      weights     w_i = tau2 / (tau2 + v_i), the weight on each handler's own delta
      shrunk      group_mean + w_i * (raw_i - group_mean)
    See the module docstring for the reasoning."""
    group_mean = float(raw_deltas.mean())
    spread = float(raw_deltas.var(ddof=1))
    tau2 = max(spread - float(sampling_variances.mean()), 0.0)
    denominator = tau2 + sampling_variances
    weights = np.where(denominator > 0, tau2 / np.where(denominator > 0, denominator, 1.0), 0.0)
    shrunk = group_mean + weights * (raw_deltas - group_mean)
    return group_mean, spread, tau2, weights, shrunk


def collect_switch_deltas(pick_rows):
    """Return (rows, raw_deltas, sampling_variances) for the peer group.

    A peer is a handler with at least P.PEER_MIN_PICKS direct picks this season
    (the same cut project.py uses). To get a delta he also needs at least
    P.PEER_COVERAGE_MIN_PICKS picks against a switch - below that, even the raw
    number is too thin to shrink meaningfully.
      raw delta = PPP against switch - season PPP
      variance  = project.py's points_per_pick_se(season PPP, n_switch, n_all)**2
    Handlers whose variance cannot be computed (zero PPP) are left out."""
    kept_rows, deltas, variances = [], [], []
    for row in pick_rows:
        n_total = P.num(row, "handler_total_picks")
        if n_total < P.PEER_MIN_PICKS:
            continue
        n_switch = P.num(row, "handler_picks_vs_switch")
        ppp_switch = P.to_float(row.get("handler_points_per_pick_vs_switch"))
        ppp_season = P.to_float(row.get("handler_ppp"))
        if n_switch < P.PEER_COVERAGE_MIN_PICKS or ppp_switch is None or not ppp_season:
            continue
        standard_error = P.points_per_pick_se(ppp_season, n_switch, n_total)
        if standard_error != standard_error:      # nan
            continue
        kept_rows.append(row)
        deltas.append(ppp_switch - ppp_season)
        variances.append(standard_error ** 2)
    return kept_rows, np.array(deltas), np.array(variances)


def section_shrinkage_model():
    """Compute Model 2 from the season picks table and print the result."""
    C.print_header("MODEL 2 - EMPIRICAL-BAYES SHRINKAGE OF THE SWITCH EFFECT")
    print("project.py step 3B.4 compares each handler's points per pick (PPP)\n"
          "against a switch with his own season PPP, and warns that the sample is\n"
          "moderate and the exact size should be re-checked. Here every handler's\n"
          "delta is shrunk toward the group mean by the amount its sampling noise\n"
          "deserves (method: see the docstring at the top of this file).")

    pick_rows = P.real_rows(P.load_csv(P.PICKS_FILE))
    rows, raw_deltas, variances = collect_switch_deltas(pick_rows)
    subject = P.subject_row(pick_rows)
    print("\npeers: handlers with >= %d direct picks and >= %d picks against a switch: %d"
          % (P.PEER_MIN_PICKS, P.PEER_COVERAGE_MIN_PICKS, len(rows)))
    if len(rows) < 3:
        print("Too few peers to estimate the spread between handlers. Stopping.")
        return

    group_mean, spread, tau2, weights, shrunk = empirical_bayes(raw_deltas, variances)
    standard_errors = np.sqrt(variances)

    # Table: every peer, most negative raw delta first, so the raw and the
    # shrunk estimate can be read side by side for everyone, not just him.
    print("\n%-26s %6s %9s %7s %7s %9s" % ("handler", "n_sw", "raw delta", "SE", "weight", "shrunk"))
    for i in np.argsort(raw_deltas):
        row = rows[i]
        marker = " <<<" if row is subject else ""
        print("%-26s %6d %9.3f %7.3f %7.2f %9.3f%s" % (
            row["player_name"][:26], P.num(row, "handler_picks_vs_switch"),
            raw_deltas[i], standard_errors[i], weights[i], shrunk[i], marker))

    noise_share = min(float(variances.mean()) / spread, 1.0) if spread > 0 else 1.0
    print("\ngroup mean of the raw deltas      : %+.3f PPP" % group_mean)
    print("variance of raw deltas            : %.5f" % spread)
    print("average sampling variance (noise) : %.5f  (%.0f%% of the spread)" % (
        float(variances.mean()), 100 * noise_share))
    print("between-handler variance (tau2)   : %.5f  (%.0f%% of the spread)" % (
        tau2, 100 * (1 - noise_share)))

    # Sensitivity: the variance formula is an approximation, so redo the whole
    # calculation with every v_i scaled up and down.
    subject_index = next((i for i, row in enumerate(rows) if row is subject), None)
    print("\nSensitivity to the sampling-variance assumption (all v_i x scale):")
    print("%-8s %10s %10s %10s" % ("scale", "tau2", "weight", "shrunk delta") if subject_index is not None
          else "%-8s %10s" % ("scale", "tau2"))
    sensitivity = []
    for scale in VARIANCE_SCALES:
        _, _, scaled_tau2, scaled_weights, scaled_shrunk = empirical_bayes(raw_deltas, variances * scale)
        if subject_index is not None:
            sensitivity.append((scale, scaled_tau2, scaled_weights[subject_index], scaled_shrunk[subject_index]))
            print("x%-7.2f %10.5f %10.2f %+10.3f" % (scale, scaled_tau2, sensitivity[-1][2], sensitivity[-1][3]))
        else:
            print("x%-7.2f %10.5f" % (scale, scaled_tau2))

    if subject_index is None:
        print("\n%s is not in the peer group (needs >= %d direct picks and >= %d against a switch),"
              "\nso there is no subject-specific result to report." % (
                  P.SUBJECT, P.PEER_MIN_PICKS, P.PEER_COVERAGE_MIN_PICKS))
        return

    # The subject. Under the normal-normal model the shrunk estimate has
    # variance w_i * v_i; +/-1.96 SD is a rough 95% range (it ignores the
    # uncertainty in the group mean and in tau2 itself, so it is optimistic).
    raw = float(raw_deltas[subject_index])
    weight = float(weights[subject_index])
    shrunk_value = float(shrunk[subject_index])
    margin = 1.96 * float(np.sqrt(weight * variances[subject_index]))
    low, high = shrunk_value - margin, shrunk_value + margin
    print("\n%s" % P.SUBJECT)
    print("  raw delta            : %+.3f PPP   (standard error %.3f)" % (raw, standard_errors[subject_index]))
    print("  weight on own number : %.2f        (1.0 = trust the raw value fully)" % weight)
    print("  shrunk (EB) delta    : %+.3f PPP" % shrunk_value)
    print("  rough 95%% range      : %+.3f to %+.3f PPP" % (low, high))

    scaled_values = [item[3] for item in sensitivity]
    rank_from_worst = 1 + int((raw_deltas < raw).sum())
    print("\nINTERPRETATION")
    C.say("About %.0f%% of the spread between handlers' raw deltas is what sampling "
          "noise alone would produce, so only %.0f%% looks like real differences "
          "between handlers. A raw delta therefore deserves a weight well under 1, "
          "and an extreme one is partly luck. The raw delta of %s is the %s most "
          "negative of the %d peers."
          % (100 * noise_share, 100 * (1 - noise_share), P.SUBJECT,
             P.ordinal(rank_from_worst), len(rows)))
    if tau2 == 0:
        C.say("Here the noise explains ALL of the spread (tau2 = 0): the data give no "
              "evidence that handlers differ in how they react to a switch, and every "
              "shrunk delta equals the group mean (%+.3f)." % group_mean)
    else:
        C.say("His weight is %.2f, so his delta is pulled from %+.3f to %+.3f PPP, "
              "toward the group mean of %+.3f." % (weight, raw, shrunk_value, group_mean))
        if low <= 0 <= high:
            C.say("The rough 95%% range (%+.3f to %+.3f) includes zero, so this method "
                  "alone does not establish a penalty." % (low, high))
        elif high < 0:
            C.say("The rough 95%% range (%+.3f to %+.3f) stays below zero." % (low, high))
        else:
            C.say("The rough 95%% range (%+.3f to %+.3f) stays above zero." % (low, high))
    C.say("The size depends on the noise assumption: across the sensitivity table "
          "the shrunk delta runs from %+.3f to %+.3f PPP."
          % (min(scaled_values), max(scaled_values)))
    if raw * shrunk_value > 0:
        C.say("So the DIRECTION agrees with project.py, but the MAGNITUDE is uncertain "
              "and the raw %+.3f is probably an overstatement. This check does not "
              "confirm the raw figure; it says the true effect is smaller and less "
              "certain." % raw)
    else:
        C.say("So the shrunk estimate does not even keep the direction of the raw "
              "figure (%+.3f): treat the raw result as unproven." % raw)


def main():
    """Entry point: run both independent checks in sequence."""
    C.print_header("ML COMPANION ANALYSIS - %s pick-and-roll study" % P.SUBJECT)
    print("Separate from analysis/project.py (stdlib-only). Needs numpy + scikit-learn.")
    section_shot_model()
    section_shrinkage_model()
    C.print_header("Done.")


if __name__ == "__main__":
    main()
