# Session Log - How This Folder Came To Exist

Every other document in this folder explains the FINAL state of the code
and results. This document is different: it's a plain record of the
actual conversation that produced this folder - every question asked,
every decision made, every bug hit and fixed, in the order it happened.
Nothing here is new analysis; it's a transcript-level map so a reader can
see not just WHAT was built, but WHY each piece exists and what prompted
it.

---

**Note (added later):** this is a HISTORICAL record. Sections 1 to 13
describe the folder as it was built, in the order it happened, and some of
what they say was changed afterwards (for example, each script used to
carry its own copy of the dataset code, and one result was described as a
confirmation). Section 14 records that later revision and what it
corrected. For the current state of the code and numbers, read
`README.md`, `CODE-EXPLAINED.md` and `METRICS-SUMMARY.md`.

---

## 1. The starting question
**Asked:** "what do you recommend for a better analysis, a machine
learning model?"

**What happened:** Rather than answering in the abstract, a concrete
recommendation was given (ML models could help with: shot-quality
recalibration, coverage classification from tracking, movement
clustering, and a shrinkage estimator for the small-sample switch
effect), paired with an honest caution that the core finding didn't need
ML and that small sample sizes would limit most models. This reasoning
became the basis for Model 1 and Model 2 below.

## 2. "Do that analysis in a separate folder"
**Asked:** "can you do something like that for a model with ML and do
that analyze in a separate folder?"

**What happened:**
- Checked if `scikit-learn` was already installed - it was not.
- Ran `pip install scikit-learn numpy`.
- Created `ml_analysis/ml_project.py` with two independent pieces:
  - **Model 1**: a trained shot-make classifier (logistic regression +
    gradient boosting), benchmarked against the dataset's own
    `shotQuality` field.
  - **Model 2**: an empirical-Bayes shrinkage estimator for the
    switch-coverage effect across all peer handlers, directly answering
    a limitation `analysis/project.py` states about itself (n=111 is a
    "moderate sample").
- Ran it successfully; real metrics came back (see `README.md`).
- Wrote `ml_analysis/README.md` to document it.

## 3. "What model do you consider is fit for this dataset"
**Asked:** "so you can do a ml model which you consider is fit for this
dataset, can you do something regarding it please"

**What happened:** Reasoned through the data's actual shape (mostly
categorical pick-event features, modest sample size, a question about
interactions) to recommend a Random Forest specifically, then built
`pick_outcome_model.py` to test it with 5-fold cross-validation,
permutation importance, and a side-by-side subject-vs-league-wide
breakdown.

**Bug hit and fixed:** First run returned "n=0 of his own direct picks
found" for the subject. Investigated the raw JSON field names directly
(`python -c "...print(sorted(p.keys()))"`) and found the correct field
was `ballhandlerId`, not the assumed `bhrId`. Fixed with a one-line
`replace_in_file` edit, re-ran, and confirmed 38 of Huertas's own picks
were now found correctly.

## 4. "Something for comparison"
**Asked:** "other model which can be used for this dataset to have a
comparison with the one you did"

**What happened:** Built `model_comparison.py`, deliberately re-
implementing the same dataset-building code (not importing it) so the
comparison script could be read and verified standalone. Compared Random
Forest against Logistic Regression and Gradient Boosting using an
IDENTICAL `StratifiedKFold` splitter object for all three, so the
comparison couldn't be biased by one model getting an easier data split
by chance.

## 5. "Did you actually train models?"
**Asked:** "so you trained models for them or what you did?"

**What happened:** Gave a precise, step-by-step account of what
"training a model" concretely meant in this session - real data loaded
from the real JSON files, real `scikit-learn` objects instantiated and
`.fit()` called, real `.predict_proba()` calls, real metric functions run
- to make clear none of the earlier numbers were estimated or invented.

## 6. "Is everything documented?"
**Asked (twice, in slightly different words):** "do the scripts are
documented fine, also is documented the code" / "so everything is
documented in a documentation?"

**What happened:** Audited the actual inline code comments against the
density/style of the ORIGINAL repo's `analysis/analyze.py` (which has
step-by-step comments, not just docstrings) and found the ML scripts
were comparatively thin. Rewrote `pick_outcome_model.py` and
`ml_project.py` end to end with full "Step 1/Step 2/..." inline comments
matching that density, then created `ml_analysis/CODE-EXPLAINED.md` as
the direct equivalent of the main repo's `docs/CODE-EXPLAINED.md` -
walking through every function in plain English.

