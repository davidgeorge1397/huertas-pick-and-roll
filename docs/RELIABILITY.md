# What Can Be Trusted: A Reliability Guide to Every Analysis

This page answers one question for each analysis and script in the project: **how far can
you rely on what it says?** It separates what is solid, what is probable, what is only a
hint and what the data does not support. Every number here is taken from a saved report or
from a fresh run of the code, and the source is named next to it.

If you only have two minutes, read sections 1 and 11.

---

## 1. The rating scale and the one-page summary

| Rating | What it means | How to use it |
|---|---|---|
| **Solid** | Checked against an outside fact, or built on a large sample, or the same answer came out of several independent checks. | Safe to state as a finding. |
| **Probable** | The direction is supported and survives the checks, but the size is uncertain. | Say "the data points to ...", and give the range. |
| **Hint** | One game, a small count, or a figure chosen after looking at the same data. It fits a story but cannot carry a decision. | Say "a lead to confirm". Never quote it as a result. |
| **Not supported** | Tested and nothing was found, or the claim was checked and withdrawn, or the data cannot answer it. | Do not claim it. |

The summary, one row per analysis:

| Analysis (script) | Sample behind it | Best rating | What is reliable | What is not |
|---|---|---|---|---|
| Data audit (`project.py` step 2) | 10 games | **Solid** | All 10 final scores rebuilt exactly from the events | Says nothing about picks, drives or other families |
| League picture (`analyze.py`) | 293 games of tables, 10 games of events | **Solid** for zone and contest tables, **Probable** for event tables | Zone values, contest effect, `shotQuality` deciles | Shot-type gaps with under 100 attempts; the coverage mix is only these 10 games |
| Huertas efficiency (`project.py` 3A) | 664 direct picks | **Solid** | 0.914 PPP, first of 26 handlers on volume and efficiency | Nothing in it explains why |
| Coverage split and test (`project.py` 3B) | 119, 431 and 111 picks | **Probable** | Direction: under best, switch worst | The size of 0.484; the "worst coverage" was picked after looking |
| Peer check (`project.py` 3B.4) | 26 handlers | **Probable** | The effect is specific to him, not league-wide | His z of -1.75 is overstated by noise |
| Mechanism and speed (`project.py` 3C, 3D) | 4 switch picks in tracking, 1 game, 17 shots | **Hint** | Nothing quotable as proof | Everything: one game |
| Shrinkage (`ml_project.py` Model 2) | 26 handlers | **Probable** | About 87% of the spread between handlers is noise; the shrunk effect is about -0.07 | A precise size |
| Shot model v1 (`ml_project.py` Model 1) | 1,433 shots, one split of 430 | **Probable** | The vendor score ranks shots better than a model built here | The exact AUC values |
| Pick models (`pick_outcome_model.py`, `model_comparison.py`, `metrics_report.py`, `neural_network_test.py`) | 823 picks | **Solid** as a negative result | Coverage, location and quarter do not predict how a pick ends | Any claim that a model "confirms" or "contradicts" the switch finding |
| Stricter models (`improved_models.py`) | 1,433 shots, 823 picks, leave-one-game-out | **Probable** for shots, **Hint** for picks | Shot AUC 0.622 to 0.668; contest level carries the gain | The compact pick model (0.563) |
| Coverage scouting (`scouting.py`) | 26 handlers, 250+ direct picks each | **Probable** for the method, **Hint** for each lean | Spreads shrink a lot once noise is removed; no handler has a clear best coverage | Any individual "best coverage" as an instruction |
| Shot quality (`shot_quality.py`) | 1,322 shots | **Solid** for location, **Probable** for pressure | Location first; open shots beat tight ones | Causes; any single feature as a predictor |
| Charts, Word report, slides | copies of the above | **Solid** as copies | They match the saved reports | They add no new evidence |

---

## 2. The data underneath everything

