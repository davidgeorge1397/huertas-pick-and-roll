"""
SHARED BUILDING BLOCKS for the scripts in ml_analysis/

WHAT THIS FILE IS
-----------------
A library, not a script. Every pick-outcome script in this folder
(pick_outcome_model.py, model_comparison.py, metrics_report.py,
neural_network_test.py) needs the same dataset, the same label, the same
encoder and the same model settings. They used to carry a private copy each,
which let the copies drift apart. They now import everything from here, so
"the same dataset" is true by construction, not by promise.

ml_project.py uses the loaders, the constants and the small statistics
helpers from here too.

WHAT IS IN HERE
---------------
  constants         random seed, number of folds, label tags, feature fields
  project import    the analysis/project.py module, loaded as P, so file
                    paths, the subject, the peer-group thresholds and the
                    loaders have exactly one definition for the whole repo
  positive_outcome  turn one pick event into the 0/1 label
  build_dataset     collect every direct pick of the 10 tracked games
  one_hot_encode    text categories -> 0/1 columns
  load_pick_data    the three above in one call: rows, X, y, feature names
  make_*            the model recipes shared by several scripts
  cross_validate_auc  cross-validate a model: AUC per fold + unseen-pick scores
  parameter_count   how big a model is (weights or trees), as text
  auc_null_band, band_position, describe_auc
                    how far from 0.5 an AUC must be before it means anything
  auc_standard_error, bootstrap_auc_difference
                    how uncertain an AUC (or a difference of two AUCs) is
  subject_pick_mask which rows belong to the subject (id looked up per game)
  print_header, say, wrap_names
                    console formatting

THE LABEL, IN PLAIN WORDS
-------------------------
label = 1 when the ball handler's outcome list for the pick contains any of
    FGM, FGM3   he made a 2 or 3 point shot himself
    AST, AST2, AST3
                he passed to a teammate who shot within one dribble (assist)
    AST0        assist OPPORTUNITY - the teammate missed the shot
    ASTF        assist OPPORTUNITY - the teammate was fouled on the shot
(definitions: opendata-basketball/docs/data_dictionary/touches.md).
So the label means "the handler scored OR created a scoring chance". It is
NOT "made a shot or got an assist": AST0 and ASTF are chances that did not
turn into a basket. Free throws, turnovers and plain passes are label 0.

Needs: numpy, scikit-learn  (pip install numpy scikit-learn)
Run a script, not this file:  python ml_analysis/pick_outcome_model.py
"""
import importlib.util
import math
import os
import sys
import textwrap

try:
    import numpy as np
    from sklearn.base import clone
    from sklearn.ensemble import GradientBoostingClassifier, RandomForestClassifier
    from sklearn.linear_model import LogisticRegression
    from sklearn.metrics import roc_auc_score
    from sklearn.model_selection import StratifiedKFold
    from sklearn.pipeline import make_pipeline
    from sklearn.preprocessing import StandardScaler
except ImportError as import_error:
    raise SystemExit(
        "The scripts in ml_analysis/ need numpy and scikit-learn.\n"
        "Install them with:  pip install numpy scikit-learn\n"
        "(the import failed with: %s)" % import_error)

HERE = os.path.dirname(os.path.abspath(__file__))
PROJECT_PATH = os.path.join(HERE, "..", "analysis", "project.py")

# --- Settings shared by every script (one place, so they cannot disagree) ----
RANDOM_SEED = 42
CV_FOLDS = 5
# A pick counts as a positive example when its ball-handler outcome list has
# any of these tags. See the module docstring for what each one means.
POSITIVE_TAGS = ("FGM", "FGM3", "AST", "AST0", "AST2", "AST3", "ASTF")
# Text-valued pick fields turned into 0/1 columns. "period" is added as a plain
# number: 1-4 are the quarters, 5 is overtime.
CATEGORICAL_FIELDS = ["bhrDefType", "scrDefType", "locationType"]


def _load_project():
    """Import analysis/project.py as a module and return it.

    project.py only defines constants and functions until main() is called, so
    importing it is cheap and prints nothing. Byte-code writing is switched off
    for the duration of the import so no analysis/__pycache__ is created as a
    side effect of running an ML script."""
    if not os.path.exists(PROJECT_PATH):
        raise SystemExit("cannot find analysis/project.py next to ml_analysis/: %s"
                         % os.path.abspath(PROJECT_PATH))
    previous_flag = sys.dont_write_bytecode
    sys.dont_write_bytecode = True
    try:
        spec = importlib.util.spec_from_file_location("acb_project", PROJECT_PATH)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
    finally:
        sys.dont_write_bytecode = previous_flag
    return module


