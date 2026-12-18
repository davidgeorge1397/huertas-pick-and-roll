"""
NEURAL NETWORK TEST - does a small neural network do any better on this dataset?

Needs: numpy, scikit-learn  (pip install numpy scikit-learn)

WHAT THIS SCRIPT DOES
---------------------
A natural follow-up question after trying a random forest is "what about a neural
network?". This script tests it, using scikit-learn's MLPClassifier (a small
feed-forward network, a multi-layer perceptron), on the IDENTICAL pick-outcome
dataset and the IDENTICAL 5-fold split as model_comparison.py. Two network sizes
are scored next to logistic regression and the random forest, and each score is
printed next to the no-skill band: the range of AUC values a model that has
learned nothing would reach by luck on this many picks.

THE HYPOTHESIS TESTED (stated first, then checked against the numbers)
----------------------------------------------------------------------
A neural network is a poor fit for this data, for three reasons:
  1. Networks have many more trainable weights than a logistic regression or a
     shallow forest, and usually need far more training examples than the few
     hundred picks available here.
  2. The inputs are a handful of 0/1 columns (coverage type, screen location)
     plus the quarter. Networks shine on raw, high-dimensional data (images,
     audio, dense sensor streams) where they learn their own representation;
     with a few one-hot columns there is little left for them to discover.
  3. If the features carry little or no signal for this target, no model can
     create it. A bigger model can at best match what the data allow, and at
     worst overfit and score worse on unseen picks.
The script reports the weight counts, the AUC on unseen picks and the AUC on the
training picks, so the reader can see whether the hypothesis held.

HOW THE SCRIPT IS ORGANISED (read top to bottom)
------------------------------------------------
  make_mlp   build one scaled MLP pipeline
  main()     score four models, count their weights, interpret

Run:  python ml_analysis/neural_network_test.py      (takes roughly 3-10 seconds)
"""
import ml_common as C     # first: gives a readable message if numpy/sklearn are missing

import numpy as np
from sklearn.metrics import roc_auc_score
from sklearn.neural_network import MLPClassifier
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler


def make_mlp(hidden_layers):
    """A StandardScaler followed by an MLPClassifier with the given hidden layers.

    The scaler matters more for a network than for logistic regression: unscaled
    inputs can make gradient-based training unstable. alpha=0.01 is a small L2
    penalty and max_iter=2000 gives training room to converge."""
    return make_pipeline(
        StandardScaler(),
        MLPClassifier(hidden_layer_sizes=hidden_layers, max_iter=2000, alpha=0.01,
                      random_state=C.RANDOM_SEED))


