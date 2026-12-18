# The ML Scripts, Explained Block by Block

This is the `ml_analysis/` equivalent of `docs/CODE-EXPLAINED.md`: a plain
English walkthrough of what each block of code in this folder does and why
it is there, for readers who are not fluent in Python or scikit-learn. It
describes the code as it is now. If you change a script, change the
matching section here.

There are six Python files:

| File | Kind | What it is for |
|---|---|---|
| `ml_common.py` | library (do not run) | The shared dataset, label, model recipes and statistics helpers. |
| `ml_project.py` | script | Model 1: a learned shot-make model vs the vendor score. Model 2: empirical-Bayes shrinkage of the switch effect. |
| `pick_outcome_model.py` | script | A random forest that tries to predict how a pick-and-roll ends, with feature importances. |
| `model_comparison.py` | script | The same task with logistic regression, random forest and gradient boosting, side by side. |
| `metrics_report.py` | script | Accuracy, precision, recall, F1, Brier, log loss and confusion matrices for those three models. |
| `neural_network_test.py` | script | Does a small neural network do any better? |

The four pick-outcome scripts all import their dataset, label, folds and
model settings from `ml_common.py`, so "the same dataset" is true by
construction. `ml_common.py` in turn loads `analysis/project.py` as a module
(called `P`), so file paths, the subject, the thresholds and the data
loaders have exactly one definition for the whole repo.

---

## Contents
1. The two ideas you need first
2. `ml_common.py` top to bottom
3. `ml_project.py` top to bottom
4. `pick_outcome_model.py` top to bottom
5. `model_comparison.py` top to bottom
6. `metrics_report.py` top to bottom
7. `neural_network_test.py` top to bottom
8. Common questions

---

## 1. The two ideas you need first

**Unseen picks (cross-validation).** A model that is graded on the same
picks it learned from will look good even if it learned only noise. So
the data is split into 5 parts ("folds"). The model learns from 4 parts and
is graded on the 5th, five times over, so each pick is graded exactly once,
by a model that never saw it. Every score in this folder that matters comes
from such unseen picks. The few training-set scores that are printed are
labelled as such, and only to measure overfitting.

**The no-skill band.** With 823 picks, 449 of them positive, even a model
that has learned nothing scores an AUC of about 0.5, give or take luck. The
give-or-take is computed (`auc_null_band`) and comes out as **0.460 to
0.540**. An AUC inside that band is indistinguishable from guessing. Every
script prints each AUC next to the band, so "0.490" is never presented as if
it meant something.

---

## 2. `ml_common.py` top to bottom

### The import guard

```python
try:
    import numpy as np
    from sklearn... import ...
except ImportError as import_error:
    raise SystemExit("The scripts in ml_analysis/ need numpy and scikit-learn.\n...")
```
If numpy or scikit-learn is missing, you get one readable message with the
install command (`pip install numpy scikit-learn`) instead of a Python
traceback. Every script imports `ml_common` as its very first line for this
reason.

### The shared settings

| Name | Value | Meaning |
|---|---|---|
| `RANDOM_SEED` | 42 | Fixes every random choice (fold assignment, forest trees, bootstrap), so a re-run gives the same numbers. |
| `CV_FOLDS` | 5 | Number of cross-validation parts. |
| `POSITIVE_TAGS` | FGM, FGM3, AST, AST0, AST2, AST3, ASTF | Which ball-handler outcome tags make a pick "positive" (see below). |
| `CATEGORICAL_FIELDS` | bhrDefType, scrDefType, locationType | The text columns that become 0/1 columns. |

### `_load_project()` and `P`

Imports `analysis/project.py` as a module without running its analysis
(`project.py` only defines constants and functions until `main()` is
called). While importing, it switches off Python's byte-code caching so
that running an ML script never leaves a stray `analysis/__pycache__`
folder behind. The result is `P`, used everywhere as `P.SUBJECT`,
`P.load_events(...)`, `P.wilson_confidence_interval(...)` and so on.

### Printing helpers

- `print_header(title)` prints a banner of `=` characters.
- `say(text, indent, bullet, width)` prints a paragraph wrapped to 78
  columns. Sentences that contain computed numbers can be written over
  several source lines and still never run past the page.
- `wrap_names(label, names)` does the same for a "label : name, name, ..."
  line, with the colon lined up with the other summary lines.

### The label: `positive_outcome(pick)`

```python
tags = pick.get("bhrOutcomes") or []
return 1 if any(tag in POSITIVE_TAGS for tag in tags) else 0
```
`bhrOutcomes` is a list of short tags for what happened to the ball handler
on that pick (definitions: `opendata-basketball/docs/data_dictionary/touches.md`).
A pick is **positive** if any tag is one of:

| Tag | Meaning |
|---|---|
| FGM, FGM3 | The handler made a 2- or 3-point shot himself. |
| AST, AST2, AST3 | The handler passed to a teammate who shot, and it counted as an assist. |
| AST0 | An assist OPPORTUNITY: the teammate shot and missed. |
| ASTF | An assist OPPORTUNITY: the teammate was fouled on the shot. |

So the label means **"the handler scored or created a scoring chance"**. It
is NOT "made a shot or got an assist": AST0 and ASTF are chances that did
not become baskets. Turnovers, free throws and plain passes are 0. This is
a different thing from the "screener+" rate in `analysis/analyze.py`.

### `build_dataset()`

Walks the 10 tracked games and collects every **direct** pick into a small
dictionary: `bhrDefType`, `scrDefType`, `locationType` (text),
`period` (1-4, 5 = overtime), `label`, and also `gameId` and `handlerId`.
"Direct" is the data provider's own flag: the pick ended with a shot, an
assist chance or a foul by the handler or the screener right after the
screen (about half of all pick events). The season tables used by
`project.py` count only direct picks too, so the two analyses stay on the
same footing. `gameId` and `handlerId` are kept because a player's id can be
different from game to game (see `subject_pick_mask` below).

### `one_hot_encode(rows)`

A model needs numbers, but `over`, `under`, `switch` are words. One-hot
encoding makes one 0/1 column per value: a pick where the handler's defender
went over gets 1 in `bhrDefType=over` and 0 in the other `bhrDefType=...`
columns. Why not number them 1, 2, 3? Because that would tell the model that
switch is "more than" over, which is meaningless. `period` is added as a
plain number (1-5). Column order is fixed (fields in the given order,
values alphabetical, then `period`), so every run and every script sees the
same 15 columns.

### `load_pick_data()`

The three steps above in one call; returns `rows, X, y, feature_names`
(`X` = the 823 x 15 table of numbers, `y` = the 823 labels). It stops with a
readable message if there are no picks, so later code never divides by zero.

### `subject_pick_mask(rows)`

Returns True for the rows whose ball handler is the subject (Marcelinho
Huertas). His numeric id is looked up **per game** with
`P.subject_ids_by_game()` and compared with that game's `handlerId`. An
earlier version looked up his id in the first game only, which would have
silently missed his picks in any game where the data uses another id for him.

### The model recipes

Each recipe returns a fresh, untrained model, so all scripts use identical
settings:

| Function | What it builds |
|---|---|
| `make_cv()` | `StratifiedKFold(5, shuffle, seed 42)`: 5 folds, each with the same share of positives. One splitter is reused for every model, so every model sees exactly the same folds. |
| `make_logistic_regression()` | A `StandardScaler` followed by logistic regression (`class_weight="balanced"`). The scaler puts `period` (1-5) on the same footing as the 0/1 columns. |
| `make_random_forest()` | 300 shallow trees (`max_depth=5`, `min_samples_leaf=15`), `class_weight="balanced"`. Shallow trees and big leaves keep it from memorising a few hundred rows. |
| `make_gradient_boosting()` | 150 small trees (`max_depth=3`, `learning_rate=0.08`) added one at a time, each fixing the previous ones' mistakes. No class weights. |

`class_weight="balanced"` makes the model treat positives and negatives as
equally important. Side effect: its predicted probabilities are not
calibrated (they hover near 0.5). Read their order, not their size.

### `cross_validate_auc(model, X, y, cv)`

```python
for train_index, test_index in cv.split(X, y):
    fitted = clone(model).fit(X[train_index], y[train_index])
    held_out = fitted.predict_proba(X[test_index])[:, 1]
    probabilities[test_index] = held_out
    fold_aucs.append(roc_auc_score(y[test_index], held_out))
```
For each fold: make a fresh copy of the model, train it on the training
part, predict the held-out part. It returns two things: the AUC of each
fold, and one **out-of-fold probability for every pick** (each from the fold
that held it out). The per-fold AUCs give the mean and spread; the
out-of-fold probabilities give the pooled AUC, the accuracy, the confusion
matrix and so on, over all 823 picks.

### `parameter_count(model)`

Says how big a fitted model is: logistic regression and neural nets in
weights (including intercepts - 15 + 1 = 16 for logistic regression;
15x8+8 + 8x1+1 = 137 for the 1x8 network), forests and boosted models in
trees.

### The trust helpers