**Gap found and fixed:** When `model_comparison.py` was created, it had
been built AFTER `CODE-EXPLAINED.md`, so it was initially undocumented
there. Caught this directly by re-reading the file's table of contents,
and added a full new section for it.

## 7. "Let's talk metrics"
**Asked:** "now lets speak about metrics obtained about the models" then
"i meant accuracy and other ml metrics" (clarifying that AUC/Brier alone
weren't what was being asked for)

**What happened:** Recognised AUC/Brier don't answer "how good are the
model's actual yes/no calls" and built `metrics_report.py` specifically
to add accuracy, precision, recall, F1, confusion matrices, and log loss,
using `cross_val_predict` (not `cross_val_score`) so every metric came
from genuine out-of-sample predictions across the WHOLE dataset, not just
one fold or one split. Ran it and reported the real (and fairly
unflattering - below the naive baseline) numbers honestly rather than
glossing over them.

## 8. "Is everything in one folder?"
**Asked:** "so everything regarding ml is made in separated folder? i
mean code scripts documentation? what you tried in this chat?"

**What happened:** Ran `list_files` directly on `ml_analysis/` to
answer from verified fact rather than memory, confirming all code and
docs built in the session lived in that one folder, with only one small
addition to the top-level `docs/SCRIPTS-OVERVIEW.md` index for
discoverability.

## 9. "A reference table for all metrics"
**Asked (implicitly, via):** "was good to have these in a documentation
script"

**What happened:** Created `ml_analysis/METRICS-SUMMARY.md`: every
metric from every script, consolidated into one document organised by
script, each with a "Reading:" explanation, plus a final cross-cutting
"Overall conclusion" table answering 5 key yes/no questions the whole
folder was built to test.

## 10. "What about a neural network?"
**Asked:** "something with neural networks how would be?"

**What happened:** Rather than answering hypothetically, checked that
`sklearn.neural_network.MLPClassifier` was available, then built and
RAN `neural_network_test.py` - two real `MLPClassifier` configurations
(tiny 1x8 and deeper 16x8 hidden layers), on the identical dataset and CV
splits as `model_comparison.py`. The script's own docstring stated the
expected outcome (neural nets likely wouldn't help, for three stated
reasons) BEFORE running it, so the real result could be checked against
that prediction rather than rationalised afterward. Result: neither
network beat Random Forest, confirming the prediction. Documented the
real numbers in `README.md`, `METRICS-SUMMARY.md`, and `CODE-EXPLAINED.md`
(new section 5), and added the script to `docs/SCRIPTS-OVERVIEW.md`.

## 11. "Is this explained for a beginner?"
**Asked:** "so everything is documented for a begginer to read and
understand? would be fine to have like that"

**What happened:** Noticed the main repo has a dedicated, zero-jargon
`START-HERE.md` at the root, but `ml_analysis/` had no equivalent - its
docs (`README.md`, `CODE-EXPLAINED.md`) all assumed some ML vocabulary.
Created `ml_analysis/START-HERE.md` in the exact same tone and structure
as the root one: one-sentence summary, copy-paste setup steps, a
jargon-free one-line description of every script, and the 4 key findings
translated into plain language (e.g. "the computer's own independent
guess agrees with the main project's finding" instead of "AUC confirms
directional consistency"). Cross-linked it from both the root
`START-HERE.md` and `ml_analysis/README.md` so it's reachable from
either direction.

## 12. "Is everything calculated also explained?"
**Asked:** "so everything you calculated is explained?"

**What happened:** Actually searched every `print()` statement across
all 5 scripts that outputs a calculated number, and cross-checked each
one against `CODE-EXPLAINED.md` to verify an explanation exists - rather
than asserting this from memory. Found full coverage, with one minor
noted gap (the "Best mean AUC" summary line doesn't have its own
dedicated sentence, though it follows directly from the AUC explanation
already given above it).

## 13. "Is what was discussed in chat itself documented?"
**Asked:** "so what you put in this chat suggestions and stuff are
detailed in documentation?"

**What happened:** This document. Everything above is the direct answer:
a plain record of the back-and-forth itself (not just the resulting
code), so the REASONING and SEQUENCE of this session - not only its
output - is preserved in the repo.

---

## 14. "Revise the documentation, comments, scripts and methods"
**Asked:** "can you revise documentation and comments and the scripts and
methods to be well aligned and well documented and won't be bugs there,
please?"

**What happened:** every script was re-read against its own comments and
its own output, every script was re-run, and every document was checked
against the real numbers. Problems found in this folder and what was done
about them:

- **A circular noise estimate in the shrinkage model (a real bug).**
  `ml_project.py` Model 2 used `grand variance / n_i` as each handler's
  sampling noise. That reuses the spread being tested as the noise
  estimate, which pushed Huertas's weight to 0.99 and made the result read
  as a confirmation (shrunk -0.237 from raw -0.238). It now uses the
  standard-error formula from `analysis/project.py`
  (`points_per_pick_se`): weight 0.21, shrunk delta -0.070, and a
  sensitivity table showing the answer runs from -0.156 to -0.024 depending
  on the noise assumption. The honest reading changed from "confirms" to
  "direction agrees, size probably much smaller".
- **An unsupported claim removed.** The docs said the ML work gave an
  "independent, out-of-sample-validated confirmation" of the switch effect.
  It does not: the pick-outcome models score an AUC of 0.46-0.49, inside the
  no-skill band (0.460 to 0.540), so they cannot confirm or contradict
  anything. The docs now say so, and the scripts print the band next to
  every AUC.
- **The subject's id was taken from one game only.** A player's id can
  differ between games, so his picks in other games would have been missed.
  It is now looked up per game (`subject_pick_mask`).
- **What the label means.** The label counts AST0 and ASTF (assist
  OPPORTUNITIES that were missed or fouled), so it means "scored or created
  a scoring chance", not "made a shot or got an assist". Comments and docs
  were corrected.
- **Duplicated code consolidated.** Each script carried its own copy of the
  loaders, the label, the encoder and the model settings, and the copies
  could drift apart. They now live once in the new `ml_common.py`, and
  `ml_common.py` imports `analysis/project.py` for paths, thresholds and
  loaders. This reverses the choice described in section 4.
- **Smaller fixes.** A wrong "0-100 range" comment in `model_comparison.py`;
  `confusion_matrix` now passes `labels=[0, 1]`; the accuracy line shows its
  margin and the majority-class baseline; Brier score and log loss are shown
  next to a constant base-rate guess; permutation importance is measured on
  unseen picks; the shot-model comparison gets Hanley-McNeil margins and a
  paired bootstrap; output lines wrapped to 78 columns; a missing
  numpy/scikit-learn now gives one readable message; and a note about class
  weighting in `metrics_report.py` was corrected (gradient boosting has no
  class weights).
- **Documents rewritten to match:** `README.md`, `START-HERE.md`,
  `CODE-EXPLAINED.md`, `METRICS-SUMMARY.md`, `METRICS-GLOSSARY.md` (new
  terms) and this log.

**How it was checked:** all five scripts run to completion with no errors,
no non-ASCII characters and no output line wider than 78 columns; the
numbers quoted in the documents were copied from those runs; and
re-running gave identical results apart from the fit times.

---

## Summary: what this folder is, start to finish

1. A question about ML's role in general -> two targeted model upgrades
   (`ml_project.py`).
2. A request for "the best-fit model" -> a reasoned Random Forest
   recommendation, actually tested (`pick_outcome_model.py`), including
   a real bug found and fixed (`bhrId` -> `ballhandlerId`).
3. A request for comparison -> a fair, identical-split, 3-model
   comparison (`model_comparison.py`).
4. A request for fuller metrics -> accuracy/precision/recall/F1/
   confusion matrices via proper cross-validated predictions
   (`metrics_report.py`).
5. A question about neural networks -> an actual test, not a guess
   (`neural_network_test.py`).
6. Repeated documentation requests -> inline code comments brought up to
   the same standard as the rest of the repo, plus companion documents at
   different depths: `START-HERE.md` (beginner), `README.md` (overview),
   `CODE-EXPLAINED.md` (code walkthrough), `METRICS-SUMMARY.md` (every
   number), `METRICS-GLOSSARY.md` (what each metric means), and this file
   (the session itself).
7. A request to revise and de-bug everything -> a real bug in the
   shrinkage model fixed, an unsupported claim removed, duplicated code
   moved into `ml_common.py`, and all documents rewritten to match the
   re-run numbers (section 14).

Every script in this folder was built in direct response to a specific
question asked in this conversation, run for real, and its real output
(not a hypothetical) is what's documented throughout.
