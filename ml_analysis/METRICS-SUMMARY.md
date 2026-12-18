# Metrics Summary - Every Model, Every Metric, In One Place

This document puts the numbers printed by every script in `ml_analysis/`
side by side, so you can read them without re-running anything. Use
`README.md` for the "what and why" of each script, `CODE-EXPLAINED.md` for
how the code works, and `METRICS-GLOSSARY.md` for what each metric means.

All numbers come from real runs of the scripts in this folder
(`python ml_analysis/<script>.py`) on the 10 tracked games, with the fixed
random seed 42. Re-running gives the same figures. If you change the data
or a model setting, the numbers below go stale - re-run the scripts.

Two ideas are used throughout, so they are explained once, here:

- **Out-of-fold (unseen) predictions.** Every pick is scored by a model
  that never saw it during training (5-fold cross-validation). Numbers
  computed on the training picks themselves would be flattering and are
  only shown, clearly labelled, to measure overfitting.
- **No-skill band.** With 823 picks (449 positive, 374 negative) a model
  with NO real skill still lands at an AUC of about 0.5, give or take luck.
  The 95% luck range is **0.460 to 0.540**. An AUC inside that band cannot
  be told apart from guessing. Only a value above 0.540 would be evidence
  of skill. (Below 0.460 is also not skill - it means noise or overfitting.)

---

## 1. Shot-make probability model (`ml_project.py`, Model 1)

Shots in the event files: 1,459. Skipped because the outcome is unknown: 0.
Skipped because the distance data is missing: 26. Usable: **1,433**
(41.7% made). Held-out test set: **430 shots (179 made)**, a 70/30 split
with seed 42. Four columns feed the model: defender distance, shot
distance, a three-point flag and the shot type (17 feature columns after
one-hot encoding).

| Model | AUC | +/- (95%) | Brier (lower is better) |
|---|---|---|---|
| Logistic regression (ours) | 0.641 | 0.054 | 0.225 |
| Gradient boosting (ours) | 0.582 | 0.055 | 0.243 |
| **Vendor `shotQuality` / 100** | **0.696** | 0.051 | **0.213** |
| Always guess the base rate | 0.500 | - | 0.243 |

Paired bootstrap of the AUC differences (same test shots, 95% range):

| Comparison (first minus second) | Difference | 95% range | Verdict |
|---|---|---|---|
| Logistic regression - gradient boosting | +0.059 | +0.006 to +0.113 | first better |
| Logistic regression - vendor score | -0.055 | -0.106 to -0.003 | vendor better |
| Gradient boosting - vendor score | -0.114 | -0.174 to -0.058 | vendor better |

**Reading:** the vendor's shipped score ranks shots better than either
model trained here, and both differences exclude zero. Gradient boosting
does no better than guessing the base rate on Brier (0.243 vs 0.243): its
ranking is mediocre and its probabilities add nothing. The logistic
regression's largest weights say what you would expect - the farther the
shot (`dist`, -0.604), the lower the chance; the farther the nearest
defender (`def_dist`, +0.341), the higher.

Caveat: this is one split of 430 shots. The +/- column shows how far an AUC
can move by chance alone (about 0.05), which is why the bootstrap ranges
are given.

---

## 2. Empirical-Bayes shrinkage of the switch effect (`ml_project.py`, Model 2)

This is a statistical correction, not a predictive-accuracy metric. It
takes `analysis/project.py`'s per-handler "points per pick against a
switch minus the handler's own season points per pick" (the **delta**) and
asks how much of the spread between handlers is real and how much is
sampling noise.

Peers: handlers with at least 250 direct picks and at least 30 picks
against a switch - **26** of them.

| Quantity | Value |
|---|---|
| Group mean of the raw deltas | -0.024 PPP |
| Variance of the raw deltas | 0.01492 |
| Average sampling variance (noise) | 0.01292 (87% of the spread) |
| Between-handler variance, tau2 (real differences) | 0.00200 (13% of the spread) |
| Marcelinho Huertas - picks vs switch | 111 |
| Marcelinho Huertas - raw delta | -0.238 PPP (standard error 0.086) |
| Marcelinho Huertas - weight on his own number | 0.21 (1.0 = trust the raw value fully) |
| Marcelinho Huertas - shrunk delta | **-0.070 PPP** |
| Rough 95% range of the shrunk delta | -0.147 to +0.008 PPP |

How much the answer depends on the noise assumption (every sampling
variance multiplied by a scale):

| Scale | tau2 | Weight | Shrunk delta |
|---|---|---|---|
| x0.60 | 0.00717 | 0.62 | -0.156 |
| x0.75 | 0.00523 | 0.48 | -0.128 |
| **x1.00 (default)** | 0.00200 | 0.21 | **-0.070** |
| x1.25 | 0.00000 | 0.00 | -0.024 |
| x1.50 | 0.00000 | 0.00 | -0.024 |

