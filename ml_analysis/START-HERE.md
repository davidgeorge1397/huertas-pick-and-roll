# Start Here - Simple Instructions for Anyone (ml_analysis folder)

You don't need to know anything about programming, machine learning, or
basketball to use this. Just follow the steps below in order.

This is the `ml_analysis` version of the main project's `START-HERE.md`.
If you haven't read that one yet, it explains the basketball question
this whole project is about - read it first if you can.

---

## 1. What is this folder, in one sentence?

The main project (in the `analysis` folder) answered one question using
plain arithmetic - averages, percentages, simple comparisons. This folder
asks the same question a second way: **"If we let a computer learn the
patterns itself (instead of us doing the math by hand), does it find the
same answer?"**

That's what "machine learning" (ML) means here: instead of a person
writing down the formula, you show the computer a lot of examples and
let it work out the pattern on its own.

---

## 2. What do I need before I start?

Two things:

1. **Python** - same as the main project. If `python analysis\project.py`
   already works for you, you have this.
2. **Two extra add-ons**: `numpy` and `scikit-learn`. These are free
   toolkits that other people built for doing machine learning in
   Python, so nobody here had to write that math from scratch.

To install the two add-ons, open your terminal (see the main
`START-HERE.md`, Step A, for how to open one) and type:

```
pip install numpy scikit-learn
```

Press Enter, wait a few seconds, and you're ready. You only need to do
this once.

---

## 3. Step-by-step: how to run the first one

### Step A - Move into the project folder

```
cd c:\Integration\data_analyze_b
```

### Step B - Run the simplest script

```
python ml_analysis\pick_outcome_model.py
```

### Step C - Wait a little

This one takes about 10 to 22 seconds, the longest of the five. The others take
about 3 to 15 seconds, and the main project about 3 to 12. (Times depend on the
computer, so yours may be a little different.)

### Step D - Read what it printed

You'll see a report, similar in style to the main project's report:
headings, tables of numbers, and a plain-English "INTERPRETATION"
paragraph at the end explaining what the numbers mean.

---

## 4. What are the scripts in this folder, in plain words?

| Script | What it does, in one sentence |
|---|---|
| `ml_project.py` | Does two things: teaches the computer to guess whether a shot goes in and checks if it beats the guess that came built into the dataset; and checks how much of the "switch hurts him" number could just be luck. |
| `pick_outcome_model.py` | Teaches the computer to guess whether a screen play works out well, using only "how did the defense play it" as a clue. |
| `model_comparison.py` | Tries THREE different "learning styles" side by side on the same data, to see if one is clearly better than the others. |
| `metrics_report.py` | Checks the computer's guesses in several different ways (not just one score), the way a teacher might grade a test on more than one criterion. |
| `neural_network_test.py` | Tries a "neural network" (a more complex, brain-inspired learning style) and checks whether being more complex actually helps here. |
| `ml_common.py` | Not something you run. It holds the pieces the other scripts share (the table of plays, the "did it work out" rule, the settings of each learning style) so all of them use exactly the same ones. |

One idea you will see in the reports: the **no-skill band**. A computer that
learned nothing and just guessed would still score a little above or below
0.5 by luck, and the reports print how far that luck can go (here about
0.46 to 0.54). A score inside that band means "it found nothing".

---

## 5. What's the short answer these scripts found?

In plain terms, without any jargon:

1. **The dataset's own built-in "shot quality" guesser is better than
   anything we taught the computer from scratch.** Our two attempts scored
   lower, and the gap is larger than chance.

2. **The "switch hurts Huertas" number is probably too big, but probably
   points the right way.** The main project says his scoring drops by about
   0.24 points per screen when the defense switches. But that number comes
   from only 111 plays, and the biggest drop among 26 players is partly luck.
   When the second script (`ml_project.py`) removes the part of the number
   that luck alone would produce, a drop of about 0.07 points is left - and
   depending on how strict you are about luck, anything from 0.02 to 0.16.
   So: it points the same way, but how big it is, nobody can say from this
   data. (An earlier version of this folder said this check "confirmed" the
   number. That was a mistake in the math, and it has been fixed.)

3. **The computer could not predict how a screen play ends from "how the
   defense played it".** Its score on plays it had not seen was no better
   than guessing (inside the no-skill band). So this folder neither proves
   nor disproves the "switch hurts him" idea; that idea stands or falls on
   the main project's tables.

4. **None of the "learning styles" tried here - including the fancier
   neural network - was clearly better than the others.** They all landed
   inside the no-skill band, and none beat "always guess the most common
   outcome". More complicated tools don't automatically mean better answers;
   when the clues carry nothing, a bigger tool cannot make something up.

---

## 6. Something went wrong - common problems and fixes

**I typed `pip install numpy scikit-learn` and got an error.**
Make sure you typed `pip`, not `pip3` or something else, and that you
have an internet connection (this step downloads the toolkits). If
`pip` isn't recognized, try `python -m pip install numpy scikit-learn`
instead.

**I ran a script and got `ModuleNotFoundError: No module named 'sklearn'`.**
This means step 2 above (`pip install numpy scikit-learn`) wasn't done
yet, or didn't finish. Run that command again and watch for any error
messages.

**The numbers I got are slightly different from the ones in the other
documents in this folder.**
That shouldn't normally happen - every script fixes its "random seed" so
it gives the exact same answer every time it's run. If you do see a
difference, it's worth double-checking you're running the unmodified
script. (A different version of `scikit-learn` can also shift the last
digit of a number.)

**I don't understand a word like "AUC" or "cross-validation" in the output.**
That's expected and fine - see the next section for where to go for a
plain-English glossary of exactly those words.

**I've heard of other ML terms like "R-squared", "MAE", or "RMSE" and
don't see them here - are they missing?**
No - they're simply not the right tool for this folder. R²/MAE/RMSE are
used when a model predicts a NUMBER (like "how many points will someone
score"). Every script here predicts a YES/NO answer instead (like "will
this play work out well"), which needs a different set of tools
(accuracy, precision, AUC, etc.). See `ml_analysis\METRICS-GLOSSARY.md`
for the full plain-English explanation of this distinction.


---

## 7. Where do I go if I want more detail than this page gives?

| If you want... | Open this file |
|---|---|
| What each script does and the real results from running it, with a bit more technical detail | `ml_analysis\README.md` |
| Every single number produced by every script, collected in one place | `ml_analysis\METRICS-SUMMARY.md` |
| What each metric word means, and why R²/MAE/RMSE are never used here | `ml_analysis\METRICS-GLOSSARY.md` |
| The actual code explained block by block, including what words like "AUC", "one-hot encoding", and "cross-validation" mean | `ml_analysis\CODE-EXPLAINED.md` |
| The ORIGINAL, non-machine-learning analysis this folder is a companion to | `analysis\project.py` and `analysis\GUIDE.md` |


If you only read one more file after this one, make it
`ml_analysis\README.md`.