| Layer | Reliability | Why |
|---|---|---|
| Final scores in the 10 tracked games | **Solid** | 10 of 10 rebuilt exactly from shots and free throws (`project_report.txt`, `REPORT.md` 2.3). Over the whole season the publisher reports an exact match in about 95% of team-games (`ANALYSIS.md` 3.1) |
| Season tables (shots, drives, picks) | **Solid** as counts, with a scope limit | 22,085 total against 22,083 summed over the coverages (99.99%), 314 rows with no duplicates, 5 traded-player "total" rows excluded. They cover 293 of 327 games, so 34 fixtures are missing |
| Coverage labels (over, under, switch, ice, blitz) | **Probable** | They come from the vendor's model, not from a coach. Soft switches and true switches may be mixed (`REPORT.md` 5.5) |
| Direct-pick flag | **Probable** | The vendor's own rule. The season tables count only direct picks, and so does every script here |
| Tracking positions, detected | **Solid** | Average error 0.84 ft (game 114086, 124,796 frames, 80.7% detected) |
| Tracking positions, extrapolated | **Not for fine work** | Average error 4.36 ft, five times worse. Anything sensitive to a few feet must filter on `isDetected` |
| Speed and distance from tracking | **Hint** | Raw speed reaches 39.24 ft/s (an artefact). Distances are inflated because a substituted player stays in the tracking, so they are relative figures and not workloads |
| Minutes from frame counts | **Not supported** | Frame presence is not playing time. One player shows 47.9 minutes in a 40-minute game |
| Everything about Huertas in the tracking | **Hint** | He appears in 1 of the 10 tracked games (game 184439), with 38 direct picks, only 4 of them against a switch |
| Defence | **Not supported** | The season tables are offence only. Nothing here says how well he defends |

---

## 3. `analyze.py`: the league picture (`ANALYSIS.md`, `report.txt`)

| Finding | Number | Rating | Reason |
|---|---|---|---|
| Zone value order | restricted 1.355, corner 3 1.134, above-break 3 1.054, paint 0.987, mid-range 0.811 PPS on 38,029 shots | **Solid** | Season tables, large counts, and the order is the one basketball theory predicts |
| Mid-range is the worst zone | 4,017 attempts, 10.6% of shots | **Solid** | Same table |
| "A third of mid-range turned into corner threes is worth about 430 points a season" | arithmetic on the tables | **Hint** | An illustration that assumes shot quality would not change, which nothing here tests |
| Open beats contested | open 1.373 against heavy 0.970 PPS (season tables) | **Solid** | Large counts. It is an association: open shots are also better shots |
| Defender distance ladder | 0.790 PPS under 2 ft up to 1.200 at 10+ ft | **Probable** | 10 games. The 10+ ft row has only 70 shots, and FG% dips slightly between 2-4 ft and 4-6 ft |
| `shotQuality` is calibrated | deciles run from 19.6% to 82.6% made on 1,433 shots | **Probable** | Rises at every step but one (decile 6 dips, n = 143). It shows the score works as a ranking, not that each decile value is exact |
| Floater is a trap shot | 0.535 PPS on 71 attempts | **Hint** | 10 games and a small count. It is also the shot you get after a stalled drive, so part of the gap is the situation |
| Pull-up trails catch-and-shoot | 0.838 against 0.943 PPS | **Hint** | A gap of 0.11 on 277 and 230 shots "suggests something but doesn't prove it" (`ANALYSIS.md` 3.5) |
| Coverage mix: 68.9% over, 15.2% under, 14.5% switch | 823 direct picks, 10 games | **Probable** for these games | Not a league figure, and nothing here compares it with other leagues |
| Switching has the highest handler turnover rate | 8.4%, about 10 of 119 | **Hint** | About 10 turnovers behind it, so a gap this size can easily be chance |
| Ice is "nearly absent" | 10 of 823 | **Solid** as a count, **Not supported** for any effect | Ten picks cannot show anything |
| Tracking quality | 0.84 ft against 4.36 ft | **Solid** for game 114086, **Probable** for others | One game. The README gives 76-83% detection across games |
| Drives: 37.6% end in a pass, 37.3% in a rim attempt | 660 drives | **Probable** | The script does not value a kickout, because it does not link it to the shot that follows |

Two counting conventions sit side by side in this script. The season tables follow the
box-score rule and leave out misses on which the shooter was fouled. The event tables count
every row, including 111 fouled misses. So event-level FG% and PPS (41.5% and 0.953 over
the 10 games) cannot be compared directly with the season tables (`ANALYSIS.md` section 5).

---

## 4. `project.py`: the Huertas study (`REPORT.md`, `project_report.txt`)

### 4.1 What is solid

| Claim | Number | Why it is solid |
|---|---|---|
| He is the busiest handler | 664 direct picks, 1st of 26 | Season table, no modelling |
| He is the most efficient of the busy handlers | 0.914 PPP, 1st of 26, +0.199 (27.9%) above the 0.715 peer average | Same table. Correlation of volume with efficiency is only r = 0.38, so leading both lists is unusual |
| The data reproduces official scores | 10 of 10 | An outside fact, not a self-check |
| PPP is the right yardstick | | It counts his shot, the pass that leads to another player scoring, and empty turnovers |

### 4.2 What is probable

