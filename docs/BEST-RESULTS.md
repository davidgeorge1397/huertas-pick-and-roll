# The Best Result of Each Analysis

One page that gives, for every analysis and script in the project, **its best result**:
the finding you would pick if you could only quote one thing from it. Each entry has the
number, what it means in plain words and where it comes from.

For where a result is only a lead and not a proof, see the notes at the end of each
section. They are short, and `RELIABILITY.md` has the full detail.

---

## 1. The ten results to remember

| # | Result | Number | From |
|---|---|---|---|
| 1 | The data is trustworthy: every final score is rebuilt exactly from the events | 10 of 10 games | `project.py` step 2 |
| 2 | Huertas is the most used and the most efficient pick-and-roll handler of the 26 busiest | 664 picks, 0.914 points per pick (peer average 0.715) | `project.py` 3A |
| 3 | Against an "under" defence he is elite | 1.160 points per pick | `project.py` 3B |
| 4 | Against a switch he drops below the peer average | 0.676 points per pick | `project.py` 3B |
| 5 | The gap between his best and worst coverage is more than three times the threshold set in advance | 0.484 against 0.150 | `project.py` 3B |
| 6 | He scores far less often when switched | 10.8% of picks against 27.1% (over) and 34.5% (under) | `project.py` 3C |
| 7 | The most valuable shot is at the rim, the least valuable is the mid-range | 1.355 against 0.811 points per shot | `analyze.py` |
| 8 | An open shot is worth much more than a closely guarded one | 1.373 against 0.970 points per shot | `analyze.py` |
| 9 | After removing noise, the switch penalty is smaller but still negative | -0.238 becomes about -0.07 | `ml_project.py` Model 2 |
| 10 | The best shot model built here reaches an AUC of 0.668 | up from 0.622 | `improved_models.py` |

---

## 2. Result by result, per script

### 2.1 Data audit (`project.py` step 2)

| | |
|---|---|
| **Best result** | All 10 tracked games rebuild the official final score exactly from the shot and free-throw events |
| **In plain words** | The event data is not an approximation of the box score. Everything built on it starts from a checked base |
| **Source** | `project_report.txt`, `REPORT.md` 2.3 |

### 2.2 League picture (`analyze.py`)

| Best result | Number | In plain words |
|---|---|---|
| Shot value by zone | restricted area 1.355, corner three 1.134, above-break three 1.054, paint 0.987, mid-range 0.811 points per shot (38,029 shots) | The rim is worth most and the mid-range is worth least, by a wide margin |
| Open against contested | 1.373 against 0.970 points per shot | An open look is worth about 0.40 points more |
| `shotQuality` works | made rate rises from 19.6% in the lowest decile to 82.6% in the highest | The vendor's shot rating is a real ranking, not a cosmetic score |
| Best and worst shot types | dunk 1.667, floater 0.535 points per shot | A stalled drive that ends in a floater is the weakest outcome |
| Tracking accuracy | 0.84 ft error when detected, 4.36 ft when extrapolated | Filter on `isDetected` for anything sensitive to a few feet |

**Source:** `ANALYSIS.md`, `report.txt`. **Note:** the shot-type figures come from 10 games.

### 2.3 The Huertas study (`project.py`, `REPORT.md`)

| Best result | Number | In plain words |
|---|---|---|
| Usage and efficiency | 664 direct picks, first of 26; 0.914 points per pick, first of 26 (+0.199, 27.9% above average) | He leads both lists, which is rare (the two are only weakly related, r = 0.38) |
| Best coverage for him | under, 1.160 points per pick (n = 119) | Going under the screen is a gift to him |
| Worst coverage for him | switch, 0.676 points per pick (n = 111) | A switch turns the best handler into a below-average one |
| The test | spread 0.484 against a threshold of 0.150 fixed in advance | The null hypothesis (he is coverage-proof) is rejected |
| Score rate | 10.8% against a switch, 27.1% against over, 34.5% against under | The confidence intervals do not overlap, the clearest single piece of evidence |
| Peer check | z = -1.75, second most affected of 26 handlers | The effect is specific to him, not a league rule |
| Why it may happen | shoot rate 28.8%, pass rate 64.9%, assist-opportunity rate 34.2% (his highest) | He passes more and his teammates convert less, so the switch seems to hurt the finishing and not his vision |
| Where to attack | middle picks 0.950, step-ups 0.716 points per pick | Deny the middle |
| Recommendation | switch his screens and do not go under | The scouting report in one line |

**Source:** `REPORT.md`, `project_report.txt`. **Note:** the size of the switch effect is
smaller after noise is removed (see 2.4). The speed result (18th of 23 players) comes from
one game.

### 2.4 Shrinkage and the first shot model (`ml_project.py`)