def main():
    """Entry point: add two MLPs to the model_comparison.py line-up, using the same
    dataset and folds, and report whether they help or hurt."""
    C.print_header("NEURAL NETWORK TEST - does an MLP improve on this dataset?")
    print("Same pick-outcome dataset and %d-fold split as model_comparison.py, adding a\n"
          "small feed-forward neural network (MLPClassifier) to the mix." % C.CV_FOLDS)

    rows, X, y, feature_names = C.load_pick_data()
    low, high = C.auc_null_band(y)
    print("\nrows: %d, features: %d, positive-outcome rate: %.1f%%"
          % (len(y), len(feature_names), 100 * y.mean()))
    print("no-skill band for AUC (95%%): %.3f to %.3f" % (low, high))

    # Two network sizes, from small to larger, plus the two reference models. The
    # larger the network, the more weights it must learn from the same picks.
    models = {
        "Logistic Regression": C.make_logistic_regression(),
        "Random Forest": C.make_random_forest(),
        "Neural Net - tiny (1x8)": make_mlp((8,)),
        "Neural Net - deeper (16x8)": make_mlp((16, 8)),
    }

    cv = C.make_cv()
    fold_aucs, pooled = {}, {}
    print("\n-- %d-fold cross-validated AUC, identical splits for every model --" % C.CV_FOLDS)
    print("%-28s %9s %8s %8s   %s" % ("model", "AUC mean", "AUC std", "pooled", "vs no-skill band"))
    for name, model in models.items():
        scores, out_of_fold = C.cross_validate_auc(model, X, y, cv)
        fold_aucs[name] = scores
        pooled[name] = roc_auc_score(y, out_of_fold)
        print("%-28s %9.3f %8.3f %8.3f   %s" % (
            name, scores.mean(), scores.std(), pooled[name],
            C.band_position(pooled[name], low, high)))
    best_name = max(fold_aucs, key=lambda name: fold_aucs[name].mean())
    print("\nHighest mean AUC: %s (%.3f)" % (best_name, fold_aucs[best_name].mean()))

    # Fit once on ALL picks to count the weights and to compare the score on the
    # picks the model has seen with the score on unseen picks (the gap shows
    # memorisation).
    print("\n-- Model size and overfitting check (fit once on all %d picks) --" % len(y))
    print("%-28s %14s %9s %8s %7s" % ("model", "size", "train AUC", "CV AUC", "gap"))
    gaps, sizes = {}, {}
    for name, model in models.items():
        model.fit(X, y)
        train_auc = roc_auc_score(y, model.predict_proba(X)[:, 1])
        gaps[name] = train_auc - fold_aucs[name].mean()
        sizes[name] = C.parameter_count(model)
        print("%-28s %14s %9.3f %8.3f %+7.3f" % (
            name, sizes[name], train_auc, fold_aucs[name].mean(), gaps[name]))

    # Interpretation, built from the numbers above.
    means = {name: scores.mean() for name, scores in fold_aucs.items()}
    nets = [name for name in models if name.startswith("Neural")]
    simple = [name for name in models if not name.startswith("Neural")]
    best_net = max(nets, key=lambda name: means[name])
    best_simple = max(simple, key=lambda name: means[name])
    typical_std = float(np.mean([scores.std() for scores in fold_aucs.values()]))
    inside = [name for name in pooled if C.band_position(pooled[name], low, high) == "inside"]
    deeper_weights = int(sizes["Neural Net - deeper (16x8)"].split()[0])

    print("\nINTERPRETATION")
    if len(inside) == len(models):
        print("  Every model, networks included, scores inside the no-skill band (%.3f to\n"
              "  %.3f). A bigger model cannot create signal the features do not hold, which\n"
              "  is point 3 of the hypothesis." % (low, high))
    else:
        above = [name for name in models if C.band_position(pooled[name], low, high) == "above"]
        below = [name for name in models if C.band_position(pooled[name], low, high) == "below"]
        if above:
            C.say("Above the no-skill band (some real signal): %s." % ", ".join(above))
        if below:
            C.say("Below the no-skill band: %s. On unseen data that means noise or "
                  "overfitting, not a rule that works in reverse." % ", ".join(below))
        C.say("Inside the no-skill band: %s." % (", ".join(inside) if inside else "none"))
    difference = means[best_net] - means[best_simple]
    if abs(difference) <= typical_std:
        relation = "within the fold-to-fold noise (%.3f) of" % typical_std
    elif difference > 0:
        relation = "better than, by more than the fold-to-fold noise (%.3f),"  % typical_std
    else:
        relation = "worse than, by more than the fold-to-fold noise (%.3f)," % typical_std
    C.say("The best network (%s, mean AUC %.3f) is %s the best non-network "
          "(%s, %.3f)." % (best_net, means[best_net], relation, best_simple,
                           means[best_simple]))
    C.say("The deeper network has %d weights to learn from %d picks (%.1f weights "
          "per pick). Its AUC is %.3f on the picks it trained on and %.3f on "
          "unseen picks."
          % (deeper_weights, len(y), deeper_weights / float(len(y)),
             means["Neural Net - deeper (16x8)"] + gaps["Neural Net - deeper (16x8)"],
             means["Neural Net - deeper (16x8)"]))
    if abs(difference) <= typical_std or difference < 0:
        print("  So the hypothesis held: a neural network earns nothing extra here. This is\n"
              "  a result about THIS data (a few one-hot columns, a few hundred picks), not\n"
              "  about networks in general; they would need far more data and far richer\n"
              "  inputs, such as the raw tracking coordinates, to be worth their complexity.")
    else:
        print("  The hypothesis did not hold on this run: a network scored clearly higher\n"
              "  than the simpler models. Check that result on different folds before\n"
              "  trusting it.")
    print("\n" + "=" * 78)
    print("Done.")
    print("=" * 78)


if __name__ == "__main__":
    main()
