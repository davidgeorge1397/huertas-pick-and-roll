# ML Companion Analysis

A separate, ML-based companion to `analysis/project.py`, kept in its own
folder so the main analysis stays stdlib-only and runnable on a bare machine.

**New to this?** Start with [`START-HERE.md`](START-HERE.md) - a
complete-beginner, no-jargon walkthrough of what this folder is and what it
found.

**Where things are**

| If you want... | Open |
|---|---|
| A plain-language tour | [`START-HERE.md`](START-HERE.md) |
| Every number from every script, side by side | [`METRICS-SUMMARY.md`](METRICS-SUMMARY.md) |
| What each metric word means (and why R2/MAE/RMSE are never used) | [`METRICS-GLOSSARY.md`](METRICS-GLOSSARY.md) |
| The code explained block by block | [`CODE-EXPLAINED.md`](CODE-EXPLAINED.md) |
| How the folder came to be, and what was corrected later | [`SESSION-LOG.md`](SESSION-LOG.md) |

**Requires:** `numpy`, `scikit-learn` (`pip install numpy scikit-learn`).
If either is missing, every script stops with a message that says so.

**Run from the project folder:** `python ml_analysis/<script>.py`

| Script | What it answers | Takes about |
|---|---|---|
| `ml_project.py` | Can we beat the vendor's shot-quality score? How much of the switch penalty is noise? | 6-15 s |
| `pick_outcome_model.py` | Can the defensive choice predict how a pick ends? | 10-22 s |
| `model_comparison.py` | Does the choice of model family matter? | 3-7 s |
| `metrics_report.py` | The same models in accuracy, precision, recall, F1, confusion matrix | 3-6 s |
| `neural_network_test.py` | Does a small neural network help? | 4-8 s |
| `improved_models.py` | Do richer, leak-free inputs and a stricter test make the shot and pick models better? | 18-50 s |
| `ml_common.py` | Not a script: the dataset, label, encoder, model settings and AUC helpers all the others share | - |

The times were measured on one Windows PC (Python 3.10, scikit-learn 1.7.2) on two
different days, and the range shows both; they depend on the machine and on what else it
is running.

All results below come from one run of the scripts as they are in this
folder; every script fixes its random seed, so a re-run prints the same
numbers.

## The shared pick dataset (`ml_common.py`)

