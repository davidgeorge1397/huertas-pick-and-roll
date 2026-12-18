"""
MODEL COMPARISON - Random Forest vs Logistic Regression vs Gradient Boosting
on the pick-outcome dataset

Needs: numpy, scikit-learn  (pip install numpy scikit-learn)

WHAT THIS SCRIPT DOES
---------------------
pick_outcome_model.py trains a random forest on the direct picks of the 10
tracked games. This script puts that choice to a test instead of just asserting
it: three model families are scored on the IDENTICAL dataset (ml_common.py) and
the IDENTICAL 5-fold split, so any difference in score comes from the model and
from nothing else.

Each model's cross-validated AUC is printed next to the "no-skill band": the
range of AUC values a model that has learned nothing would still reach by luck
on this many picks. That answers the question that matters first - did ANY
model learn anything? - before the question "which one is best?".

THE THREE MODELS
----------------
  Logistic Regression  a weighted sum of the features with no interaction
                       terms. The simplest sensible model: if it keeps up with
                       the others, the extra flexibility of trees is not needed.
  Random Forest        many shallow decision trees, each trained on a resample
                       of the data, averaged (bagging).
  Gradient Boosting    trees built one after another, each correcting the
                       mistakes of the ones before. More flexible, so more
                       prone to overfit a small dataset.
The settings of each model live in ml_common.py (make_logistic_regression,
make_random_forest, make_gradient_boosting).

Besides the AUC on unseen picks, the script prints each model's AUC on the picks
it was trained on. A big gap between the two is the direct sign of overfitting.

HOW THE SCRIPT IS ORGANISED (read top to bottom)
------------------------------------------------
  build_models   the three untrained models
  main()         score them, check for overfitting, interpret

Run:  python ml_analysis/model_comparison.py      (takes roughly 3-10 seconds)
"""
import ml_common as C     # first: gives a readable message if numpy/sklearn are missing

import time

import numpy as np
from sklearn.metrics import roc_auc_score


def build_models():
    """Return {display name: untrained model} for the three families compared."""
    return {
        "Logistic Regression": C.make_logistic_regression(),
        "Random Forest": C.make_random_forest(),
        "Gradient Boosting": C.make_gradient_boosting(),
    }


