"""
PICK-OUTCOME MODEL - can the defensive choice predict how a pick-and-roll ends?

Needs: numpy, scikit-learn  (pip install numpy scikit-learn)

WHAT THIS SCRIPT DOES
---------------------
Trains a random forest to predict, for every DIRECT pick-and-roll of the 10
tracked games, whether the possession ends with a positive result for the ball
handler, using only choices the DEFENCE makes:
    bhrDefType    how the ball handler's defender plays the screen
    scrDefType    how the screener's defender plays the screen
    locationType  where on the floor the screen is set
    period        the quarter (5 = overtime)
"Positive" means the handler scored or created a scoring chance (made shot,
assist, or an assist opportunity that was missed or fouled). The exact tags
are in ml_common.py (positive_outcome).

The model is scored by 5-fold cross-validation, i.e. only on picks it did not
see during training, and the result is compared with the AUC a model with NO
skill would still get by luck on this many picks (the "no-skill band").

WHY A RANDOM FOREST WAS CHOSEN (reasons for the choice, not evidence it works)
-----------------------------------------------------------------------------
  - the features are almost all categorical and trees handle those directly;
  - a few hundred rows is too few for a deep network, and bagging keeps a
    shallow forest stable;
  - the question is about interactions (coverage x location), which trees find
    without hand-made interaction terms;
  - it gives feature importances. Whether the model is any GOOD is decided by
    the cross-validated score below, not by this list.

WHAT THE RESULT CAN AND CANNOT SAY
----------------------------------
It cannot test the project.py finding about switch coverage. That finding
comes from the season tables (111 picks against a switch for the subject).
Here the subject has only a few dozen direct picks, all in one tracked game.
The script reports them, but a model with no skill can neither confirm nor
contradict anything about them. The coverage tables print the OBSERVED rate
next to the model's number so the reader can see this.

HOW THE SCRIPT IS ORGANISED (read top to bottom)
------------------------------------------------
  out_of_fold_permutation_importance   which features matter on unseen picks
  coverage_table                       observed rate and model score by coverage
  main()                               train, cross-validate, inspect, interpret

The dataset, label and encoder live in ml_common.py (shared by all scripts in
this folder).

Run:  python ml_analysis/pick_outcome_model.py      (takes roughly 10-30 seconds)
"""
import ml_common as C     # first: gives a readable message if numpy/sklearn are missing

from collections import defaultdict

import numpy as np
from sklearn.inspection import permutation_importance
from sklearn.metrics import roc_auc_score

P = C.P
PERMUTATION_REPEATS = 10      # shuffles per feature per fold; more = smoother, slower
TOP_FEATURES = 10             # rows shown in each importance table


def out_of_fold_permutation_importance(X, y, cv):
    """Average drop in AUC when one feature is shuffled, measured on UNSEEN picks.

    For each cross-validation fold: train a forest on the training part, then
    for each feature shuffle just that column in the held-out part (destroying
    its relationship with the outcome, leaving the other columns alone) and see
    how much the AUC falls. A feature the model really relies on causes a big
    drop; one it ignores causes none. Averaged over folds and shuffles.

    Measuring on held-out picks matters: on the training picks the forest has
    memorised some noise, so shuffling looks costly even for features that do
    not generalise. Values near 0 (or slightly negative) mean 'no use on new picks'."""
    totals = np.zeros(X.shape[1])
    for train_index, test_index in cv.split(X, y):
        model = C.make_random_forest()
        model.fit(X[train_index], y[train_index])
        result = permutation_importance(model, X[test_index], y[test_index], scoring="roc_auc",
                                        n_repeats=PERMUTATION_REPEATS, random_state=C.RANDOM_SEED)
        totals += result.importances_mean
    return totals / cv.get_n_splits()


def coverage_table(title, rows, y, probs, mask):
    """Print, per ball-handler coverage, the observed positive rate and the model's score.

    rows, y, probs are parallel (one entry per pick); `mask` selects which picks
    to include. 'observed' is the real share of positive picks with a 95% Wilson
    interval, which shows how little a small group pins down. 'model' is the
    average OUT-OF-FOLD predicted probability: each pick was scored by a model
    that never saw it. Because the forest is class-balanced its probabilities
    are not calibrated, so compare them across rows, not with the observed rate."""
    groups = defaultdict(list)
    for index in np.flatnonzero(mask):
        groups[rows[index]["bhrDefType"]].append(index)
    print("\n-- %s --" % title)
    print("(n=%d direct picks)" % int(mask.sum()))
    if not groups:
        print("(none)")
        return
    print("%-12s %5s %10s %17s %10s" % ("coverage", "n", "observed", "95% interval", "model P(+)"))
    for coverage, indices in sorted(groups.items(), key=lambda item: -len(item[1])):
        n_picks = len(indices)
        n_positive = int(y[indices].sum())
        low, high = P.wilson_confidence_interval(n_positive, n_picks)
        print("%-12s %5d %9.1f%% %7.1f%% - %5.1f%% %10.3f" % (
            coverage, n_picks, 100.0 * n_positive / n_picks, 100 * low, 100 * high,
            float(np.mean(probs[indices]))))