**Reading:** the direction agrees with `project.py` (Huertas has the 2nd
most negative raw delta of the 26 peers, and the shrunk number is still
negative). The size does not: about 87% of the spread between handlers is
what sampling noise alone would produce, so an extreme raw number is
partly luck. The shrunk figure is about **-0.07 PPP**, and depending on the
noise assumption it runs from -0.156 to -0.024. The rough 95% range
includes zero. So this check does **not** confirm the raw -0.238; it says
the true effect is probably smaller and is less certain than the raw
table suggests.

Note: an earlier version of this script divided the group variance by each
handler's sample size, which made the weight come out at 0.99 and the
result look like a confirmation. That calculation was circular and has
been replaced by the standard-error formula above (`points_per_pick_se`
in `analysis/project.py`).

---

## 3. Random Forest on pick outcomes (`pick_outcome_model.py`)

Target: a direct pick is **positive** when the ball handler scored or
created a scoring chance. 823 direct picks, 449 positive (54.6%), 15
feature columns, 5-fold stratified cross-validation.

| Metric | Value |
|---|---|
| AUC per fold | 0.492, 0.439, 0.452, 0.535, 0.532 |
| AUC mean / std across folds | 0.490 / 0.040 |
| AUC, all folds pooled | 0.486 |
| No-skill band (95%) | 0.460 to 0.540 |
| Verdict | inside the band - no detectable skill |

Two kinds of importance, which answer different questions:

| Feature | Gini importance (what the forest USED) | Permutation importance (what HELPS on unseen picks) |
|---|---|---|
| period (quarter) | 0.429 | +0.017 |
| locationType=middle | 0.086 | - |
| bhrDefType=over | 0.075 | +0.007 |
| scrDefType=show | 0.074 | -0.001 |
| bhrDefType=switch | 0.052 | +0.006 |
| scrDefType=switch | 0.047 | +0.010 |

Every other feature has a permutation importance of about zero. A dash
means the value was not among the ten largest printed by the script.
`period` has a high Gini value partly because it takes many values, which
makes it easy for trees to split on it; the permutation column, measured
on unseen picks, shows it adds almost nothing (+0.017 AUC).

The model's own predicted chance of a positive outcome, by coverage
(a class-balanced score, so it hovers near 0.5):

| Coverage | Huertas: picks | Observed | 95% interval | Model | League: picks | Observed | 95% interval | Model |
|---|---|---|---|---|---|---|---|---|
| over | 24 | 87.5% | 69.0 - 95.7 | 0.487 | 567 | 55.7% | 51.6 - 59.8 | 0.510 |
| under | 10 | 80.0% | 49.0 - 94.3 | 0.487 | 125 | 55.2% | 46.5 - 63.6 | 0.511 |
| switch | 4 | 75.0% | 30.1 - 95.4 | 0.444 | 119 | 49.6% | 40.8 - 58.4 | 0.457 |
| ice | - | - | - | - | 10 | 40.0% | 16.8 - 68.7 | 0.476 |
| blitz | - | - | - | - | 2 | 50.0% | 9.5 - 90.5 | 0.504 |

**Reading:** AUC 0.486 is inside the no-skill band, so on unseen picks the
model ranks positive outcomes no better than chance. Coverage type, screen
location and quarter, as recorded here, do not predict whether a pick
ends well. Consequences: the "model" column carries no reliable
information, the importance rankings rank noise, and this script neither
confirms nor contradicts the `project.py` finding about switches. That
finding rests on the season tables (more picks, same coverage
definitions), not on this model. Huertas has only 38 direct picks in these
10 games (all in one game), so even a good model could say little about
him; the wide intervals show it.

---

## 4. Model comparison - AUC (`model_comparison.py`)

Identical 5-fold splits and identical data for all three models.

| Model | AUC mean | AUC std | Pooled | vs no-skill band | Fold scores |
|---|---|---|---|---|---|
| Logistic regression | 0.465 | 0.032 | 0.463 | inside | 0.485, 0.413, 0.480, 0.444, 0.502 |
| **Random forest** | **0.490** | 0.040 | 0.486 | inside | 0.492, 0.439, 0.452, 0.535, 0.532 |
| Gradient boosting | 0.465 | 0.028 | 0.462 | inside | 0.477, 0.440, 0.426, 0.501, 0.483 |

Cost, size and overfitting (each model refitted once on all 823 picks;
"gap" = AUC on the picks it trained on minus AUC on unseen picks). Fit
times are one measurement and change from run to run (and with machine
load); the AUC columns do not:

| Model | Fit time | Size | Train AUC | CV AUC | Gap |
|---|---|---|---|---|---|
| Logistic regression | 0.01 s | 16 weights (15 + intercept) | 0.539 | 0.465 | +0.074 |
| Random forest | 0.43 s | 300 trees | 0.592 | 0.490 | +0.102 |
| Gradient boosting | 0.22 s | 150 trees | 0.630 | 0.465 | +0.164 |

**Reading:** all three models are inside the no-skill band, so asking
which is "best" has no meaningful answer. The gap between the best and the
worst mean AUC is 0.025, smaller than the typical fold-to-fold spread of a
single model (0.033): that is noise. The three differ mostly in how much
they overfit - gradient boosting fits its training picks best (0.630) and
unseen picks worst, a gap of +0.164, which is exactly what
cross-validation is there to expose.

