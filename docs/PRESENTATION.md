# How to Stop the Best Pick-and-Roll Player in Spain: Presentation Script

A slide-by-slide script for presenting the analysis of Marcelinho Huertas (Lenovo
Tenerife), Liga ACB 2025-2026, built on the SkillCorner open data.

**How to use this file.** Each `## Slide N` block is one slide. The bullets under **On the
slide** go on the slide itself. The **Notes** are what to say. Every number in slides 1 to
20 comes from a saved report in the repository (`analysis/project_report.txt`,
`analysis/report.txt`, `ml_analysis/METRICS-SUMMARY.md`), and every chart is in
`docs/images/`. The numbers in slides 21 to 23 come from the printed output of
`ml_analysis/improved_models.py`, `analysis/scouting.py` and `analysis/shot_quality.py`.
Those three have no saved report, so run them to see the same tables (18 s, under 1 s and
7 s on the latest check). Nothing here is a new calculation. For the full written version
see `docs/DOCUMENTATION.md`, and for the plain-English code walk-through see
`docs/CODE-EXPLAINED.md`.

## Map of the analyses

| Part | Analysis | Script | Where the numbers are | Chart |
|---|---|---|---|---|
| A | Data audit and ground-truth check | `analysis/project.py` (step 2) | `project_report.txt`, 2.1 to 2.4 | - |
| A | League-wide look at the data | `analysis/analyze.py` | `report.txt`, sections 1 to 3 | 07 |
| B | 3A League context: is he special? | `analysis/project.py` | `project_report.txt`, 3A | 03 |
| B | 3B Hypothesis test by coverage | `analysis/project.py` | `project_report.txt`, 3B.1 to 3B.3 | 01, 02 |
| B | 3B.4 Peer-group cross-check | `analysis/project.py` | `project_report.txt`, 3B.4 | 04 |
| B | 3C Mechanism: why does switch work? | `analysis/project.py` | `project_report.txt`, 3C | 05 |
| B | 3D Raw events and 25 fps tracking | `analysis/project.py` | `project_report.txt`, 3D | 06 |
| B | 5 Recommendations | `analysis/project.py` | `project_report.txt`, step 5 | - |
| C | ML 1: shot model vs the vendor score | `ml_analysis/ml_project.py` | `METRICS-SUMMARY.md`, section 1 | - |
| C | ML 2: shrinkage of the switch effect | `ml_analysis/ml_project.py` | `METRICS-SUMMARY.md`, section 2 | - |
| C | ML 3: can we predict how a pick ends? | `ml_analysis/pick_outcome_model.py` | `METRICS-SUMMARY.md`, section 3 | - |
| C | ML 4: model comparison | `ml_analysis/model_comparison.py` | `METRICS-SUMMARY.md`, section 4 | - |
| C | ML 5: full metric suite | `ml_analysis/metrics_report.py` | `METRICS-SUMMARY.md`, section 5 | - |
| C | ML 6: neural-network test | `ml_analysis/neural_network_test.py` | `METRICS-SUMMARY.md`, section 6 | - |
| C | ML 7: richer inputs, leave-one-game-out | `ml_analysis/improved_models.py` | its printed output, parts 1 and 2 | - |
| D | Scouting cards and role boards | `analysis/scouting.py` | its printed output, parts 2 and 3 | - |
| D | What makes one shot better than another | `analysis/shot_quality.py` | its printed output, sections 1 to 9 | - |

---

## Slide 1: Title

**On the slide**

- **How to Stop the Best Pick-and-Roll Player in Spain**
- Marcelinho Huertas, Lenovo Tenerife, Liga ACB 2025-2026
- Data: SkillCorner open data (season tables, event data, 25 fps tracking)

**Notes**

Open with the question and not the method: "If you play Tenerife next week, how do you
defend Huertas? And if you are Tenerife, which coverage should you attack?" The rest of
the talk is the evidence for one answer, followed by an honest account of how far that
answer can be trusted.

---

## Slide 2: The question and the plan

**On the slide**

- Sporting question: how do you defend Huertas on the pick-and-roll, and how does he
  counter?
- Hypothesis H1: his production is scheme-dependent. It changes a lot with the coverage
  the defence plays.