def main():
    """Entry point: build the dataset, cross-validate the forest, inspect it,
    show predictions by coverage, then print a data-driven interpretation."""
    C.print_header("PICK-OUTCOME MODEL - RANDOM FOREST")
    print("Predicting whether a direct pick-and-roll ends in a positive result for the\n"
          "ball handler (he scored or created a scoring chance), from the defensive\n"
          "choices on that possession (coverage types, screen location, quarter).")

    # Step 1: the shared dataset.
    rows, X, y, feature_names = C.load_pick_data()
    n_games = len({row["gameId"] for row in rows})
    print("\ndirect picks available            : %d  (from %d tracked games)" % (len(rows), n_games))
    print("positive-outcome rate (base rate) : %.1f%%" % (100 * y.mean()))
    print(C.wrap_names("feature columns (%d)" % len(feature_names), feature_names))

    # Step 2: honest score by 5-fold cross-validation. With a few hundred rows a
    # single train/test split would be noisy (which picks land in the test part
    # could swing the score by luck), so the model is trained and tested 5 times
    # and every pick is an unseen test case exactly once.
    cv = C.make_cv()
    model = C.make_random_forest()
    fold_scores, out_of_fold = C.cross_validate_auc(model, X, y, cv)
    pooled_auc = roc_auc_score(y, out_of_fold)
    low, high = C.auc_null_band(y)
    print("\n-- %d-fold cross-validated performance (unseen picks only) --" % C.CV_FOLDS)
    print("AUC per fold          : %s" % ", ".join("%.3f" % score for score in fold_scores))
    print("AUC mean / std        : %.3f / %.3f" % (fold_scores.mean(), fold_scores.std()))
    print("AUC, all folds pooled : %.3f" % pooled_auc)
    print("no-skill band (95%%)   : %.3f to %.3f" % (low, high))
    print("                        (pure luck: %d positive, %d negative picks)"
          % (int(y.sum()), int(len(y) - y.sum())))
    print("verdict               : %s" % C.describe_auc(pooled_auc, y))

    # Step 3: which features does the model lean on?
    # Built-in (Gini) importance: how often, and how usefully, each feature was
    # used to split the trees of a forest fitted on ALL picks. Known weakness: it
    # rewards features with many distinct values and measures use on the
    # training picks, so it says what the model leaned on, not what generalises.
    model.fit(X, y)
    print("\n-- Built-in (Gini) importance, forest fitted on all picks: what it USED --")
    for name, importance in sorted(zip(feature_names, model.feature_importances_),
                                   key=lambda item: -item[1])[:TOP_FEATURES]:
        print("  %-28s %.3f" % (name, importance))

    importances = out_of_fold_permutation_importance(X, y, cv)
    print("\n-- Permutation importance on unseen picks: what HELPS --")
    print("   (average AUC drop when one feature is shuffled)")
    for name, importance in sorted(zip(feature_names, importances), key=lambda item: -item[1])[:TOP_FEATURES]:
        print("  %-28s %+.3f" % (name, importance))

    # Step 4: out-of-fold predictions by coverage, for the subject and for all.
    subject_mask = C.subject_pick_mask(rows)
    n_subject_games = len({row["gameId"] for row, flag in zip(rows, subject_mask) if flag})
    coverage_table("%s's own direct picks (in %d of the %d tracked games)"
                   % (P.SUBJECT, n_subject_games, n_games), rows, y, out_of_fold, subject_mask)
    coverage_table("All handlers", rows, y, out_of_fold, np.ones(len(rows), dtype=bool))

    # Step 5: how to read all of the above, driven by the numbers just printed.
    print("\nINTERPRETATION")
    if low <= pooled_auc <= high:
        print("  Cross-validated AUC %.3f lies inside the no-skill band (%.3f to %.3f): on\n"
              "  picks it has not seen, this model ranks positive outcomes no better than\n"
              "  chance. Coverage type, screen location and quarter, as recorded here, do\n"
              "  not predict whether a pick ends well." % (pooled_auc, low, high))
        print("  Consequences:\n"
              "    - the 'model P(+)' column carries no reliable information (it is a\n"
              "      class-balanced score, so it hovers near 0.5): differences between\n"
              "      coverages in it should not be read as effects;\n"
              "    - the importance tables above rank noise (permutation values near zero\n"
              "      or negative confirm it);\n"
              "    - this script neither confirms nor contradicts the project.py finding\n"
              "      that a switch suppresses %s. That finding rests on the season\n"
              "      tables (more picks, same coverage definitions), not on this model."
              % P.SUBJECT_SHORT)
    elif pooled_auc > high:
        print("  Cross-validated AUC %.3f is above the no-skill band (%.3f to %.3f): the\n"
              "  defensive choices carry some real signal about how a pick ends. Compare the\n"
              "  'observed' column with its interval before reading anything into a\n"
              "  difference between coverages." % (pooled_auc, low, high))
    else:
        print("  Cross-validated AUC %.3f is BELOW the no-skill band (%.3f to %.3f). On\n"
              "  unseen data that signals overfitting or noise, not a reversed rule: the\n"
              "  model is not usable." % (pooled_auc, low, high))
    if subject_mask.sum():
        print("  %s has only %d direct picks in these games.\n"
              "  Even a good model could say little about so few; the 'observed'\n"
              "  intervals above show how wide the uncertainty is."
              % (P.SUBJECT, int(subject_mask.sum())))

    print("\n" + "=" * 78)
    print("Done.")
    print("=" * 78)


if __name__ == "__main__":
    main()