---

## 5. Full metric suite (`metrics_report.py`)

Out-of-fold predictions for every pick, threshold 0.5. For 823 picks the
accuracy has a 95% margin of about +/- 0.034 (it is a proportion). A
model that always answers "positive" would score 0.546 on accuracy, and a
constant base-rate guess scores Brier 0.248 and log loss 0.689.

| Model | Accuracy | Precision | Recall | F1 | AUC | Brier | Log loss |
|---|---|---|---|---|---|---|---|
| Logistic regression | 0.482 | 0.526 | 0.523 | 0.525 | 0.463 | 0.259 | 0.725 |
| Random forest | 0.499 | 0.545 | 0.499 | 0.521 | 0.486 | 0.254 | 0.700 |
| Gradient boosting | 0.485 | 0.521 | 0.695 | 0.595 | 0.462 | 0.274 | 0.778 |
| *Reference: constant guess* | *0.546* | - | - | - | *0.500* | *0.248* | *0.689* |

Confusion matrices (rows = actual, columns = predicted):

| Model | TN | FP | FN | TP | Called positive |
|---|---|---|---|---|---|
| Logistic regression | 162 | 212 | 214 | 235 | 54.3% |
| Random forest | 187 | 187 | 225 | 224 | 49.9% |
| Gradient boosting | 87 | 287 | 137 | 312 | 72.8% |

(The pooled out-of-fold AUCs in this table are the same pooled values as
in section 4.)

**Reading:** no model beats the always-"positive" baseline (0.546) on
accuracy by more than its margin; all three are below it. Every Brier
score and log loss is worse than the constant base-rate guess. Gradient
boosting's higher F1 (0.595) comes from calling 72.8% of picks positive
(while 54.6% really are), which inflates recall (0.695); it is not a
better decision rule - its precision (0.521) and log loss (0.778, the
worst of the three) tell the real story. AUC and these metrics agree:
coverage, location and quarter are not enough for an automated decision
rule.

---

## 6. Neural network test (`neural_network_test.py`)

Hypothesis, stated before running: a small neural network will not beat
the simpler models on 823 picks of mostly one-hot columns. Same data and
same 5-fold splits as sections 4 and 5.

| Model | AUC mean | AUC std | Pooled | vs no-skill band | Weights / trees | Train AUC | Gap |
|---|---|---|---|---|---|---|---|
| Logistic regression | 0.465 | 0.032 | 0.463 | inside | 16 weights | 0.539 | +0.074 |
| **Random forest** | **0.490** | 0.040 | 0.486 | inside | 300 trees | 0.592 | +0.102 |
| Neural net - tiny (1x8) | 0.463 | 0.043 | 0.459 | **below** | 137 weights | 0.568 | +0.105 |
| Neural net - deeper (16x8) | 0.468 | 0.032 | 0.469 | inside | 401 weights | 0.569 | +0.101 |

**Reading:** the hypothesis held. The best network (0.468) is within the
fold-to-fold noise (0.037) of the best non-network (random forest, 0.490),
so a network earns nothing extra. The tiny network's pooled AUC (0.459) is
marginally below the band, which means noise or overfitting, not a rule
that works in reverse. The deeper network has 401 weights to learn from
823 picks (0.5 weights per pick), so it can memorise: its AUC is 0.569 on
the picks it trained on and 0.468 on unseen picks. This is a result about
THIS data (a few one-hot columns, a few hundred picks), not about neural
networks in general.

---

## Overall conclusion across every metric in this folder

| Question | Answer |
|---|---|
| Does a custom shot-make model beat the vendor's `shotQuality` field? | **No** - the vendor score is better on both AUC (0.696 vs 0.641 and 0.582) and Brier (0.213 vs 0.225 and 0.243); the AUC differences exclude zero. |
| Does empirical-Bayes shrinkage confirm the headline switch effect? | **Not its size.** The direction stays negative, but the raw -0.238 shrinks to about -0.07 PPP (range -0.156 to -0.024 across noise assumptions), and the rough 95% range includes zero. |
| Can coverage + location + quarter predict pick outcomes? | **No** - every model's AUC is inside the no-skill band (0.460 to 0.540), and accuracy is below the 0.546 baseline. |
| Does model CHOICE matter? | **No** - all models are inside the band, and the best-to-worst gap (0.025) is smaller than the fold-to-fold noise (0.033). The real difference is overfitting: gradient boosting +0.164, forest +0.102, logistic regression +0.074. |
| Do the ML models support or contradict `project.py`'s switch finding? | **Neither.** They cannot predict outcomes at all, so they say nothing about the switch effect. Only the empirical-Bayes check speaks to it, and it says "direction yes, size probably much smaller". |

These are honest, non-overstated results. The ML work in this folder did
not find a more powerful predictive model than the data already contains,
and it did not independently validate the headline number. What it does
add is a measured reason to treat `project.py`'s -0.238 PPP switch penalty
as an upper estimate rather than a settled figure, and a clear statement
of what these features cannot do.