- `auc_null_band(y)` returns the (low, high) no-skill band: 0.5 +/-
  1.96 x sqrt((n_pos + n_neg + 1) / (12 x n_pos x n_neg)). This is the
  standard Mann-Whitney result for a useless model. It is an approximation
  when applied to an average of folds, but the right order of magnitude.
- `band_position(auc, low, high)` says "inside", "above" or "below". Below
  the band on unseen data means noise or overfitting, not a rule that works
  in reverse.
- `describe_auc(auc, y)` turns that into one phrase for the reports.
- `auc_standard_error(auc, n_pos, n_neg)` is the Hanley-McNeil (1982)
  standard error of an AUC. Times 1.96 it gives the "+/-" column in
  `ml_project.py`.
- `bootstrap_auc_difference(y, scores_a, scores_b, n_boot=1000, seed=RANDOM_SEED)`
  resamples the rows 1,000 times (`n_boot`), scores both models on the SAME
  resample each time, and returns the observed AUC difference plus its 95%
  range (2.5th to 97.5th percentile). If the range contains 0, the two models
  cannot be told apart on this sample.

---

## 3. `ml_project.py` top to bottom

Two independent checks, run one after the other by `main()`.

### Model 1 - can we beat the vendor's shot score?

**`build_shot_dataset()`** collects every shot of the 10 games with four
inputs: `def_dist` (feet to the nearest defender), `dist` (feet from the
hoop), `three` (1 for a three-point attempt) and `type_*` (one 0/1 column per
shot type: layup, dunk, hook ...). A shot is skipped, and counted, when its
outcome is unknown or when its distances are missing: a model cannot learn
from, or be graded on, a shot without a label or features. On the real data:
1,459 shots in the files, 0 without an outcome, 26 without distance data,
**1,433 usable** (41.7% made). The vendor's `shotQuality` (0-100) is kept in
a separate array and is never a model input, so the comparison is "our model
vs their number", not "our model trained on their number".

**`section_shot_model()`**:
1. `train_test_split(..., test_size=0.30, stratify=y, random_state=42)` holds
   back 30% of the shots (430, of which 179 were made) as a test set that no
   model sees in training.
2. A logistic regression (behind a scaler) and the shared gradient boosting
   recipe are trained on the other 70%.
3. The vendor score divided by 100 is read as a make probability. Any test
   shot without a vendor score is dropped from ALL comparisons (here none),
   so every model is graded on the same shots.
4. Each model gets **AUC** (how well it ranks makes above misses; 0.5 =
   guessing), a **+/-** (1.96 x the Hanley-McNeil standard error: how far
   that AUC can move by chance) and a **Brier score** (mean squared gap
   between predicted probability and the 0/1 result; lower is better). A
   fourth row, "always predict the base rate", is the reference to beat.
5. The bootstrap prints the AUC differences with their 95% range and a
   verdict from `paired_verdict(low, high)`: "first better" when the whole
   range is above 0, "second better" when it is all below 0, otherwise
   "no clear gap".
6. The logistic regression's standardised coefficients and the boosting
   model's importances are printed so the score table is not the only thing
   to trust.
7. The interpretation is written from the numbers: here both of our models
   rank shots worse than the vendor score and both ranges exclude zero.
   Gradient boosting's Brier score equals the base-rate guess, and the script
   says so.

### Model 2 - how much of the switch penalty is noise?

`analysis/project.py` step 3B.4 compares each handler's points per pick
(PPP) against a switch with his own season PPP, the **delta**. For Huertas it
is -0.238, the 2nd most negative of 26 peers. The most extreme value in a
group of 26 is partly luck, and a delta built from 40 picks is noisier than
one built from 110. Empirical-Bayes shrinkage corrects for this.

**`collect_switch_deltas(pick_rows)`** keeps the handlers with at least
`P.PEER_MIN_PICKS` (250) direct picks and at least `P.PEER_COVERAGE_MIN_PICKS`
(30) picks against a switch, and for each returns:
- `raw delta = PPP against switch - season PPP`;
- `variance = points_per_pick_se(season PPP, n_switch, n_all) ** 2`, the
  sampling variance of that delta, computed by the same function
  `project.py` uses.

**`empirical_bayes(raw_deltas, sampling_variances)`** is four lines of
arithmetic:

```
group_mean = average of the raw deltas
spread     = variance of the raw deltas across handlers
tau2       = max(spread - average sampling variance, 0)    real differences
weight_i   = tau2 / (tau2 + variance_i)
shrunk_i   = group_mean + weight_i * (raw_i - group_mean)
```
The spread across handlers has two parts: real differences between
handlers (`tau2`) and sampling noise. Whatever is left after subtracting
the noise is real. A handler with a large noise variance gets a small
weight and is pulled hard toward the group mean.

