"""
FULL METRICS REPORT - accuracy, precision, recall, F1 and confusion matrices
for the pick-outcome models, not just AUC

Needs: numpy, scikit-learn  (pip install numpy scikit-learn)

WHY THIS SCRIPT EXISTS
----------------------
pick_outcome_model.py and model_comparison.py report AUC, a ranking metric that
does not depend on a decision threshold. AUC alone hides how a model would do
if it were used with a real decision rule ("flag this coverage as risky when the
predicted P(positive) is at least 0.5"). This script adds the metrics a reader
would expect next to AUC: accuracy, precision, recall, F1, Brier score, log
loss and the confusion matrix.

Every number comes from out-of-fold predictions: each pick is scored by a model
that was trained without it. Nothing here is a training-set metric.

HOW TO READ THE ACCURACY LINE
-----------------------------
Accuracy is shown with an approximate 95% margin and next to the accuracy of
"always predict the more common outcome" (the majority-class baseline). A model
only shows skill on this line if it beats that baseline by MORE than the margin.
One subtlety: the fixed 0.5 cut-off is not tuned. Logistic regression and the
random forest use class_weight="balanced", which pushes them to call about half
of all picks positive; gradient boosting has no class weights, so its
probabilities sit near the base rate and, when that is above 0.5, it calls most
picks positive. Either way, when the true positive rate is not 50% the cut-off
can cost some accuracy even for a model with real skill, so accuracy below the
baseline is not proof that the ranking is useless. The AUC and its no-skill
band are the cleaner test.

HOW THE SCRIPT IS ORGANISED (read top to bottom)
------------------------------------------------
  report_full_metrics   print the whole metric suite for one model
  main()                three models, same folds, then an interpretation

Run:  python ml_analysis/metrics_report.py      (takes roughly 3-10 seconds)
"""
import ml_common as C     # first: gives a readable message if numpy/sklearn are missing

import math

import numpy as np
from sklearn.metrics import (
    accuracy_score, brier_score_loss, confusion_matrix, f1_score, log_loss,
    precision_score, recall_score, roc_auc_score,
)

THRESHOLD = 0.5         # predicted P(positive) at or above this is called positive
LOG_LOSS_CLIP = 1e-6    # keeps one confident mistake from giving an infinite log loss


def report_full_metrics(name, y_true, y_prob, low, high):
    """Print every standard classification metric for one model and return a summary.

    y_true  the real 0/1 labels
    y_prob  the model's OUT-OF-FOLD predicted P(positive) for every pick
    low, high  the no-skill band of the AUC (from ml_common.auc_null_band)

    Metrics: accuracy (with its margin and the majority-class baseline),
    precision, recall, F1, AUC (against the no-skill band), Brier score and
    log loss (each next to a constant base-rate guess), and the confusion
    matrix. Returns a dict used by the final interpretation."""
    print("\n" + "-" * 78)
    print(name)
    print("-" * 78)

    n_rows = len(y_true)
    y_label = (y_prob >= THRESHOLD).astype(int)
    base_rate = float(y_true.mean())
    majority_rate = max(base_rate, 1 - base_rate)

    accuracy = accuracy_score(y_true, y_label)
    margin = 1.96 * math.sqrt(accuracy * (1 - accuracy) / n_rows)   # sampling noise of accuracy
    precision = precision_score(y_true, y_label, zero_division=0)
    recall = recall_score(y_true, y_label, zero_division=0)
    f1 = f1_score(y_true, y_label, zero_division=0)
    auc = roc_auc_score(y_true, y_prob)
    constant_guess = np.full(n_rows, base_rate)
    brier = brier_score_loss(y_true, y_prob)
    brier_constant = brier_score_loss(y_true, constant_guess)
    loss = log_loss(y_true, np.clip(y_prob, LOG_LOSS_CLIP, 1 - LOG_LOSS_CLIP))
    loss_constant = log_loss(y_true, constant_guess)

    print("accuracy    : %.3f +/- %.3f   (always-majority baseline: %.3f)"
          % (accuracy, margin, majority_rate))
    print("precision   : %.3f   (of picks called positive, the share really positive)" % precision)
    print("recall      : %.3f   (of really positive picks, the share caught)" % recall)
    print("F1 score    : %.3f   (harmonic mean of precision and recall)" % f1)
    print("AUC         : %.3f   (%s)" % (auc, C.describe_auc(auc, y_true)))
    print("Brier score : %.3f   (constant base-rate guess: %.3f; lower is better)"
          % (brier, brier_constant))
    print("log loss    : %.3f   (constant base-rate guess: %.3f; lower is better)"
          % (loss, loss_constant))

    # labels=[0, 1] keeps the matrix 2 x 2 even if a model never predicts one class.
    tn, fp, fn, tp = confusion_matrix(y_true, y_label, labels=[0, 1]).ravel()
    print("\nconfusion matrix (threshold = %.1f):" % THRESHOLD)
    print("                 predicted neg   predicted pos")
    print("  actual neg        %6d          %6d" % (tn, fp))
    print("  actual pos        %6d          %6d" % (fn, tp))
    predicted_positive_rate = float(y_label.mean())
    print("called positive for %.1f%% of picks (really positive: %.1f%%)"
          % (100 * predicted_positive_rate, 100 * base_rate))

    beats_baseline = accuracy - majority_rate > margin
    if not beats_baseline:
        print("\n  NOTE: accuracy does not beat the always-majority baseline by more than\n"
              "  its margin, so at this cut-off the model gives no better calls than\n"
              "  always guessing the common outcome.")
        if abs(predicted_positive_rate - base_rate) > 0.05:
            print("  Part of the shortfall is the fixed cut-off: the model calls %.0f%% of\n"
                  "  picks positive while only %.0f%% really are (see the module docstring)."
                  % (100 * predicted_positive_rate, 100 * base_rate))
    return {"name": name, "accuracy": accuracy, "majority": majority_rate, "margin": margin,
            "auc": auc, "position": C.band_position(auc, low, high), "beats": beats_baseline}