# P gives access to: SUBJECT, SUBJECT_TEAM, PEER_MIN_PICKS, PEER_COVERAGE_MIN_PICKS,
# PICKS_FILE, to_float, num, load_csv, real_rows, game_ids, load_events,
# subject_ids_by_game and points_per_pick_se.
P = _load_project()


# ---------------------------------------------------------------------------
# Printing
# ---------------------------------------------------------------------------
def print_header(title):
    """Print a banner of '=' characters around a section title."""
    print("\n" + "=" * 78)
    print(title)
    print("=" * 78)


def say(text, indent=2, bullet="", width=78):
    """Print `text` as one paragraph wrapped to `width` columns.

    Whitespace in `text` is collapsed first, so a sentence can be written over
    several source lines or contain computed numbers without ever running past
    the page width. Lines are indented by `indent` spaces; if `bullet` is given
    (for example "- ") the first line starts with it and the following lines
    line up under the text."""
    print(textwrap.fill(" ".join(text.split()), width=width,
                        initial_indent=" " * indent + bullet,
                        subsequent_indent=" " * (indent + len(bullet)),
                        break_long_words=False))


def wrap_names(label, names, label_width=34, width=78):
    """Return 'label : name, name, ...' wrapped to `width` columns.

    The label is padded to `label_width` so the ':' lines up with the other
    summary lines of a report, and continuation lines are indented under the
    first name."""
    prefix = "%-*s: " % (label_width, label)
    return textwrap.fill(", ".join(names), width=width, initial_indent=prefix,
                         subsequent_indent=" " * len(prefix), break_long_words=False)


# ---------------------------------------------------------------------------
# Dataset: one row per DIRECT pick of the 10 tracked games
# ---------------------------------------------------------------------------
def positive_outcome(pick):
    """Return 1 if the pick ended with a score or a scoring chance, else 0.

    "bhrOutcomes" is a LIST of short tags for what happened to the ball
    handler on the pick; one pick can carry several (a made shot that was
    also an assist chain, for instance). The pick is positive when ANY tag is
    in POSITIVE_TAGS. See the module docstring for the meaning of each tag."""
    tags = pick.get("bhrOutcomes") or []
    return 1 if any(tag in POSITIVE_TAGS for tag in tags) else 0


def build_dataset():
    """Collect every direct pick of the 10 tracked games into a list of dicts.

    "Direct" is the data provider's own flag: the pick ended with a shot, an
    assist chance or a foul by the ball handler or the screener right after
    the screen (about half of all pick events). The season tables in
    aggregates/ count only direct picks too, which keeps this dataset on the
    same footing as analysis/project.py.

    Each row holds:
      bhrDefType, scrDefType, locationType   defensive choices (text)
      period                                 1-4 quarters, 5 = overtime
      label                                  0/1 from positive_outcome()
      gameId, handlerId                      kept so the subject's own picks
                                             can be found afterwards. A player
                                             id can differ from game to game,
                                             so both are needed (see
                                             subject_pick_mask)."""
    rows = []
    for game_id in P.game_ids():
        for pick in P.load_events(game_id).get("picks", []):
            if not pick.get("direct"):
                continue
            rows.append({
                "bhrDefType": pick.get("bhrDefType") or "unknown",
                "scrDefType": pick.get("scrDefType") or "unknown",
                "locationType": pick.get("locationType") or "unknown",
                "period": pick.get("period") or 0,
                "label": positive_outcome(pick),
                "gameId": game_id,
                "handlerId": pick.get("ballhandlerId"),
            })
    return rows


def one_hot_encode(rows, categorical_fields=CATEGORICAL_FIELDS):
    """Turn the text columns of `rows` into 0/1 columns a model can read.

    Why one-hot and not "over=1, under=2, switch=3"? Numbering would tell the
    model that switch is "more than" over, which is meaningless for an
    unordered label. One-hot gives each value its own independent column.

    Column order is fixed (fields in the given order, values alphabetical, then
    "period"), so runs are reproducible and every script sees the same layout.

    Returns (X, feature_names): X is a float array of shape
    (n_rows, n_features); feature_names has one "field=value" name per column
    plus a final "period"."""
    categories = {field: sorted({row[field] for row in rows}) for field in categorical_fields}
    feature_names = ["%s=%s" % (field, value)
                     for field in categorical_fields for value in categories[field]]
    feature_names.append("period")
    column_of = {name: index for index, name in enumerate(feature_names)}

    X = np.zeros((len(rows), len(feature_names)))
    for row_index, row in enumerate(rows):
        for field in categorical_fields:
            X[row_index, column_of["%s=%s" % (field, row[field])]] = 1.0
        X[row_index, -1] = row["period"]
    return X, feature_names