**Worked example for Huertas** (numbers from the real run): standard error
0.086, so variance 0.0074. Spread 0.01492 minus average noise 0.01292 gives
`tau2` = 0.00200. Weight = 0.00200 / (0.00200 + 0.0074) = **0.21**. Shrunk =
-0.024 + 0.21 x (-0.238 - (-0.024)) = **-0.070**. About 87% of the spread is
noise (0.01292 / 0.01492) and 13% looks real.

**`section_shrinkage_model()`** prints the table for all 26 peers (raw delta,
SE, weight, shrunk, the subject marked `<<<`), the variance split, a
**sensitivity table** and the subject's result. The sensitivity table repeats
the whole calculation with every variance multiplied by 0.6, 0.75, 1.0, 1.25
and 1.5, because the variance formula is an approximation: with the noise
assumed lower, Huertas's shrunk delta is -0.156; with it assumed higher than
the formula, it collapses to the group mean (-0.024). The "rough 95% range"
is the shrunk value +/- 1.96 x sqrt(weight x variance) = -0.147 to +0.008; it
ignores the uncertainty in the group mean and in `tau2`, so it is
optimistic, and it includes zero even so.

The interpretation is written from the numbers: direction agrees with
`project.py`, magnitude is uncertain, and the raw -0.238 is probably an
overstatement. If the numbers ever came out differently (for example
`tau2 = 0`, or the shrunk value flipping sign), different sentences are
printed.

*History note:* an earlier version set the noise variance to
`grand variance / n_i`. That is circular (it uses the spread being tested as
the noise estimate), and it produced a weight of 0.99 and a "confirmation".
It was replaced by the standard-error formula above.

---

## 4. `pick_outcome_model.py` top to bottom

Question: from the defence's choices (how the handler's defender plays the
screen, how the screener's defender plays it, where the screen is set, the
quarter), can a model predict whether a direct pick ends positively?

**`main()`**, step by step:
1. `C.load_pick_data()`: 823 direct picks, 449 positive (54.6%), 15 columns.
2. Cross-validate a random forest (`C.cross_validate_auc`). Prints the AUC of
   each fold, the mean and standard deviation, the pooled AUC (all 823
   out-of-fold probabilities together), the no-skill band and the verdict.
   Result: pooled 0.486, inside the band 0.460-0.540.
3. **Two kinds of feature importance**, which answer different questions:
   - *Gini importance*: fit the forest on all picks and see how much each
     column was used to split the trees. It describes what the model USED. It
     favours columns with many values (here `period`) and is measured on the
     training picks.
   - *Permutation importance*
     (`out_of_fold_permutation_importance`): in each fold, shuffle one
     column of the unseen part and see how much the AUC falls. It describes
     what HELPS on new picks. Values near zero or negative mean "no use".
     Here `period` is first with Gini 0.429 but only +0.017 by permutation.
4. **`coverage_table(...)`** prints, for the subject and then for all
   handlers, each coverage type with its pick count, the OBSERVED positive
   rate with a 95% Wilson interval (`P.wilson_confidence_interval`; wide for
   small groups), and the model's average out-of-fold predicted probability.
5. The interpretation chooses one of three texts depending on whether the
   pooled AUC is inside, above or below the band. On the real data it is
   inside, so the script says that the model column and the importance
   tables carry no reliable information and that the script neither confirms
   nor contradicts the `project.py` switch finding.

Huertas has only 38 direct picks here, all in one of the 10 games (id 59122
in game 184439). Only 4 of them were against a switch, so no model could say
anything useful about him; the intervals show it.

---

## 5. `model_comparison.py` top to bottom

Question: does the choice of model matter?

- `build_models()` returns the three recipes from `ml_common.py`: logistic
  regression (a weighted sum, the simplest sensible model), random forest and
  gradient boosting.
- Step 1 loads the shared dataset and prints the no-skill band.
- Step 2 cross-validates each model with the SAME splitter object and prints
  mean, standard deviation, pooled AUC and band position, then the per-fold
  scores.
- Step 3 fits each model once on all picks and prints fit time, size
  (weights or trees), AUC on the training picks, AUC on unseen picks and the
  **gap** between them. A large gap means the model memorised noise. Fit
  times change from run to run; the AUCs do not.