| Claim | Number | What limits it |
|---|---|---|
| Against a switch he is worse than against the other coverages | 0.676 PPP (n = 111) against 0.907 over (n = 431) and 1.160 under (n = 119) | The spread of 0.484 is 3.2 times the 0.150 threshold, and the approximate standard error of the gap is 0.127 (spread over SE about 3.8). So the direction is clear, but "best minus worst" of noisy figures is biased upward |
| The score rate against a switch is lower | 10.8% (Wilson 6.3-18.0) against over 27.1% (23.2-31.5) and under 34.5% (26.5-43.4) | The intervals do not overlap. This is the cleanest single piece of evidence |
| The effect is specific to him | peer mean -0.024 PPP (std 0.122); 14 of 26 handlers are worse against a switch | Kendrick Perry is +0.349 and Trent Forrest +0.140. So "switch everything" is not a league rule |
| He is among the most affected | z = -1.75, second of 26 (Campazzo -0.244) | Sampling noise on one handler's delta (0.08 to 0.16, his own 0.09) is about as large as the spread between handlers (0.12), so 1.75 overstates it |

### 4.3 What is only a hint

| Claim | Number | Why it is only a hint |
|---|---|---|
| The size of the switch penalty, -0.238 PPP | | Treat it as an upper estimate. The shrunk figure is about -0.07 (section 5) |
| "About 5.8 fewer points conceded per game" | 16.0 x 0.231 + 4.4 x 0.484 = 3.7 + 2.1 | Four reasons it is an upper bound: it assumes he does not adapt; the cost of switching elsewhere is not priced (offence-only data); the worst coverage was chosen after looking at the same data; and it uses the raw penalty that shrinkage cuts by about 70% (-0.238 to -0.07). Do not quote it as a forecast. `scouting.py` gives the more cautious figure of about 1.7 points per game |
| Why a switch hurts: he shoots less (28.8%), passes more (64.9%), scores less often (10.8%) | Shoot, pass and score rates by coverage | Association only, and the shot counts behind the shooting rates are small |
| Two-point FG falls from 81.0% (under) to 31.8% (switch) | | Few attempts, and the three-point rate rises from 7.2% to 31.2%, so the mix also changes |
| His assist-opportunity rate is highest against a switch (34.2%) | | A suggestion that the switch hurts finishers and not his vision. Not tested for noise |
| Middle picks 0.950 PPP, step-ups 0.716 PPP | | No sample size or noise check is given for the step-up figure |
| He is slow: 18th of 23 tracked players, p95 13.49 ft/s, 22nd percentile | 50,192 frames, 11,175 ft in one game | One game. It "fits a switch asking him to win with speed" but does not show it. In the same game he faced only 4 switch picks |
| His shots are mostly mid-range | 17 shots in game 184439, 11 made (64.7%) | 17 shots cannot show a season pattern |
| His defender is farther away than average | 5.26 ft against 4.38 ft league mean | One game |

### 4.4 What is not supported

| Claim | Reason |
|---|---|
| "Switch every screen he handles" as a general instruction | The effect is not league-wide, the size is uncertain and the cost elsewhere is unmeasured. It is a hypothesis to test against video |
| Anything about ice or blitz | 2 and 1 picks |
| That he gets worse as he ages | One game of speed data and no time trend |
| That the switch "breaks" his vision | The data suggests the opposite, but only as an association |

---

## 5. Shrinkage and the first shot model (`ml_project.py`)

### 5.1 Model 2, empirical-Bayes shrinkage

| Quantity | Value | Rating |
|---|---|---|
| Share of the spread between handlers that is noise | 87% (0.01292 of 0.01492) | **Probable**. The variance formula is approximate, which is why the script reruns it with every variance scaled |
| Huertas shrunk effect | -0.070 PPP, weight 0.21, rough range -0.147 to +0.008 | **Probable** as a direction, **Hint** as a number |
| Across noise assumptions | -0.156 (x0.60) to -0.024 (x1.25 and above) | The honest range. The central range includes zero |
| Direction | Still negative | **Probable** |

It does not confirm the raw -0.238. It says the true effect is probably smaller. An earlier
version "confirmed" the finding with a weight of 0.99, but that calculation was circular and
was replaced (`SESSION-LOG.md`).

### 5.2 Model 1, shot-make model against the vendor score

| Model | AUC | Brier |
|---|---|---|
| Logistic regression | 0.641 | 0.225 |
| Gradient boosting | 0.582 | 0.243 |
| Vendor `shotQuality` / 100 | 0.696 | 0.213 |

**Probable.** The paired bootstrap says the vendor beats both models and the differences
exclude zero. But it is one split of 430 shots (179 made), and an AUC moves about 0.05 by
chance alone. Trust the order, not the values.

---