def load_pick_data():
    """Build the shared pick dataset. Returns (rows, X, y, feature_names).

    Stops with a readable message if the data folder holds no direct picks, so
    the callers never divide by zero on an empty dataset."""
    rows = build_dataset()
    if not rows:
        raise SystemExit("no direct picks found under %s - is the data folder complete?"
                         % os.path.abspath(P.MATCHES))
    y = np.array([row["label"] for row in rows])
    X, feature_names = one_hot_encode(rows)
    return rows, X, y, feature_names


def subject_pick_mask(rows):
    """Boolean array: True for rows whose ball handler is the subject.

    The subject's numeric playerId is looked up game by game
    (P.subject_ids_by_game) and compared with that same game's handlerId. A
    single id taken from one game would silently miss his picks in any game
    where the data uses a different id for him."""
    ids_by_game = P.subject_ids_by_game()
    return np.array([ids_by_game.get(row["gameId"]) is not None
                     and row["handlerId"] == ids_by_game[row["gameId"]]
                     for row in rows], dtype=bool)


# ---------------------------------------------------------------------------
# Model recipes shared by several scripts (identical settings everywhere)
# ---------------------------------------------------------------------------
def make_cv():
    """The one cross-validation splitter used by every script.

    Stratified keeps the share of positives the same in every fold; the fixed
    seed makes every model in every script see exactly the same folds."""
    return StratifiedKFold(n_splits=CV_FOLDS, shuffle=True, random_state=RANDOM_SEED)


def make_logistic_regression():
    """Logistic regression behind a StandardScaler.

    The scaler puts the numeric "period" column (1-5) on the same footing as
    the 0/1 columns, so the L2 penalty treats all columns alike. A straight
    weighted sum with no interaction terms: the simplest sensible model.
    class_weight="balanced" stops it from simply predicting the common label."""
    return make_pipeline(StandardScaler(),
                         LogisticRegression(max_iter=1000, class_weight="balanced"))


def make_random_forest():
    """Shallow, regularised random forest for a few hundred rows.

    n_estimators=300     average 300 trees, which smooths out any one tree.
    max_depth=5          shallow trees cannot memorise fine noise.
    min_samples_leaf=15  no leaf may be built from a handful of picks.
    class_weight         reweights the loss so the common label does not win
                         by default. Side effect: predict_proba is not a
                         calibrated probability - read its ORDER, not its size."""
    return RandomForestClassifier(n_estimators=300, max_depth=5, min_samples_leaf=15,
                                  class_weight="balanced", random_state=RANDOM_SEED)


def make_gradient_boosting():
    """Gradient boosting: small trees added one by one, each fixing the last.

    More flexible than a random forest and more prone to overfit a small
    sample, which is why every script scores it by cross-validation."""
    return GradientBoostingClassifier(n_estimators=150, max_depth=3, learning_rate=0.08,
                                      random_state=RANDOM_SEED)


# ---------------------------------------------------------------------------
# Scoring a model on picks it has not seen
# ---------------------------------------------------------------------------
def cross_validate_auc(model, X, y, cv):
    """Cross-validate `model`; return (fold_aucs, out_of_fold_probabilities).

    For each fold a fresh clone of the model is fitted on the training part and
    scored on the held-out part, so every pick is predicted exactly once, by a
    model that never saw it. fold_aucs holds the AUC of each held-out part;
    out_of_fold_probabilities holds the predicted P(positive) of every pick (use
    it for the pooled AUC, accuracy, confusion matrices and so on)."""
    probabilities = np.zeros(len(y))
    fold_aucs = []
    for train_index, test_index in cv.split(X, y):
        fitted = clone(model).fit(X[train_index], y[train_index])
        held_out = fitted.predict_proba(X[test_index])[:, 1]
        probabilities[test_index] = held_out
        fold_aucs.append(roc_auc_score(y[test_index], held_out))
    return np.array(fold_aucs), probabilities