def main():
    """Entry point: out-of-fold predictions for three models on the same folds,
    the full metric suite for each, then an interpretation built from the numbers."""
    C.print_header("FULL METRICS REPORT - accuracy, precision, recall, F1, confusion matrix")
    print("Same pick-outcome dataset as pick_outcome_model.py / model_comparison.py,\n"
          "reporting the complete standard classification metric suite, not just AUC.")

    rows, X, y, feature_names = C.load_pick_data()
    low, high = C.auc_null_band(y)
    print("\nrows: %d, features: %d, positive-outcome rate: %.1f%%"
          % (len(y), len(feature_names), 100 * y.mean()))
    print("no-skill band for AUC (95%%): %.3f to %.3f" % (low, high))

    cv = C.make_cv()
    models = {
        "Logistic Regression": C.make_logistic_regression(),
        "Random Forest": C.make_random_forest(),
        "Gradient Boosting": C.make_gradient_boosting(),
    }

    # cross_validate_auc returns one out-of-sample probability for EVERY pick (each
    # from the fold that held it out), so every metric below uses only predictions
    # the model made on picks it never trained on - while still covering the whole
    # dataset, unlike a single train/test split that scores only 20-30% of it.
    results = []
    for name, model in models.items():
        _, out_of_fold = C.cross_validate_auc(model, X, y, cv)
        results.append(report_full_metrics(name, y, out_of_fold, low, high))

    n_inside = sum(1 for r in results if r["position"] == "inside")
    beaten = [r["name"] for r in results if r["beats"]]
    print("\n" + "=" * 78)
    print("INTERPRETATION")
    print("=" * 78)
    print("""
  AUC and accuracy answer different questions:
    - AUC asks "does the model rank positives above negatives, across every
      possible threshold?" - useful for judging the model itself.
    - Accuracy, precision, recall and F1 ask "if we used this model at the
      %.1f cut-off, how often would its calls be right?" - useful for judging
      whether it is ready for a real decision.
""" % THRESHOLD)
    print("  On this dataset:")
    if n_inside == len(results):
        print("    - all %d models have an AUC inside the no-skill band (%.3f to %.3f);"
              % (len(results), low, high))
    else:
        print("    - %d of %d models have an AUC inside the no-skill band (%.3f to %.3f);"
              % (n_inside, len(results), low, high))
    if beaten:
        print("    - these beat the always-majority baseline by more than the margin:\n"
              "        %s." % ", ".join(beaten))
    else:
        print("    - no model beats the always-majority baseline by more than the margin.")
    if n_inside == len(results) and not beaten:
        print("  Both views agree: coverage, location and quarter are not enough for a\n"
              "  reliable automated decision rule. That is a useful result in itself - it\n"
              "  says not to build anything on top of these models.")
    elif n_inside < len(results):
        print("  At least one model shows signal; check its row above before relying on it.")
    else:
        print("  The AUCs show no signal, yet a model beats the baseline at the %.1f\n"
              "  cut-off; with an accuracy margin this wide that is most likely luck."
              % THRESHOLD)
    print("\n" + "=" * 78)
    print("Done.")
    print("=" * 78)


if __name__ == "__main__":
    main()