## 6. The pick-outcome models (four scripts, one dataset)

`pick_outcome_model.py`, `model_comparison.py`, `metrics_report.py` and
`neural_network_test.py` use the same 823 direct picks, 449 of them positive (54.6%).

| Result | Value | Rating |
|---|---|---|
| Every AUC is inside the no-skill band of 0.460 to 0.540 | forest 0.490 (pooled 0.486), logistic 0.465, boosting 0.465, networks 0.463 and 0.468 | **Solid** negative result |
| Accuracy | 0.482 to 0.499, below the always-"positive" 0.546 | **Solid** |
| Brier and log loss | all worse than the constant guess (0.248 and 0.689) | **Solid** |
| Which model is best | gap of 0.025 is smaller than the fold noise of 0.033 | There is no meaningful answer |
| Overfitting gaps | boosting +0.164, forest +0.102, logistic +0.074 | **Solid**, and the real difference between the models |
| Feature importance rankings | `period` first at 0.429 (Gini), but permutation importance +0.017 | **Not supported**. The rankings rank noise |
| The coverage table "model" column | hovers near 0.5 | **Not supported**. It carries no information |
| That these models confirm or contradict the switch finding | | **Not supported**. They cannot predict outcomes at all, so they say nothing about it |
| The subject's rows (over 87.5%, under 80.0%, switch 75.0%) | 24, 10 and 4 picks, all in one game | **Hint**. The Wilson intervals overlap almost completely |

What the result does and does not mean: coverage, location and quarter, as recorded here,
do not predict how a single pick ends. That is a statement about these inputs and this
sample. It is not a statement that coverage does not matter, because the season-level
finding rests on hundreds of picks per handler.

---

## 7. `improved_models.py`: stricter models

Leave-one-game-out (10 folds, each game predicted by a model that never saw it), player
quality computed without the player's own tracked events, and a paired bootstrap.

| Result | Value | Rating |
|---|---|---|
| Shot model v2 beats v1 | AUC 0.622 to 0.668, paired gain +0.046 (range +0.024 to +0.068) | **Probable**. The range excludes zero |
| Contest level carries most of the gain | 0.665 falls to 0.630 without it | **Probable** |
| Shooter make rates and shot context | about +0.005 each | **Hint**. Too small to rank |
| Clock and region | add nothing | Not supported as inputs |
| The vendor still leads | 0.715 against 0.668 (gap -0.048, range -0.075 to -0.020) | **Probable** |
| v2 pick models | 0.514 and 0.518 | **Solid** negative: inside the band |
| Compact pick model (shot clock plus handler quality) | 0.563 (0.521-0.603) | **Hint**. Above the band, but its inputs were chosen after looking at the same picks, so the score is optimistic |
| Shot clock pattern | 40.6% positive with 0-6 s left, 62.0% with 18-24 s left | **Hint** to confirm on new games |
| Coverage adds nothing at single-pick level | | **Probable** for these inputs |

The script's docstring says about 50 seconds and the run took 18. Run time is not a
reliability matter, but do not quote the docstring figure.

---

## 8. `scouting.py`: coverage scouting for 26 handlers (`SCOUTING.md`)

| Result | Value | Rating |
|---|---|---|
| Raw spreads shrink a lot once noise is removed | Huertas 0.484 to 0.205; Perry 0.430 to 0.033 | **Probable**. This is the main reliable lesson: raw spreads of single handlers are inflated |
| Noise share of the spread on the boards | shooters 41% (n = 108), handlers 41% (n = 81), screeners 29% (n = 55), drivers 49% (n = 69) | **Probable** |
| No handler has a "clear" best coverage | 19 of the 26 have a lean and 7 have none | **Probable**. It is a statement about what the data can separate |
| Huertas switch effect | -0.070 (range -0.156 to +0.016), a "lean" | **Hint**. Same figure as section 5 |
| A lean for any named handler | | **Hint**. "Leans are hypotheses, not instructions" (`SCOUTING.md` section 5) |
| Points per game | about 1.7 against 5.8 raw | **Hint**, and still an upper bound because he may adapt |
| Ice and blitz | thin | **Not supported** |
| Merged players' `games_played` | may double count | A known limit. Not context-adjusted |

---

## 9. `shot_quality.py`: what makes a shot better (`SHOT-QUALITY.md`)

Sample: 1,322 usable shots out of 1,459 events (111 fouled misses and 26 shots without a
location dropped), 597 made (45.2%), 1.034 points per shot.