def parameter_count(model):
    """Describe how big a FITTED model is, as short text ('16 weights', '300 trees').

    Logistic regression and neural nets are counted in weights (including the
    intercepts); forests and boosted models in trees."""
    steps = getattr(model, "named_steps", None)
    if steps is not None and "logisticregression" in steps:
        logreg = steps["logisticregression"]
        return "%d weights" % (logreg.coef_.size + logreg.intercept_.size)
    if steps is not None and "mlpclassifier" in steps:
        mlp = steps["mlpclassifier"]
        return "%d weights" % (sum(w.size for w in mlp.coefs_)
                               + sum(b.size for b in mlp.intercepts_))
    if hasattr(model, "n_estimators"):
        return "%d trees" % model.n_estimators
    return "n/a"


# ---------------------------------------------------------------------------
# How much can an AUC be trusted?
# ---------------------------------------------------------------------------
def auc_null_band(y, z_score=1.96):
    """Return (low, high): the 95% range of AUC values a model with NO skill
    would still produce by luck on this many positives and negatives.

    For a useless model the AUC is 0.5 with variance (n_pos + n_neg + 1) /
    (12 * n_pos * n_neg) (the Mann-Whitney result). An AUC inside this band is
    indistinguishable from guessing. It is an approximation when applied to
    the average of cross-validation folds, but the right order of magnitude."""
    n_pos = int(np.sum(y == 1))
    n_neg = int(len(y) - n_pos)
    if n_pos == 0 or n_neg == 0:
        return float("nan"), float("nan")
    standard_error = math.sqrt((n_pos + n_neg + 1) / (12.0 * n_pos * n_neg))
    return 0.5 - z_score * standard_error, 0.5 + z_score * standard_error


def band_position(auc, low, high):
    """Return 'inside', 'above' or 'below': where `auc` sits against the no-skill band.

    An AUC below the band on unseen data means noise or overfitting, not a rule
    that works in reverse."""
    if auc < low:
        return "below"
    return "above" if auc > high else "inside"


def describe_auc(auc, y):
    """One short phrase saying where `auc` sits relative to the no-skill band of `y`."""
    low, high = auc_null_band(y)
    position = band_position(auc, low, high)
    if position == "inside":
        return "inside no-skill band %.3f-%.3f: no detectable skill" % (low, high)
    if position == "above":
        return "above no-skill band %.3f-%.3f: some real signal" % (low, high)
    return "below no-skill band %.3f-%.3f: no skill (noise)" % (low, high)


def auc_standard_error(auc, n_pos, n_neg):
    """Standard error of an AUC (Hanley and McNeil, 1982)."""
    q1 = auc / (2.0 - auc)
    q2 = 2.0 * auc * auc / (1.0 + auc)
    variance = (auc * (1.0 - auc) + (n_pos - 1) * (q1 - auc * auc)
                + (n_neg - 1) * (q2 - auc * auc)) / (n_pos * n_neg)
    return math.sqrt(max(variance, 0.0))


def bootstrap_auc_difference(y, scores_a, scores_b, n_boot=1000, seed=RANDOM_SEED):
    """Return (difference, low, high): AUC(a) - AUC(b) and its 95% bootstrap range.

    The same resampled rows are scored by both models, so the range reflects
    the PAIRED difference (two models judged on the same shots). If the range
    contains 0 the two models cannot be told apart on this sample."""
    y = np.asarray(y)
    scores_a = np.asarray(scores_a)
    scores_b = np.asarray(scores_b)
    rng = np.random.RandomState(seed)
    n_rows = len(y)
    differences = []
    while len(differences) < n_boot:
        pick = rng.randint(0, n_rows, n_rows)
        y_boot = y[pick]
        if y_boot.min() == y_boot.max():
            continue    # a resample with only one class has no AUC
        differences.append(roc_auc_score(y_boot, scores_a[pick])
                           - roc_auc_score(y_boot, scores_b[pick]))
    observed = roc_auc_score(y, scores_a) - roc_auc_score(y, scores_b)
    return observed, float(np.percentile(differences, 2.5)), float(np.percentile(differences, 97.5))


if __name__ == "__main__":
    print("ml_common.py is a library module, not a script. Run one of:\n"
          "  python ml_analysis/ml_project.py\n"
          "  python ml_analysis/pick_outcome_model.py\n"
          "  python ml_analysis/model_comparison.py\n"
          "  python ml_analysis/metrics_report.py\n"
          "  python ml_analysis/neural_network_test.py")