def main():
    """Entry point: cross-validate the three models on the same folds, check each
    for overfitting, then print an interpretation driven by the numbers."""
    C.print_header("MODEL COMPARISON - which model fits the pick-outcome data best?")
    print("Same dataset, same %d-fold split, three model families evaluated head to head."
          % C.CV_FOLDS)

    # Step 1: the one shared dataset every model is scored on.
    rows, X, y, feature_names = C.load_pick_data()
    low, high = C.auc_null_band(y)
    print("\nrows: %d, features: %d, positive-outcome rate: %.1f%%"
          % (len(y), len(feature_names), 100 * y.mean()))
    print("no-skill band for AUC (95%%): %.3f to %.3f" % (low, high))

    # Step 2: cross-validated AUC. One splitter object is reused for every model,
    # so all three are scored on exactly the same train/test splits - the only
    # way to make the comparison fair rather than an artefact of luck.
    cv = C.make_cv()
    models = build_models()
    fold_aucs, pooled = {}, {}
    print("\n-- %d-fold cross-validated AUC, identical splits for every model --" % C.CV_FOLDS)
    print("%-22s %9s %8s %8s   %s" % ("model", "AUC mean", "AUC std", "pooled", "vs no-skill band"))
    for name, model in models.items():
        scores, out_of_fold = C.cross_validate_auc(model, X, y, cv)
        fold_aucs[name] = scores
        pooled[name] = roc_auc_score(y, out_of_fold)
        print("%-22s %9.3f %8.3f %8.3f   %s" % (
            name, scores.mean(), scores.std(), pooled[name],
            C.band_position(pooled[name], low, high)))

    print("\nfold scores:")
    for name, scores in fold_aucs.items():
        print("  %-20s %s" % (name, ", ".join("%.3f" % score for score in scores)))
    best_name = max(fold_aucs, key=lambda name: fold_aucs[name].mean())
    print("\nHighest mean AUC: %s (%.3f)" % (best_name, fold_aucs[best_name].mean()))

    # Step 3: fit each model once on ALL picks and compare its score on those
    # same picks with its score on unseen picks. A model that does much better on
    # the picks it has seen has memorised noise.
    print("\n-- Fit once on all picks: cost, size and overfitting check --")
    print("%-22s %9s %12s %9s %8s %7s"
          % ("model", "fit time", "size", "train AUC", "CV AUC", "gap"))
    gaps = {}
    for name, model in models.items():
        start = time.time()
        model.fit(X, y)
        elapsed = time.time() - start
        train_auc = roc_auc_score(y, model.predict_proba(X)[:, 1])
        gaps[name] = train_auc - fold_aucs[name].mean()
        print("%-22s %8.2fs %12s %9.3f %8.3f %+7.3f" % (
            name, elapsed, C.parameter_count(model), train_auc,
            fold_aucs[name].mean(), gaps[name]))

    # Step 4: interpretation, built from the numbers above.
    means = {name: scores.mean() for name, scores in fold_aucs.items()}
    typical_std = float(np.mean([scores.std() for scores in fold_aucs.values()]))
    spread = max(means.values()) - min(means.values())
    inside = [name for name in pooled if C.band_position(pooled[name], low, high) == "inside"]
    above = [name for name in pooled if C.band_position(pooled[name], low, high) == "above"]

    print("\nINTERPRETATION")
    if len(inside) == len(models):
        print("  All %d models score inside the no-skill band (%.3f to %.3f) on unseen\n"
              "  picks: none has learned a usable rule from coverage, location and quarter,\n"
              "  so asking which model is 'best' has no meaningful answer here."
              % (len(models), low, high))
    elif above:
        print("  Above the no-skill band: %s. Inside it: %s.\n"
              "  Only the models above the band have learned something from these features."
              % (", ".join(above), ", ".join(inside) if inside else "none"))
    else:
        print("  No model scores above the no-skill band (%.3f to %.3f); at least one\n"
              "  scores below it, which on unseen data means noise or overfitting."
              % (low, high))
    C.say("The gap between the best and the worst mean AUC is %.3f; the typical "
          "fold-to-fold spread of a single model is %.3f. A gap %s that spread is %s."
          % (spread, typical_std,
             "no larger than" if spread <= typical_std else "larger than",
             "within the noise" if spread <= typical_std else "worth a second look"))

    logistic_gap = max(means.values()) - means["Logistic Regression"]
    if logistic_gap <= typical_std:
        C.say("The simplest model, logistic regression, is within one fold-to-fold "
              "spread of the best (%.3f vs %.3f): the extra flexibility of the tree "
              "models buys nothing measurable on this data."
              % (means["Logistic Regression"], max(means.values())))
    else:
        C.say("Logistic regression trails the best model by %.3f, more than one "
              "fold-to-fold spread, so the flexibility of the tree models may be "
              "helping." % logistic_gap)

    most_overfit = max(gaps, key=gaps.get)
    if gaps[most_overfit] > 0.05:
        C.say("Overfitting: %s fits the picks it was trained on best (train AUC "
              "%.3f against %.3f on unseen picks, a gap of %+.3f). It has memorised "
              "some noise, which is exactly what cross-validation is there to expose."
              % (most_overfit, means[most_overfit] + gaps[most_overfit],
                 means[most_overfit], gaps[most_overfit]))
    else:
        C.say("No model shows a large gap between training and unseen AUC (largest: "
              "%s, %+.3f), so overfitting is not the main issue."
              % (most_overfit, gaps[most_overfit]))

    print("\n" + "=" * 78)
    print("Done.")
    print("=" * 78)


if __name__ == "__main__":
    main()