- Step 4 builds the interpretation from the numbers. It checks whether all
  models are inside the band, compares the best-to-worst difference with the
  typical fold-to-fold spread (a difference no larger than that spread is
  noise), checks whether logistic regression keeps up with the best, and names
  the model with the biggest overfitting gap if it is above 0.05.

On the real data: all three are inside the band; the best-to-worst gap is
0.025 against a typical spread of 0.033; gradient boosting overfits most
(+0.164).

---

## 6. `metrics_report.py` top to bottom

AUC does not depend on a cut-off. This script asks what would happen if a
model were used with a real rule, "call the pick positive when the predicted
probability is at least 0.5" (`THRESHOLD`).

All numbers come from **out-of-fold** predictions
(`C.cross_validate_auc`), so every one of the 823 picks is scored by a model
that never saw it. `report_full_metrics(...)` prints, for each model:

| Metric | Plain-English meaning |
|---|---|
| accuracy +/- margin | Share of correct calls. The margin is 1.96 x sqrt(acc x (1-acc) / n), the noise of a proportion (about 0.034 here). Printed next to the always-majority baseline (0.546). |
| precision | Of the picks called positive, the share really positive. |
| recall | Of the really positive picks, the share caught. |
| F1 | The harmonic mean of precision and recall. |
| AUC | Ranking quality, with its no-skill band verdict. |
| Brier score, log loss | Quality of the predicted probabilities, each printed next to a constant base-rate guess. Log loss punishes confident mistakes hard; predictions are clipped to [1e-6, 1-1e-6] so one extreme mistake cannot give an infinite value. |
| confusion matrix | Counts of true/false negatives and positives (`labels=[0, 1]` keeps it 2 x 2 even if a model never predicts one class). |

A model shows skill on accuracy only if it beats the majority baseline by
MORE than the margin. A note explains the 0.5 cut-off: models with
`class_weight="balanced"` call about half of all picks positive, and gradient
boosting (no weights) calls 73%, while only 55% really are, so some accuracy
is lost to the cut-off alone. That is why AUC and its band are the cleaner
test. Gradient boosting's high F1 (0.595) is an artefact of calling most picks
positive, which inflates recall.

---

## 7. `neural_network_test.py` top to bottom

Question: does a small neural network do any better? The hypothesis is
written in the file header BEFORE the numbers: networks have many weights and
need far more rows than 823; the inputs are a few 0/1 columns, where networks
have nothing to discover; and if the features carry no signal, no model can
create it.

- `make_mlp(hidden_layers)` builds a `StandardScaler` followed by an
  `MLPClassifier` (`alpha=0.01` small L2 penalty, `max_iter=2000`). The scaler
  matters more here than for logistic regression: unscaled inputs make
  gradient-based training unstable.
- `main()` scores four models on the same folds: logistic regression, random
  forest, a tiny network (one hidden layer of 8) and a deeper one (16 then 8).
  It prints the usual AUC table, then the size and overfitting table:
  137 and 401 weights for the two networks. The interpretation compares the
  best network with the best non-network against the fold-to-fold noise, and
  reports the weights per pick (401 / 823 = 0.5).

On the real data the best network (0.468) is within the noise of the best
non-network (random forest, 0.490), and the tiny network's pooled AUC (0.459)
is marginally below the band. The hypothesis held. The script says this is a
statement about this data, not about networks in general.

---

## 8. Common questions

**Why seed 42 everywhere?** So that two runs give identical numbers.
Changing `RANDOM_SEED` in `ml_common.py` changes the folds and moves every
AUC by a little; the conclusions (everything inside the band) are not
expected to change, but the exact figures in `METRICS-SUMMARY.md` would.

**Why is the vendor score divided by 100?** `shotQuality` runs 0-100; as a
make probability it must be 0-1.

**Why can the AUC be below 0.5?** On unseen data a model that learned only
noise lands randomly around 0.5, sometimes below. It does NOT mean the
opposite rule works. The scripts label this "below the no-skill band".

**Why is `period` first in the Gini table but not in the permutation table?**
Gini importance rewards columns with many distinct values and is measured on
the training picks. Permutation importance, measured on unseen picks, shows
that shuffling `period` costs only +0.017 AUC.

**Why not R-squared, MAE or RMSE?** Those score models that predict a
number. Every model here predicts yes/no. See `METRICS-GLOSSARY.md`.

**What changes if I add a game or change a model setting?** Re-run the
scripts; the printed text adapts (the band, the verdicts, the sentences are
computed from the numbers). The tables in `METRICS-SUMMARY.md` and `README.md`
are copies of one run and must be updated by hand.

**Where do I change a model's settings?** In `ml_common.py` (`make_*`
functions), once. All scripts pick the change up.