| Best result | Number | In plain words |
|---|---|---|
| Noise in the handler spreads | 87% of the spread between handlers is sampling noise | An extreme raw number in a group of 26 is partly luck |
| Shrunk switch effect | -0.070 points per pick (range -0.147 to +0.008) | The direction stays negative, the size is much smaller than -0.238 |
| Vendor against own model | vendor `shotQuality` AUC 0.696 against 0.641 (logistic) and 0.582 (boosting) | The vendor's shipped score is the one to use |

**Source:** `METRICS-SUMMARY.md` sections 1 and 2.

### 2.5 The pick-outcome models (`pick_outcome_model.py`, `model_comparison.py`, `metrics_report.py`, `neural_network_test.py`)

| Best result | Number | In plain words |
|---|---|---|
| Best model | random forest, AUC 0.490 (pooled 0.486) | The highest score of the group |
| What it shows | every model sits inside the 0.460 to 0.540 no-skill band | Coverage, location and quarter alone do not predict how a single pick ends |
| Most useful by-product | overfitting gap: boosting +0.164, forest +0.102, logistic +0.074 | Shows how much each model memorises noise |

**Source:** `METRICS-SUMMARY.md` sections 3 to 6. **Note:** the value of this group is the
negative result. It tells you not to build a pick-by-pick predictor from these inputs.

### 2.6 Stricter models (`improved_models.py`)

| Best result | Number | In plain words |
|---|---|---|
| Best shot model | v2 average of both, AUC 0.668 (0.638-0.696), up from 0.622 for the old inputs | Better inputs give a real gain (+0.046, range +0.024 to +0.068) |
| What gives the gain | contest level: 0.665 falls to 0.630 without it | How closely a shot is guarded is the most useful input |
| Best pick model | shot clock plus handler quality, AUC 0.563 (0.521-0.603) | The first pick model above the no-skill band |
| Best single pattern | picks with 18-24 s left end well 62.0% of the time, with 0-6 s left only 40.6% | The shot clock matters more than the coverage |

**Source:** `ml_analysis/README.md`. **Note:** the vendor score (0.715) still leads, and the
0.563 model was tuned on the same picks, so treat it as a lead to confirm.

### 2.7 Coverage scouting (`scouting.py`, `SCOUTING.md`)

| Best result | Number | In plain words |
|---|---|---|
| Honest spreads | Huertas 0.484 raw becomes 0.205 adjusted; Perry 0.430 becomes 0.033 | After removing noise, big raw gaps shrink a lot, so the method stops you from over-reading one handler |
| Huertas | switch effect -0.070 (range -0.156 to +0.016), about 1.7 points per game against 5.8 raw | Still a lean toward switching, with a more cautious value |
| Noise on each board | shooters 41%, handlers 41%, screeners 29%, drivers 49% | How much of each raw ranking is luck |
| League view | 19 of 26 handlers have a lean, 7 have none | Gives scouts a screened list, not a verdict |

**Source:** `SCOUTING.md`.

### 2.8 What makes a shot better (`shot_quality.py`, `SHOT-QUALITY.md`)

| Best result | Number | In plain words |
|---|---|---|
| Location comes first | rim 1.188, three-pointer 1.012, two-point jumper 0.745 points per shot (1,322 shots) | Where the shot is taken matters most |
| Pressure | +0.158 for a defender 6 ft or more away (n = 282), -0.168 inside 2 ft (n = 199) | The distance of the nearest defender is the second factor |
| Best single feature | closest defender, AUC 0.572 | Better than any other single feature tested (catch-and-shoot 0.552) |
| No pass before the shot | -0.219 points per shot | Shots created without a pass are worth less |
| Check on the inputs | defender distance matches the event record on 99.5% of shots | The measurements can be relied on |

**Source:** `SHOT-QUALITY.md`. **Note:** these are associations, not causes.

### 2.9 Charts, Word report and slides

| Output | Best use |
|---|---|
| 7 charts (`make_charts.py`) | Chart 1 (points per pick by coverage) and chart 2 (usage against value) carry the whole argument |
| `WORK-REPORT.docx` (`make_work_report.py`) | The later work (ML, scouting, shot quality) in one Word file with 5 extra charts |
| `PRESENTATION.md` | 26 slides, with slides 21 to 23 for the newest results |

---

## 3. If you have one minute

1. The data reproduces every official score, so it can be used.
2. Huertas is the busiest and most efficient handler of the 26 busiest.
3. A switch is his weak spot (0.676 against 1.160 under), and the gap is three times the
   threshold set in advance.
4. After removing noise the effect is smaller, about -0.07, but still negative.
5. Shots at the rim and open shots are worth the most.
6. No simple model predicts how one pick ends, and the shot clock is the best hint.

**Data credit:** SkillCorner Open Data (Basketball), Liga ACB 2025-2026.