| Result | Value | Rating |
|---|---|---|
| The inputs are sound | Shooter position against the event: median 0.000 ft, max 2.9 ft. Defender distance matches on 99.5% of shots. 88.6% of shots have both players directly detected | **Solid**. Checked against the event records |
| Same result without estimated positions | repeated on 1,171 detected-only shots | **Solid**. Robustness check passed |
| Location comes first | rim 1.188, two-point jumper 0.745, three 1.012 PPS | **Solid** |
| Pressure | +0.158 for a defender 6+ ft away (n = 282), -0.168 inside 2 ft (n = 199) | **Probable**. It is an association: open shots are also better looks |
| "No pass before the shot" is -0.219 | | **Hint**. Whether it is the cause (the pass creates the openness) is open |
| Shot clock and score | change the mix more than the value of a shot | **Probable** |
| 8 of 30 features exclude AUC 0.50 | about 1.5 expected by chance | **Probable** that some are real |
| Best single feature | closest defender, AUC 0.572 | **Weak**. Catch-and-shoot 0.552, dribbles 0.453. None is a usable predictor alone |
| Correlation with the vendor score | | A consistency check only |
| Causes | | **Not supported**. Associations, not causes |
| A fitted model | | **Not supported**. None is fitted here |

Position error is about 1.5 ft on average and 4-5 ft when estimated, and the features use
one frame plus two earlier ones. That is enough for "open or tight", but not for a few feet
of precision.

---

## 10. Derived outputs: charts, Word report, slides

| Output | Reliability | What to know |
|---|---|---|
| The 7 charts (`make_charts.py`) | **Solid** as copies | They import `analysis/project.py`, so each number comes from the same code. All 7 reproduce byte for byte |
| `WORK-REPORT.docx` (`make_work_report.py`) | **Solid** as a copy | A guard (`check_expected`) refuses to build if the fresh numbers differ from the ones the text was written with |
| The 26 slides (`PRESENTATION.md`) | **Solid** as a copy | 122 numbers on slides 1 to 20 were searched in the saved reports and all were present. Slides 21 to 23 come from a fresh run, because `scouting.py`, `shot_quality.py` and `improved_models.py` have no saved report |
| The pitch (`PITCH.md`) | Same ratings as section 4 | Anything stronger than "probable" in it should be read with section 4.3 |

None of these adds evidence. They carry the ratings above, and a chart can look more
certain than the sample deserves.

---

## 11. Safe to say, and not safe to say

**Safe to say**

- "Huertas ran the most direct picks in the league (664) and scored the most per pick
  among the 26 busiest handlers (0.914 against 0.715)."
- "Against a switch he scores less per pick than against over or under. The direction is
  clear, and the size is probably well below the raw 0.238."
- "The effect is specific to him. Across the 26 busiest handlers the mean effect is only
  -0.024."
- "Open shots are worth more than tight ones, and a shot at the rim is worth far more than
  a two-point jumper."
- "Coverage, location and quarter alone do not predict how a single pick ends."
- "Raw coverage spreads for a single handler are inflated by noise. After shrinkage no
  handler has a clear best coverage."

**Not safe to say**

- "Switching saves 5.8 points a game." It is an upper bound, and `scouting.py` suggests
  about 1.7.
- "Switch everything against him" as a settled recommendation. Test it on video first.
- "He is slow, so the switch works." One game.
- "A machine-learning model confirms the switch finding." It does not, and cannot.
- "The floater is a bad shot", "mid-range is always bad" or "pull-ups are worse than
  catch-and-shoot" as universal rules. The data shows averages in 10 games and in the
  season tables.
- Anything about his defence, about ice or blitz, or about a time trend.

---

## 12. What would make each part stronger

| To strengthen | What is needed |
|---|---|
| Everything from tracking | More than 10 tracked games, and more than one that includes Huertas |
| The switch penalty | More picks against a switch; a split by opponent and by month; video review of the coverage labels |
| Pick-outcome models | Tracking inputs such as spacing and the defender's position at the screen (the README's own suggestion) |
| Shot quality | A causal design, or at least a comparison of the same shooter in open and tight situations |
| The compact pick model | A test on games it was not tuned on |
| Defence | Defensive data, which the offence-only release does not have |

---

## 13. How this page was checked

The numbers come from `project_report.txt`, `report.txt`, `analysis/SCOUTING.md`,
`analysis/SHOT-QUALITY.md`, `ml_analysis/METRICS-SUMMARY.md`, `ml_analysis/README.md`,
`analysis/REPORT.md` and `analysis/ANALYSIS.md`, plus fresh runs of the scripts on
2026-12-13. The saved reports reproduce byte for byte. If you change the data or a model
setting, re-run the scripts and re-check this page.

**Data credit:** SkillCorner Open Data (Basketball), Liga ACB 2025-2026.
