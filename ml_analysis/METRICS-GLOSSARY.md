# Metrics Glossary - Every Metric Used, and Why These (Not Others)

This document exists to answer a fair question: **why do the scripts in
this folder use AUC, accuracy, precision, recall, F1, Brier score, and
log loss - but never R², MAE, or RMSE, which are also common ML terms?**

Short answer: **R², MAE, and RMSE are REGRESSION metrics** (they score a
model that predicts a NUMBER, e.g. "how many points will he score
tonight?"). Every model in this folder is a **CLASSIFICATION** model (it
predicts a YES/NO category, e.g. "will this screen play end well or
not?"). Using R²/MAE/RMSE on a classification model would not even work
correctly - they are the wrong tool for this job, the same way a ruler
cannot measure temperature. This document explains both families of
metric, what each one means, and exactly which family applies here.

---

## Part 1 - Why classification metrics, not regression metrics

Every target (the thing being predicted) in `ml_analysis/` is binary:

| Script | What is being predicted | Type |
|---|---|---|
| `ml_project.py` (Model 1) | Did the shot go in? (yes/no) | Classification |
| `pick_outcome_model.py` | Did the pick end positively? (yes/no) | Classification |
| `model_comparison.py` | Same target as above | Classification |
| `metrics_report.py` | Same target as above | Classification |
| `neural_network_test.py` | Same target as above | Classification |

None of these scripts predict a continuous NUMBER (like "exact points
scored" or "exact distance covered"), so none of them need - or should
use - regression metrics. If a future script in this folder DID predict
a number (for example, "how many points will this player score in his
next game?"), THAT is when R², MAE, and RMSE would become the right
tools, and this document would be updated with real numbers from that
script, the same way every other metric here is backed by a real run.

---

## Part 2 - What R², MAE, and RMSE actually mean, worked example included

Even though they are not used in this folder, here is what each one
means in plain terms AND a fully worked numeric example, since it's a
fair and common question. Imagine a hypothetical model that predicts
how many points Huertas will score in a game, tested against 5 real
games:

| Game | Actual points | Predicted points | Error (actual - predicted) |
|---|---|---|---|
| 1 | 14 | 12 | +2 |
| 2 | 9 | 11 | -2 |
| 3 | 18 | 15 | +3 |
| 4 | 11 | 11 | 0 |
| 5 | 20 | 15 | +5 |

### MAE - Mean Absolute Error
"On average, how far off was each prediction, ignoring whether it was
too high or too low?" Take the ABSOLUTE value of every error (drop the
sign, so -2 becomes 2), then average them:

```
|2| + |-2| + |3| + |0| + |5|   2 + 2 + 3 + 0 + 5   12
----------------------------- = ------------------- = --- = 2.4
             5                          5             5
```

**MAE = 2.4 points.** Plain-English reading: "on average, this model's
game-by-game prediction is off by about 2.4 points, in either
direction." Lower is better; 0 would mean every single prediction was
exactly right.

### RMSE - Root Mean Squared Error
Same errors, but SQUARE each one first (which removes the need to take
an absolute value, and makes big misses count much more), average the
squares, then take the square root at the end:

```
2^2 + (-2)^2 + 3^2 + 0^2 + 5^2     4 + 4 + 9 + 0 + 25     42
-------------------------------- = -------------------- = -- = 8.4
               5                            5              5

RMSE = sqrt(8.4) = 2.90
```

**RMSE = 2.90 points.** Notice RMSE (2.90) is HIGHER than MAE (2.4) on
the exact same errors - that's always true whenever the errors aren't
all identical in size, because squaring punishes the one big miss (the
+5 in game 5) more than it punishes the smaller ones. If that one game-5
error had instead been a much wilder +15, MAE would only creep up a
little, but RMSE would jump a lot - which is exactly why RMSE is
preferred when occasional large misses matter more than being
consistently a little bit off.

### R² - "R-squared" / coefficient of determination
Answers a different question: "what fraction of the real-world
variation in the outcome does this model actually explain, compared to
just always guessing the average?" Using the same 5 games (actual
points: 14, 9, 18, 11, 20; average = 14.4):

```
Step 1 - how wrong is the model overall? (sum of squared errors, from above) = 42

Step 2 - how wrong would "just always guess the average" (14.4) be?
  (14-14.4)^2 + (9-14.4)^2 + (18-14.4)^2 + (11-14.4)^2 + (20-14.4)^2
  = 0.16 + 29.16 + 12.96 + 11.56 + 31.36 = 85.2

Step 3 - R^2 = 1 - (model's error / naive-average error)
  R^2 = 1 - (42 / 85.2) = 1 - 0.493 = 0.507
```

**R² = 0.507.** Plain-English reading: "this model explains about 51% of
the real game-to-game variation in his scoring - better than just always
guessing his average, but far from perfect." If the model's predictions
had been no better than always guessing 14.4 every time, R² would be
0 (not negative, exactly 0, since it would tie the naive baseline);
if a different, worse model actually did WORSE than that naive average
guess, R² would be a negative number. R² is the regression-world
equivalent of this folder's "majority-class baseline" check in
`metrics_report.py` - both ask "does this model actually beat doing
nothing clever at all?", just for a number-prediction task instead of a
yes/no task.

**Why this worked example is hypothetical, not from a real script:**
none of the scripts in this folder predict a number like "points
scored" - they all predict a yes/no outcome. This example exists purely
to show HOW these three metrics are calculated and what the numbers
mean, using small, easy-to-check-by-hand figures, not to claim this
folder produced them.


---

## Part 3 - The classification metrics this folder DOES use (quick reference)

For contrast, here is the same plain-English treatment for every metric
actually used in this folder (full detail in `CODE-EXPLAINED.md`
section 6; this is the short-reference version):

| Metric | Plain-English question it answers |
|---|---|
| **Accuracy** | Of every guess, what fraction were correct? |
| **Precision** | Of everything the model called "yes", how many really were "yes"? |
| **Recall** | Of everything that really was "yes", how many did the model catch? |
| **F1 score** | A single number balancing precision and recall together. |
| **AUC** | Across every possible cutoff, how well does the model rank "yes" cases above "no" cases? |
| **Brier score** | How far off, on average, were the model's predicted PROBABILITIES from the true 0/1 outcome? (classification's version of MAE) |
| **Log loss** | Like Brier score, but punishes being confidently wrong much more harshly. |