- Null H0: he is coverage-proof, and there is no exploitable answer.
- Decision rule, fixed before looking at results: reject H0 if the gap between his best
  and worst coverage is more than **0.150 points per pick** (about 21% of the 0.715 peer
  average).
- Four parts: A, the data. B, the main analysis. C, machine-learning checks. D, the same
  method applied to every player, and a look at what makes any shot better.

**Notes**

Stress the order of the work: the threshold was written down first. Only coverages with
at least 20 picks count. The rule is simple on purpose, so nobody can say it was tuned to
produce a result.

---

## Slide 3: A1. Can we trust the data?

**On the slide**

- Sources: three season tables (shots 326 rows, picks 319, drives 301), per-game events
  and 25 fps tracking for **10 games**.
- Checks: 9 people carry two ids (merged, peer group unchanged). 5 traded-player "total"
  rows excluded. 314 player-team rows, 314 unique keys, 0 duplicates. The coverage split
  accounts for 22,083 of 22,085 picks (99.99%).
- **Ground-truth test:** rebuild every final score from the event layer and compare it
  with the official score. **10 of 10 games match exactly.**
- Limitation: 293 of 327 season games are included.

**Notes**

The 10-of-10 score check is the most important data check in the project. It ties the
shots and free throws to reality. If one game had failed, every later number would be
suspect. Say plainly that 34 games are missing from the season tables.

---

## Slide 4: A2. The league at a glance (`analysis/analyze.py`)

**On the slide**

- League totals: 38,029 shots, 46.6% made, 51,432 points.
- Points per shot by zone: restricted area **1.355**, corner 3 1.134, above-break 3 1.054,
  paint 0.987, mid-range **0.811**.
- Defender pressure matters. Open shots are worth **1.373** points per shot, against 0.970
  when heavily contested (a gap of 0.40).
- Chart: `images/07-league-shot-value.png`

![Shot value against how often each shot is taken](images/07-league-shot-value.png)

**Notes**

This slide sets up the unit of the whole talk: points per shot, or points per pick. Raw
shooting percentage can't compare a two with a three. The mid-range is the least valuable
zone and the restricted area the most, which is why a defence cares where a shot is taken
as well as whether it goes in.

---

## Slide 5: A3. Shot quality and the tracking data

**On the slide**

- A closer defender means a lower value: under 2 ft **0.790** points per shot, 10+ ft
  **1.200**.
- The vendor shot-quality score tracks reality: the lowest decile made **19.6%**, the
  highest decile **82.6%**.
- Tracking quality (game 114086, 124,796 frames): **80.7%** of positions directly
  detected and the rest extrapolated. Mean position error 0.84 ft detected against 4.36
  ft extrapolated.
- Raw speed has a glitch: a max of 39.24 ft/s (about 27 mph), because the system briefly
  loses a player. Jumps of **2 ft or more** between frames are ignored when totalling
  distance.

**Notes**

Explain why a 39 ft/s reading is an artefact and not a sprint. At 25 frames a second, a
2-foot step is 50 ft/s. That is why the code drops any single-frame jump of 2 feet or
more. Speeds are computed only from directly detected positions.

---

## Slide 6: B1. Step 3A: is Huertas actually special?

**On the slide**

- Peer group: the **26** ball handlers with 250 or more direct picks.
- Huertas: **664 picks (rank 1)** at **0.914 points per pick (rank 1 of 26)**.
- Peer average **0.715**, best 0.914, worst 0.543. He is **+0.199 (+27.9%)** above
  average.
- Volume and efficiency are only moderately related (r = 0.382), so being first at both
  is unusual and not an artefact of the cut-off.
- Chart: `images/03-league-context.png`

![Volume against efficiency for the 26 busiest ball handlers](images/03-league-context.png)

**Notes**

He wasn't picked first and then justified. All 314 player-team rows were screened, and he
came out first on both volume and efficiency. Next best on volume: Dominik Mavra, 602
picks at 0.757. The follow-up question is whether such a good average hides a weakness.

---

## Slide 7: B2. Step 3B: how do opponents defend him, and what does it cost them?

**On the slide**

| Coverage | Picks | Share | Points per pick | vs his 0.914 season |
|---|---|---|---|---|
| under | 119 | 17.9% | **1.160** | +0.246 |
| over | 431 | 64.9% | 0.907 | -0.007 |
| switch | 111 | 16.7% | **0.676** | -0.238 |