Four of the five scripts use the same table: **823 direct picks** from the 10
tracked games, one row per pick. "Direct" is the data provider's own flag (the
pick ended with a shot, an assist chance or a foul by the ball handler or the
screener right after the screen); it matches what the season tables count.
Features are the defensive choices: `bhrDefType` (how the ball handler's
defender plays the screen), `scrDefType` (the screener's defender),
`locationType` (where the screen is set) and `period` - 15 columns after
one-hot encoding.

**The label.** A pick is positive (449 of 823, 54.6%) when the ball handler's
outcome list contains any of `FGM`, `FGM3` (he made a shot), `AST`, `AST2`,
`AST3` (he made an assist) or `AST0`, `ASTF` (an assist OPPORTUNITY - the
teammate missed the shot or was fouled). So "positive" means **the handler
scored or created a scoring chance**; it is not "made a shot or got an
assist", because `AST0` and `ASTF` did not produce a basket. Definitions:
`opendata-basketball/docs/data_dictionary/touches.md`.

Before this revision each script carried its own copy of this code; they now
all import it from `ml_common.py`, so the scripts cannot drift apart.

**How to read an AUC here.** AUC is 0.5 for a model that has learned nothing,
but on 823 picks a useless model still lands anywhere from about 0.46 to 0.54
by luck. The scripts print that **no-skill band** next to every AUC, and an
AUC inside it means "no detectable skill". An AUC *below* the band on unseen
data is noise or overfitting, not a rule that works in reverse.

## ml_project.py

### Model 1 - learned shot-make model vs the vendor's `shotQuality`

Trains logistic regression and gradient boosting on defender distance, shot
distance, three-point flag and shot type, and grades them with the vendor's
own score (0-100, read as a probability) on the same held-out shots. Of 1,459
shots in the event files, 26 lack a distance and are skipped, leaving 1,433
(41.7% made); the test set is 30% of them (430 shots, 179 made).

| model | AUC (+/- 95% margin) | Brier (lower better) |
|---|---|---|
| logistic regression (ours) | 0.641 (0.054) | 0.225 |
| gradient boosting (ours) | 0.582 (0.055) | 0.243 |
| vendor `shotQuality` / 100 | 0.696 (0.051) | 0.213 |
| always predict the base rate | 0.500 | 0.243 |

Paired bootstrap on the same test shots: the vendor score ranks shots better
than our logistic regression (AUC difference -0.055, 95% range -0.106 to
-0.003) and much better than gradient boosting (-0.114, range -0.174 to
-0.058); logistic regression beats gradient boosting (+0.059, range +0.006
to +0.113). Gradient boosting's Brier score equals the constant base-rate
guess, so its probabilities add nothing. **Conclusion: a from-scratch model on
these few features does not beat the shipped score.** One split of 430 shots
is a small sample, so the margins matter - but the vendor's lead is outside
them.

### Model 2 - empirical-Bayes shrinkage of the switch penalty

`project.py` step 3B.4 compares each handler's points per pick (PPP) against a
switch with his own season PPP. Subject: -0.238 PPP, the second most negative
of 26 peers. The most extreme delta in a group of 26 is partly luck, so the
script shrinks every delta toward the group mean by the amount its sampling
noise deserves:

* sampling variance of each delta: `PPP*(2-PPP)*(1/n_switch - 1/n_all)`, the
  same formula as `points_per_pick_se()` in `project.py`;
* real spread between handlers `tau2 = variance(deltas) - mean(sampling
  variance)`, floored at 0; weight on a handler's own number
  `w = tau2 / (tau2 + his sampling variance)`.

| quantity | value |
|---|---|
| variance of the 26 raw deltas | 0.01492 |
| average sampling variance (pure noise) | 0.01292 (87% of it) |
| tau2 - real differences between handlers | 0.00200 (13% of it) |
| subject: raw delta (standard error) | -0.238 (0.086) |
| subject: weight on his own number | 0.21 |
| subject: shrunk delta | -0.070 |
| rough 95% range of the shrunk delta | -0.147 to +0.008 |

Because the variance formula is approximate, the script repeats the
calculation with every sampling variance scaled:

| scale | tau2 | weight | shrunk delta |
|---|---|---|---|
| x0.60 | 0.00717 | 0.62 | -0.156 |
| x0.75 | 0.00523 | 0.48 | -0.128 |
| x1.00 | 0.00200 | 0.21 | -0.070 |
| x1.25 | 0.00000 | 0.00 | -0.024 |
| x1.50 | 0.00000 | 0.00 | -0.024 |

**Conclusion.** The direction agrees with `project.py` (negative), but the
magnitude is uncertain: depending on the noise assumption the shrunk delta
runs from -0.156 to -0.024, and in the central case its rough range includes
zero. The raw -0.238 is probably an overstatement. This check does **not**
confirm the raw figure. (An earlier version of this script reported a weight
of 0.99 and "confirmed" the finding; that came from a circular variance
estimate - it divided the spread of the deltas by the sample size, which
assumes the answer. See `SESSION-LOG.md`.)

## pick_outcome_model.py - random forest pick-outcome classifier

A shallow random forest (300 trees, depth 5, at least 15 picks per leaf,
class-balanced) predicts the label from the 15 defensive-choice columns,
scored by 5-fold cross-validation.

| measure | value |
|---|---|
| AUC per fold | 0.492, 0.439, 0.452, 0.535, 0.532 |
| AUC mean / std | 0.490 / 0.040 |
| AUC, all folds pooled | 0.486 |
| no-skill band | 0.460 to 0.540 |

**The model has no detectable skill**: coverage type, screen location and
quarter, as recorded here, do not predict whether a pick ends well. Built-in
(Gini) importance puts `period` first (0.429), but measured on unseen picks
every permutation importance is within +/-0.02 of zero, so those rankings
describe noise.

The coverage tables print the observed positive rate with a 95% Wilson
interval next to the model's average out-of-fold score. For the subject the
observed rates are over 87.5% (24 picks), under 80.0% (10) and switch 75.0%
(4) - 38 direct picks, all in one tracked game, with intervals that overlap
almost completely. League-wide: over 55.7%, under 55.2%, switch 49.6% (119
picks; interval 40.8%-58.4%). **This script neither confirms nor contradicts
the `project.py` switch finding**, which rests on the season tables (111
picks against a switch for the subject). Earlier versions called a drop in
the model's score for switch an "independent, out-of-sample-validated
confirmation"; with an AUC of 0.49 and predictions made on the training
picks, that claim was not valid, and it has been removed.

## model_comparison.py - three model families, same folds

| model | AUC mean | AUC std | pooled | fit time | size | train AUC | gap |
|---|---|---|---|---|---|---|---|
| Logistic Regression | 0.465 | 0.032 | 0.463 | 0.01 s | 16 weights | 0.539 | +0.074 |
| Random Forest | 0.490 | 0.040 | 0.486 | 0.4 s | 300 trees | 0.592 | +0.102 |
| Gradient Boosting | 0.465 | 0.028 | 0.462 | 0.2 s | 150 trees | 0.630 | +0.164 |

Fit times are a single measurement and change with the machine and its load;
the AUC columns do not.

All three sit inside the no-skill band, so none has learned a usable rule and
"which is best" has no real answer. The gap between best and worst (0.025) is
smaller than the typical fold-to-fold spread of one model (0.033). Gradient
boosting shows the biggest gap between its training AUC and its unseen AUC
(+0.164): it memorises noise.

## metrics_report.py - the full metric suite

Out-of-fold predictions (each pick scored by a model that never trained on
it), threshold 0.5. Accuracy is shown with its own 95% margin (+/- 0.034).

| model | accuracy | always-majority | precision | recall | F1 | AUC | Brier | log loss |
|---|---|---|---|---|---|---|---|---|
| Logistic Regression | 0.482 | 0.546 | 0.526 | 0.523 | 0.525 | 0.463 | 0.259 | 0.725 |
| Random Forest | 0.499 | 0.546 | 0.545 | 0.499 | 0.521 | 0.486 | 0.254 | 0.700 |
| Gradient Boosting | 0.485 | 0.546 | 0.521 | 0.695 | 0.595 | 0.462 | 0.274 | 0.778 |

For reference a constant base-rate guess scores Brier 0.248 and log loss
0.689; every model is worse than that. No model beats the always-majority
accuracy (0.546). Gradient boosting's high F1 comes from calling 73% of picks
positive (the class weighting pushes it to) while only 55% are - high recall
bought with low precision, not a better decision rule. Both views agree:
**coverage, location and quarter are not enough for a reliable decision rule.**

## neural_network_test.py - does an MLP help?

| model | AUC mean | AUC std | pooled | size | train AUC | gap |
|---|---|---|---|---|---|---|
| Logistic Regression | 0.465 | 0.032 | 0.463 | 16 weights | 0.539 | +0.074 |
| Random Forest | 0.490 | 0.040 | 0.486 | 300 trees | 0.592 | +0.102 |
| Neural Net - tiny (1x8) | 0.463 | 0.043 | 0.459 | 137 weights | 0.568 | +0.105 |
| Neural Net - deeper (16x8) | 0.468 | 0.032 | 0.469 | 401 weights | 0.569 | +0.101 |

The hypothesis written before the run - a network earns nothing extra on a
few hundred picks of one-hot columns - held: the best network (0.468) is
within the fold-to-fold noise of the best non-network (0.490). The tiny
network's pooled AUC (0.459) falls marginally below the no-skill band. The
larger network has 401 weights for 823 picks. This is a statement about this
data, not about neural networks in general.

## improved_models.py - can the models be made better?

Written to answer "can we make the machine-learning models better?". It
changes nothing in the scripts above; it rebuilds both models with more
information and grades them more strictly.

**What is different**

* **Richer inputs, none of which reveal the result.** Shots add contest level,
  shot region, dribbles before the shot, catch-and-shoot, passer present,
  created from the paint, shot clock, release time, period and log distances.
  Picks add the shot clock and game clock at the screen, hand-off pick and
  court position. Fields known only after the play (assisted, blocked, fouled,
  the outcome lists) are never used.
* **Player quality, without leakage.** Each shooter's season 2-point and
  3-point make rates, and each handler's and screener's season
  scoring-chance rate, come from the season tables **minus his own events in
  the 10 tracked games**, pulled toward the league rate when the sample is
  small. A model is never told the result it is predicting.
* **A stricter test: leave-one-game-out.** 10 folds, one per tracked game:
  every play is predicted by a model that never saw any play of that game.
  This is harder than the random splits used above, which is why the "v1"
  rows below score a little lower than in the tables above.
* Every AUC carries a 95% bootstrap range; models are compared on the same
  plays with a paired bootstrap.

**Shots (1,433 shots, every one predicted out-of-game)**

| model | AUC (95% range) | Brier (lower better) |
|---|---|---|
| always guess the average | 0.500 | 0.243 |
| v1 logistic regression (old inputs) | 0.622 (0.593-0.653) | 0.231 |
| v1 gradient boosting (old inputs) | 0.598 (0.567-0.629) | 0.237 |
| v2 logistic regression (new inputs) | 0.665 (0.637-0.695) | 0.221 |
| v2 gradient boosting (new inputs) | 0.655 (0.628-0.683) | 0.222 |
| **v2 average of both** | **0.668 (0.638-0.696)** | **0.218** |
| vendor `shotQuality` / 100 (benchmark) | 0.715 (0.689-0.743) | 0.207 |

Paired on the same shots: v2 beats v1 by +0.046 AUC (range +0.024 to +0.068,
a real gain) and still trails the vendor by -0.048 (range -0.075 to -0.020).
Dropping one group of inputs at a time shows where the gain comes from:
**contest level** carries most of it (-0.035 without it); the shooter's
season make rates and the shot context add about 0.005 each; clock and
region add nothing. Gradient boosting no longer lags far behind: with the
richer inputs it is nearly as good as logistic regression.

**Picks (823 direct picks; no-skill band 0.460-0.540)**

| model | AUC (95% range) | Brier | accuracy at 50% |
|---|---|---|---|
| always guess the average / always "positive" | 0.500 | 0.248 | 54.6% |
| v1 logistic (coverage, location, quarter) | 0.450 (0.411-0.488) | 0.256 | 52.4% |
| v2 logistic (all new inputs) | 0.514 (0.474-0.555) | 0.257 | 54.2% |
| v2 gradient boosting | 0.518 (0.475-0.558) | 0.271 | 52.0% |
| compact logistic (shot clock + handler quality)* | 0.563 (0.521-0.603) | 0.246 | 57.0% |

\* The compact model's inputs were chosen after looking at single-input
results on these same picks, so its score is somewhat optimistic: treat it as
a lead to confirm on new games, not as a proven model.

The one clear pattern is the **shot clock at the screen**: picks run with
18-24 seconds left end well 62.0% of the time, with under 6 seconds left only
40.6%. The handler's season quality adds a little; the defensive coverage adds
nothing at the level of a single pick.

**Conclusion.** The shot model is now clearly better (AUC 0.622 -> 0.668,
better-sized probabilities), but the vendor's score, built from far more data,
stays ahead. The pick model moves from below chance to a weak but real signal
(0.563 at best, just above the no-skill band) that comes from the shot clock,
not from the coverage. One pick's outcome stays mostly unpredictable from these
inputs, which is why `project.py` and `analysis/scouting.py` work with season
averages over hundreds of picks. What would help most next: more tracked games
(10 is the main limit) and tracking-derived inputs such as spacing and the
defender's position at the moment of the screen.

## What changed in this revision

* One shared module (`ml_common.py`) replaces four private copies of the same
  dataset code.
* The subject's player id is looked up game by game (the old code used the
  first game's id for all games).
* The empirical-Bayes weights are computed from the sampling variance, not
  from a circular estimate (weight 0.21, not 0.99).
* Every AUC is printed with its no-skill band; interpretations are written
  from the numbers, not fixed text; the neural-network and model-comparison
  scripts report overfitting gaps.
* `metrics_report.py` builds its confusion matrix with `labels=[0, 1]` so it
  cannot fail if a model never predicts one class.

## Why this design

* The folder is separate so the rest of the repo needs no extra packages.
* Each piece is built to **test** the original analysis, not to decorate it:
  it either supports a finding, qualifies it, or shows that a learned model
  adds nothing. None of the outputs replaces the original report.