Notice Brier score is already this folder's rough classification
equivalent of MAE (both measure "how far off was the predicted value,
on average"), which is why a separate regression-style MAE was never
needed here - the same underlying idea is already covered, just adapted
for a 0/1 target instead of a continuous one.

---

## Part 4 - Other terms used in the reports

These are not metrics themselves but words the scripts print next to them.
Real values from the current runs are in `METRICS-SUMMARY.md`.

| Term | Plain-English meaning |
|---|---|
| **Cross-validation, fold** | Split the picks into 5 parts (folds). Train on 4, score on the 5th, five times, so every pick is scored once by a model that never saw it. |
| **Out-of-fold (unseen) prediction** | The prediction for a pick made by the model from the fold that did NOT train on it. Every accuracy, Brier score and confusion matrix in this folder uses these. |
| **Pooled AUC** | One AUC computed over all out-of-fold predictions together, instead of the average of the 5 per-fold AUCs. |
| **AUC mean / std** | Average and spread of the 5 per-fold AUCs. The spread (about 0.03 to 0.04) shows how much a single AUC moves by luck. |
| **No-skill band** | The 95% range of AUC a model with NO skill still gets by luck on this many positives and negatives: 0.5 +/- 1.96 x sqrt((n_pos + n_neg + 1) / (12 x n_pos x n_neg)). For 449 positives and 374 negatives it is 0.460 to 0.540. Inside the band = cannot be told from guessing; above = some signal; below = noise or overfitting. |
| **Majority-class baseline** | The accuracy of always answering the common outcome (here "positive": 54.6%). A model must beat it by more than its margin to show skill on accuracy. |
| **Accuracy margin** | 1.96 x sqrt(accuracy x (1 - accuracy) / n): the 95% sampling noise of an accuracy (about 0.034 for 823 picks). |
| **Overfitting gap** | AUC on the picks the model trained on minus AUC on unseen picks. A big gap means it memorised noise. |
| **Constant base-rate guess** | Predicting the same probability (the base rate) for every pick. Brier and log loss are shown next to it: a model whose probabilities add something must beat it. |
| **Standard error of an AUC (Hanley-McNeil), the "+/-" column** | 1.96 x this standard error is the 95% margin of an AUC. Differences smaller than it are not meaningful. |
| **Bootstrap range** | Resample the test rows with replacement 1,000 times, score both models on each resample, and take the 2.5th to 97.5th percentile of the AUC difference. If it contains 0, the two models cannot be told apart. |
| **Wilson interval** | A 95% range for a rate such as "55.7% of 567 picks were positive". It behaves sensibly for small groups (4 picks: 30.1% to 95.4%). |
| **One-hot encoding** | Turn a word column (over / under / switch) into one 0/1 column per value, so a model does not read the words as ordered numbers. |
| **class_weight="balanced"** | Tell the model to treat positives and negatives as equally important. It makes the predicted probabilities hover near 0.5, so read their order, not their size. |
| **Gini importance** | How much each column was used to split the trees of a forest fitted on all picks. Says what the model USED; favours columns with many values. |
| **Permutation importance** | Shuffle one column of the unseen picks and see how much the AUC falls. Says what HELPS on new picks; about zero means no use. |
| **PPP** | Points per pick: the points scored per direct pick-and-roll. |
| **Delta (switch effect)** | PPP against a switch minus the handler's own season PPP. |
| **Empirical-Bayes shrinkage** | Pull each handler's delta toward the group mean by the amount its sampling noise deserves, because extreme values in a group are partly luck. |
| **tau2** | The part of the spread between handlers that is NOT sampling noise (real differences). If it is 0, every handler collapses to the group mean. |
| **Weight (shrinkage weight)** | tau2 / (tau2 + that handler's sampling variance). 1.0 = trust the raw number fully; 0 = ignore it. Huertas's is 0.21. |
| **Sensitivity table** | The same calculation repeated with the assumed noise multiplied by 0.6 to 1.5, to show how much the answer depends on that assumption. |

---

## Summary

| Question | Answer |
|---|---|
| Are R², MAE, RMSE used anywhere in `ml_analysis/`? | **No** - verified by searching every script; they do not appear. |
| Is that an oversight? | **No** - every model here predicts a yes/no outcome, so classification metrics are the correct and only appropriate choice. |
| What would it take for R²/MAE/RMSE to become relevant? | A future script predicting a continuous NUMBER (e.g. predicted points scored) rather than a category. None currently exist in this folder. |
| Where can I read about the metrics that ARE used, in depth? | `CODE-EXPLAINED.md` section 6 (`metrics_report.py`), the quick tables in Parts 3 and 4 above, or the real values in `METRICS-SUMMARY.md`. |