- Ice (2 picks) and blitz (1 pick) are below the 20-pick gate and aren't reported.
- Chart: `images/01-coverage-efficiency.png`

![Points per screen by defensive coverage](images/01-coverage-efficiency.png)

**Notes**

His 0.914 is an average of three very different situations. Against under he scores
1.160, the best figure any of the 26 peers posts against any coverage. Against switch he
drops to 0.676, below the 0.715 peer average. The league's best handler becomes a
below-average one.

---

## Slide 8: B2. The verdict on the hypothesis

**On the slide**

- Best coverage for him: under, 1.160 (n = 119). Worst: switch, 0.676 (n = 111).
- **Spread 0.484** points per pick against a threshold of 0.150, which is **3.2 times the
  line**.
- Approximate standard error 0.127, so spread / SE = **3.8**.
- **H0 is rejected: his production is scheme-dependent.**
- Opponents use the coverage he beats (under) 17.9% of the time and the one that stops him
  (switch) only 16.7%. Over is the default at 64.9%.
- Chart: `images/02-usage-vs-value.png`

![Coverage usage against how well it works](images/02-usage-vs-value.png)

**Notes**

The code can say no. Had the spread been below 0.150, the script would have printed that
H0 is retained. Be upfront about the one weakness: the worst coverage was picked after
looking at the same data, so the best-minus-worst gap is biased upwards. The next three
slides test exactly that.

---

## Slide 9: B3. Step 3B.4: is it a real effect or a small-sample illusion?

**On the slide**

- Same measurement for all 26 peers: their points per pick against switch minus their own
  season average.
- **14 of 26** are worse against switch. The league-wide average effect is tiny:
  **-0.024** (std dev 0.122).
- Some handlers do clearly better: Kendrick Perry **+0.349**, Trent Forrest **+0.140**.
- Huertas: **-0.238**, z = **-1.75**, **2nd most hurt of 26** (Facundo Campazzo is
  -0.244).
- Chart: `images/04-peer-check.png`

![Effect of switching on all 26 handlers](images/04-peer-check.png)

**Notes**

This is the honesty slide. "Switch everything" is not a general answer to the ACB
pick-and-roll. What makes the finding interesting is that Huertas is an extreme case. It
is a player-specific scouting instruction and not a league-wide rule. Noise warning: one
handler's delta carries a standard error of about 0.11 (his own is 0.09), the same size
as the 0.12 spread across handlers, so the z-score overstates how unusual he is. The
shrinkage model on slide 16 puts a number on that.

---

## Slide 10: B4. Step 3C: why does switch work on him?

**On the slide**

| What he does | over | under | switch |
|---|---|---|---|
| Shoots | 42.0% | 45.4% | **28.8%** |
| Passes | 50.8% | 47.1% | **64.9%** |
| Turns it over | 10.4% | 6.7% | **12.6%** |
| Scores | 27.1% | 34.5% | **10.8%** |
| Two-point FG% | 66.7% | 81.0% | **31.8%** |
| Three-point rate | 7.2% | 22.2% | 31.2% |

- Assists do **not** fall against switch (17.1% against 17.6%). Assist opportunities rise
  to **34.2%**, his highest.
- Screen location: middle 0.950 points per pick (515 picks), step-up 0.716 (67 picks).
- Chart: `images/05-mechanism.png`

![Four measures of what changes when the defence switches](images/05-mechanism.png)

**Notes**

He stops attacking and defers. Shots fall from about 42-45% of his picks to 28.8%, and
passes rise to 64.9%. When he does shoot he finishes worse (two-point FG 31.8% against
66.7% versus over and 81.0% versus under, on few attempts). The nuance is that his vision
isn't broken. He keeps creating looks, and they are converted less often. This is an
association and not proof of cause.

---

## Slide 11: B4. Is the scoring gap just noise? (Wilson intervals)

**On the slide**

| Coverage | Picks | Score rate | 95% interval |
|---|---|---|---|
| over | 431 | 27.1% | 23.2% to 31.5% |
| under | 119 | 34.5% | 26.5% to 43.4% |
| switch | 111 | **10.8%** | **6.3% to 18.0%** |

- The switch interval lies entirely below the other two. The gap in how often he scores
  is **not** a small-sample illusion.

**Notes**

I used Wilson intervals because they behave sensibly with small counts. This is the
counterweight to slide 9. The points-per-pick delta is noisy, but the scoring-rate gap on
the same picks is clearly outside the luck range.

---

## Slide 12: B5. Step 3D: checking the claim on raw events and tracking

**On the slide**

- One fully tracked game: Real Madrid against Lenovo Tenerife (game 184439).
- 58 picks involve him as handler (38 direct). In this game: over 24, under 10, switch 4.
- His 17 shots: **11 made (64.7%)**. Mean closest defender on his shots **5.26 ft**,
  against 4.38 ft for all shots in the 10 games.
- Tracking: 50,192 frames on court (33.5 min), 11,175 ft covered, p95 speed **13.49
  ft/s**. His speed ranks **18th of 23** tracked players (22% are slower).
- Chart: `images/06-shot-map.png`

![Every shot he took in the tracked games, drawn on a half court](images/06-shot-map.png)

**Notes**

This links the aggregate to individual possessions. Only 4 switch picks occur in this
game, so it can't test the effect. It is a hint about the mechanism. The speed result is
consistent with a physical reason why a switch works (it removes the screen advantage and
asks him to beat a bigger defender one-on-one), but one game is thin evidence. Say it
that way.

---

## Slide 13: B6. What to do with it: the scouting report

**On the slide**

- **If you defend Tenerife:** switch every on-ball screen involving Huertas. Do **not**
  play under (1.160, the best of any peer against any coverage). Force the screen
  off-centre.
- **If you are Tenerife:** re-screen right after the switch, use him as the screener
  sometimes, put better finishers where he creates the looks, and attack switches early in
  the shot clock.
- **Expected value:** he runs 24.6 direct picks per game (4.4 under, 16.0 over). Switching
  them instead saves about 2.1 + 3.7 = **5.8 points per game** conceded on his picks
  alone.

**Notes**

Show the arithmetic: 4.4 x (1.160 - 0.676) = 2.1 and 16.0 x (0.907 - 0.676) = 3.7. For
context, the 10 sample games were decided by 8.9 points on average, and five of them by 5
or fewer. Then give the caveats on the next slide straight away. The 5.8 is an upper
bound and not a promise.

---

## Slide 14: B7. Limitations, stated honestly

**On the slide**

- Offence-only data: it says nothing about his defence.
- 111 picks against switch is enough for the **direction**, not for a precise number.
- Coverage labels come from a model, not a coach. A soft switch and a true switch can
  blur.
- The effect is **player-specific** (league mean -0.024). Never generalise it to
  "switching beats the pick-and-roll".
- Selection bias: the worst coverage was chosen after seeing the data.
- Ice (2 picks) and blitz (1 pick): we don't know how he handles them.
- He may adapt, so the 5.8 points per game is an upper bound for a first meeting.

**Notes**

Cover this slide without getting defensive. It is what makes the rest credible. The
shrinkage check on slide 16 is the numbers version of the selection-bias point.

---

## Slide 15: C1. ML check 1: can we beat the vendor's shot score?

**On the slide**

- 1,433 usable shots (41.7% made), a 430-shot test set and 17 feature columns.
- Out-of-sample AUC (0.5 is guessing): logistic regression **0.641**, gradient boosting
  **0.582**, vendor `shotQuality` **0.696**.
- Brier score (lower is better): vendor **0.213**, logistic 0.225, boosting 0.243 (equal to
  always guessing the base rate).
- Paired bootstrap: the vendor score beats both models, and both gaps exclude zero.

**Notes**

This is a negative result, and I present it as one. With defender distance, shot
distance, a three-point flag and the shot type, we can't beat the shot quality that
already ships with the data. The model weights make sense (farther shot -0.604, farther
defender +0.341), but the ranking power is lower. The +/- on each AUC is about 0.05 on
430 shots, which is why the bootstrap is shown.

---

## Slide 16: C2. ML check 2: how much of the switch effect is noise?

**On the slide**

- Method: empirical-Bayes shrinkage of the 26 peer deltas, to separate real differences
  between handlers from sampling noise.
- **87%** of the spread between handlers is what noise alone would produce, and 13% is
  real.
- Huertas: raw **-0.238** (standard error 0.086), weight on his own number **0.21**,
  shrunk delta **-0.070**, rough 95% range **-0.147 to +0.008**.
- Depending on the noise assumption, the answer runs from -0.156 to -0.024.

**Notes**

This is the numbers answer to the question raised on slide 9. The direction is still
negative, and he is still the second most negative raw delta. The size is probably much
smaller than -0.238, and the range includes zero. So the headline -0.238 should be
presented as an upper estimate and not a settled figure. An earlier version of this
script gave a circular result (weight 0.99) that looked like a confirmation, and I
replaced it with the standard-error formula.

---

## Slide 17: C3. ML check 3: can a model predict how a pick ends?

**On the slide**

- 823 direct picks, 449 positive (54.6%), 15 features, 5-fold cross-validation, random
  forest.
- AUC **0.490** (std 0.040 across folds), pooled 0.486.
- The no-skill band (what pure luck produces on 823 picks) is **0.460 to 0.540**, and the
  model is **inside it**.
- Quarter ranks first by internal importance (0.429) but adds only +0.017 AUC on unseen
  picks.

**Notes**

Coverage type, screen location and quarter, as recorded, don't predict whether a pick ends
well. That is why this model neither confirms nor contradicts the switch finding. The
finding rests on the season tables and not on this model. Huertas has only 38 direct picks
in these ten games, all in one game, so even a good model could say little about him.

---

## Slide 18: C4. ML check 4: does the choice of model matter?

**On the slide**

| Model | AUC mean | Train AUC | Gap |
|---|---|---|---|
| Logistic regression | 0.465 | 0.539 | +0.074 |
| Random forest | **0.490** | 0.592 | +0.102 |
| Gradient boosting | 0.465 | 0.630 | +0.164 |

- All three are inside the no-skill band. The best-to-worst gap is 0.025, smaller than the
  fold-to-fold noise (0.033).
- The real difference is **overfitting**. Boosting fits its training picks best and unseen
  picks worst.

**Notes**

Asking "which model is best" has no meaningful answer when none beats chance. What the
table does show is the value of cross-validation. The train AUC of 0.630 looks good until
you see it drop to 0.465 on unseen picks.

---

## Slide 19: C5. ML check 5: the full metric suite

**On the slide**

| Model | Accuracy | F1 | Brier | Log loss |
|---|---|---|---|---|
| Logistic regression | 0.482 | 0.525 | 0.259 | 0.725 |
| Random forest | 0.499 | 0.521 | 0.254 | 0.700 |
| Gradient boosting | 0.485 | 0.595 | 0.274 | 0.778 |
| *Constant guess* | *0.546* | - | *0.248* | *0.689* |

- No model beats "always say positive" on accuracy, and every Brier score and log loss is
  worse than the constant guess.
- Boosting's higher F1 comes from calling 72.8% of picks positive (54.6% really are).

**Notes**

Don't let the 0.595 F1 mislead the audience. It comes from over-calling positives, and its
log loss (0.778) is the worst of the three. AUC and the other metrics agree.

---

## Slide 20: C6. ML check 6: does a neural network help?

**On the slide**

- Hypothesis written before running: a small network won't beat simpler models on 823
  picks of mostly one-hot columns.
- Tiny network (one layer of 8, 137 weights): AUC **0.463**. Its pooled AUC (0.459) falls
  marginally below the band, which means noise or overfitting, not a rule that works in
  reverse.
- Deeper network (16 then 8, 401 weights): AUC **0.468**, train AUC 0.569 against 0.468
  unseen.
- Best non-network (random forest): 0.490. **The hypothesis held.**

**Notes**

Be careful with the scope of the claim. It is a result about this data (a few hundred
picks, a few one-hot columns) and not about neural networks in general. 401 weights
learned from 823 picks is 0.5 weights per pick, so the deeper network can simply memorise.

---

## Slide 21: C7. ML check 7: do richer inputs and a stricter test help?

**On the slide**

- `improved_models.py` asks the questions of slides 15 and 17 again with more inputs
  (contest level, shot clock, each player's season rates without the ten games) and a
  stricter test: leave-one-game-out, so each game is predicted by a model that never saw it.
- **Shots** (1,433 shots, 41.7% made): AUC rises from **0.622** (v1 logistic) to **0.668**
  (v2 average of two models). Paired gain **+0.046** (+0.024 to +0.068).
- The vendor `shotQuality` still wins at **0.715**. The v2 average minus the vendor is
  -0.048 (-0.075 to -0.020).
- Most of the gain is the contest level. Without it the v2 logistic falls from 0.665 to
  0.630.
- **Picks** (823 picks, no-skill band 0.460 to 0.540): v1 0.450, v2 logistic 0.514, v2
  boosting 0.518. All three are **inside the band**.
- A compact model (shot clock plus handler quality) reaches **0.563** (0.521 to 0.603), above
  the band. Picks with 18 to 24 s left on the clock end well 62.0% of the time, against
  40.6% with 0 to 6 s left.

**Notes**

Don't compare these AUCs with slide 15. That slide used a random split (logistic 0.641), and
this one uses leave-one-game-out (v1 logistic 0.622), which is stricter. Say that the
compact pick model was chosen after looking at the same 823 picks, so its 0.563 is slightly
optimistic: it is a lead to confirm on new games and not a result. The script's own verdict
is that coverage adds nothing at the level of one pick. That does not contradict the
season-level finding, which averages hundreds of picks.

---

## Slide 22: D1. Scouting cards and role boards (`scouting.py`)

**On the slide**

- The method of steps 3A to 3B applied to every player the season tables can judge, with
  every effect and ranking noise-adjusted (empirical-Bayes shrinkage).
- One scouting card for each of the **26** handlers, a one-page sheet, and four role boards:
  shooters (150+ attempts, n = 108), pick-and-roll handlers (100+ picks, n = 81), screeners
  (150+ picks, n = 55) and drivers (100+ drives, n = 69).
- Sheet: Huertas is still first on coverage dependence. Raw spread **0.484**, noise-adjusted
  **0.205**, defend with switch, effect **-0.070**. Next is Dominik Mavra (raw 0.285,
  adjusted 0.140).
- Handlers board: Huertas is first again, 664 picks, 0.914 points per pick, **0.874** after
  adjustment (board average 0.694). Noise alone would produce about **41%** of the spread in
  raw values on this board.
- The sheet puts the value of switching his picks at **1.7 points per game**, against 5.8 from
  the raw numbers on slide 13.

**Notes**

This is the same story as slides 9 and 16 told for the whole league. The direction survives
the noise adjustment and the size shrinks a lot (0.484 to 0.205). So use 1.7 as the
cautious figure and 5.8 as the ceiling. Run `python analysis/scouting.py --player "Perry"` to
show one player's rank in every role. It takes under a second.

---

## Slide 23: D2. What makes one shot better than another (`shot_quality.py`)

**On the slide**

- 1,322 usable shots from the 10 tracked games (1,459 events; 111 missed shots on which the
  shooter was fouled and 26 shots without a location are left out). 597 made (45.2%), 1.034
  points per shot.
- Each shot gets 30 features from the tracking frame at release and the frames 0.5 s and 1 s
  before, in five groups: location, pressure, movement, spacing and context.
- **Location comes first:** rim 1.188 points per shot (n = 554), two-point jumper 0.745
  (n = 255), three 1.012 (n = 513).
- **Pressure is next.** Against the location baseline, a closest defender 6+ ft away adds
  **+0.158** points per shot (n = 282), and one inside 2 ft costs **-0.168** (n = 199).
- With location held fixed, **8 of 30** features have an AUC range that excludes 0.50. The
  top three: closest defender distance 0.572, catch-and-shoot 0.552, dribbles before the shot
  0.453.

**Notes**

Say that about 1.5 of 30 features would pass the 95% line by luck, so 8 is more than chance
but the lower-ranked ones are weak. These are associations and not causes: better players
get better looks. No model is fitted here, and positions are video estimates (about 1.5 ft
average error, 4 to 5 ft when extrapolated). This slide is slide 5 done properly: the
defender-distance effect is still there once the shot's location is held fixed. The mean
AUC distance from 0.50 is largest for pressure (0.038), then movement (0.032), spacing
(0.021), location (0.016) and context (0.013).

---

## Slide 24: What all the evidence says together

**On the slide**

| Question | Answer |
|---|---|
| Is Huertas scheme-dependent? | **Yes**: 0.484 spread, 3.2 times the threshold |
| Is "switch" a league-wide answer? | **No**: mean effect -0.024, 14 of 26 hurt |
| Why does it work on him? | He shoots less (28.8%), finishes worse (31.8%) and scores 10.8% of the time |
| Is the effect size reliable? | **Not exactly**: it shrinks from -0.238 to about -0.07 |
| Can ML predict pick outcomes? | **Not from coverage, location and quarter**: every such model sits inside the no-skill band. Only a compact shot-clock model leaves it (0.563), and that is a lead |
| Does ML beat the vendor shot score? | **No**: 0.696 against 0.641 and 0.582 on a random split, and 0.715 against 0.668 with richer inputs and leave-one-game-out |
| Is Huertas still first on the scouting sheet? | **Yes**: raw spread 0.484, noise-adjusted 0.205 |
| What makes a shot better? | Location first, then defender distance (+0.158 at 6+ ft, -0.168 inside 2 ft) |

**Notes**

The direction is solid and supported from several angles. The size should be treated as an
upper bound. The machine-learning work didn't find a better predictor than the data
already contains, and it didn't independently confirm the headline number. What it added
is a measured reason for caution. The later checks (slides 21 to 23) add one lead, the shot
clock, and a ranking of shot features. Neither changes the verdict.

---

## Slide 25: How the work was checked

**On the slide**

- Every script was run again. The six saved reports and all 7 charts reproduce **byte for
  byte**, and two runs of `shot_quality.py` print the same report.
- Each document was compared with its script and its saved report: numbers, thresholds,
  model settings, command-line options, function names and quoted code.
- Fixes were made to scripts and documents. Every change was shown as a diff, approved,
  backed up and checked again. The change record is `docs/CHANGES.md`.
- Seed 42 for every model, so running it again gives the same figures.

**Notes**

Use this slide to answer "can I trust the numbers on the slides?" The figures on slides 1
to 20 are copied from saved outputs that a fresh run reproduces exactly. Slides 21 to 23
come from fresh runs of `improved_models.py`, `scouting.py` and `shot_quality.py`, which
have no saved report. `shot_quality.py` prints the same report on two runs.

---

## Slide 26: Next steps and questions

**On the slide**

1. Split the analysis by opponent: which coaches already switch?
2. Track a time trend: is his switch efficiency falling across the season?
3. Extend to his main screener, Giorgi Shermadini (21 of his 38 direct picks in the
   tracked game), to evaluate the pairing and not the man.
4. Check the "coverage spread" scouting sheet (`scouting.py`, built for all 26 handlers) on
   games outside the sample, and confirm the shot-clock lead of slide 21 on new games.

- Questions?

**Notes**

Close on the scouting sheet. A low-spread handler is scheme-proof and safer to acquire. A
high-spread one depends on the matchup and can be neutralised in a playoff series. Remind
the audience of the biggest open gap: ice and blitz have too few picks to judge.

---

## Appendix: where each number lives

| Slides | Source file |
|---|---|
| 3 | `analysis/project_report.txt`, section 2 |
| 4, 5 | `analysis/report.txt`, sections 1 to 3 |
| 6 to 14 | `analysis/project_report.txt`, steps 3A to 5 |
| 15 to 20 | `ml_analysis/METRICS-SUMMARY.md`, sections 1 to 6 |
| 21 | `python ml_analysis/improved_models.py`, parts 1 and 2 and the verdict (no saved report) |
| 22 | `python analysis/scouting.py`, parts 2 and 3.2 (no saved report) |
| 23 | `python analysis/shot_quality.py`, sections 1, 2, 8 and 9 (no saved report) |
| 24 | `ml_analysis/METRICS-SUMMARY.md`, overall conclusion, `analysis/project_report.txt`, step 5, and the outputs of slides 21 to 23 |
| Charts | `docs/images/01` to `07`, regenerated with `python docs/make_charts.py` |
| Terms | `analysis/GLOSSARY.md`, `ml_analysis/METRICS-GLOSSARY.md` |
