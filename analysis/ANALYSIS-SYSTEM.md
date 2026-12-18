# How the Analysis Is Built

This page explains what the `analysis\` folder does with the data in
`opendata-basketball\`, and why `ml_analysis\` is a separate folder.

I checked it by reading the dataset and the code of both analysis scripts and running
both again. Both runs reproduced their saved outputs exactly (`analysis\report.txt`,
216 lines, and `analysis\project_report.txt`, 582 lines).

If a term is unfamiliar (pick, coverage, PPP, direct pick, H0 and so on), look it up in
`GLOSSARY.md`.

---

## 1. What this page covers

- What the data is.
- What was built on top of it.
- What each part reads, computes and prints.
- Where `ml_analysis\` fits.

---

## 2. The raw material: three layers of data

`opendata-basketball\` is SkillCorner's public dataset for the Spanish Liga ACB, season
2025-2026. It is read-only, and no script in this project writes to it. It comes in
three layers, from wide and shallow to narrow and deep:

| Layer | Files | Coverage | Size and shape (checked) | What it is good for |
|---|---|---|---|---|
| 1. Season aggregates | `data\aggregates\acb_shotsaggregates_20252026.csv`, `..._picks...csv`, `..._drives...csv` | 293 of 327 games | shots 326 rows x 308 cols, picks 319 x 684, drives 301 x 71 (row counts include the "total" rows of traded players) | Season-long statistics per player. This is the sample size you need to trust a number. |
| 2. Dynamic Events | `data\matches\<gameId>\<gameId>_dynamic_events.json` (and `_game_data.json` rosters) | 10 games | 20 event families per game: chances, possessions, shots, picks, drives, passes, touches, dribbles, free throws, fouls, rebounds, turnovers, timeouts, isolations, handoffs, posts, off-ball screens, closeouts, chance_players, matchups | Event-by-event detail: who, what, outcome, defender distance, coverage type. |
| 3. Tracking | `data\matches\<gameId>\<gameId>_tracking_data.jsonl.gz` | 10 games | One JSON line per video frame, 25 frames per second, roughly 120,000-175,000 frames per game | Physical evidence: positions, speed, distance and detection quality. |

There are also two small helper files: `data\matches.json` (official final scores) and
`data\player_id_aliases.csv` (9 players who carry two ids).

The idea behind the whole system is to use each layer for what it is good at. Layer 1
gives the statistics, with enough volume to be meaningful. Layer 2 checks them against
the real scores and explains the mechanism. Layer 3 adds physical evidence and measures
how far the positions can be trusted.

---

## 3. The system in one picture

```
                 opendata-basketball\data   (read-only)
                 |            |             |
          aggregates     dynamic events   tracking (.jsonl.gz, streamed)
                 \            |             /
                  v           v            v
   STAGE 1  analysis\analyze.py   "What is in here, and can I trust it?"
            (exploratory scan of the whole league; no hypothesis)
                              |
                              |  found: the picks table records HOW the
                              |  defence played every screen (coverage)
                              v
   STAGE 2  analysis\project.py   "Can you stop the league's best
            (hypothesis test on    pick-and-roll player by changing
             one player)           how you defend the screen?"
                              |
             +----------------+-----------------+
             v                                  v
   STAGE 3  docs\make_charts.py          STAGE 4  ml_analysis\*.py
            imports project.py,                   independent "second opinion":
            draws 7 PNG charts                    machine-learning models that try
            (needs matplotlib)                    to confirm or break the finding
                                                  (needs numpy + scikit-learn)
```

Stages 1 and 2 (the `analysis\` folder) are the core. They use only the Python standard
library, with no pandas, no numpy and no pip install. They only print and never write a
file, so you can reproduce everything they show by running them again.

---

## 4. Stage 1: `analysis\analyze.py`, the exploratory scan

I wrote this to find out what the data contains and whether it can be trusted, before
choosing any question. It has three independent sections, one per data layer.

| Section | Reads | What it computes |
|---|---|---|
| `section_shots` | The shots aggregate CSV (321 real player-team rows after dropping 5 "total" rows) | League shot economics by court zone and contest level in points per shot (PPS). The best scorers (150+ attempts). Shot creators against shot takers (off-dribble against catch-and-shoot). |
| `section_events` | All 10 `dynamic_events.json` files, plus `game_data.json` and `matches.json` | It rebuilds every final score from made shots and made free throws (10 of 10 match the official result). Chances against possessions. FG% and PPS by defender distance. A calibration test of the vendor's `shotQuality` score in deciles. Shot types. Pick-and-roll by coverage, location and outcome (direct picks only). How drives end. |
| `section_tracking` | One tracking file (game 114086, 124,796 frames), streamed line by line | The share of positions directly detected against guessed (80.7%). Position error by source (0.84 ft seen, 4.36 ft guessed). Speed and ball-height distributions. Distance covered per player, with a 2 ft-per-frame glitch filter. |

**Output:** about 216 lines of text. The saved copy is `report.txt`, and it is written
up in `ANALYSIS.md`.

**What it led to:** the picks table labels every screen with the defensive coverage
(over, under, switch, ice, blitz). That detail is rare, and it made a focused question
possible.

---

## 5. Stage 2: `analysis\project.py`, the hypothesis-driven analysis

**Question:** Marcelinho Huertas (Lenovo Tenerife) has the most direct picks in the
league (664) and the best points per pick (0.914, 1st of the 26 handlers with 250+
picks). Does his output depend on how the defence plays the screen?

The structure is fixed in advance. `main()` calls eight step functions in order:

| Step | Function | What it does | Main data used |
|---|---|---|---|
| 1 | `step1_objective` | States the subject, the question, H1/H0 and the decision rule before any result. Reject H0 if the spread between best and worst coverage is more than 0.15 PPP. | Picks CSV (to quote real numbers) |
| 2 | `step2_data_audit` | Inventory of sources and 4 quality checks (duplicate ids, "total" rows, row uniqueness, coverage columns adding up to the total: 22,085 vs 22,083). It rebuilds all 10 final scores from raw events (10/10 exact). | All three CSVs, aliases, 10 event files, `matches.json` |
| 3A | `step3a_context` | Builds the peer group (26 handlers, 250+ direct picks) and ranks him (1st in volume and efficiency). The peer average is 0.715 PPP. | Picks CSV |
| 3B | `step3b_coverage` | The main test. PPP per coverage (coverages under 20 picks are left out): under 1.160, over 0.907, switch 0.676. The spread of 0.484 is 3.2 times the threshold, so H0 is rejected. It cross-checks against all 26 peers. The league-wide switch effect is only -0.024, and he is second most affected (-0.238, z = -1.75), with an explicit noise warning. | Picks CSV |
| 3C | `step3c_mechanism` | Why it happens: shot, pass and turnover rates, 2pt against 3pt profile, passing quality and screen location per coverage, plus Wilson 95% intervals on score rates. | His picks CSV row |
| 3D | `step3d_tracking` | Checks against raw data. It lists his picks and shots in the tracked game he played (184439) and the defender distance on his shots. Then it streams that game's 154,021 frames to measure his speed and distance and to rank his speed against the other players. | Events and tracking of game 184439 |
| 4 | `step4_visuals` | ASCII charts: PPP-by-coverage bars, a usage-against-vulnerability scatter and a half-court shot chart. | Results of earlier steps |
| 5 | `step5_conclusions` | Verdict, mechanism, scouting report ("switch every screen, never go under"), expected value (about 5.8 points per game, best read as an upper bound), counter-strategy, recruitment notes, limitations and next steps. | Earlier results and `matches.json` |

**Output:** 582 lines of text. The saved copy is `project_report.txt`. It is written up
in `REPORT.md` (full report) and `PITCH.md` (90-second version).

**Safeguards** (the constants at the top of `project.py`):

- "Total" rows of traded players are always dropped, so nobody is counted twice.
- It uses points per pick and not raw FG%, so twos, threes, assists and turnovers are
  all counted.
- Minimum samples: 250 picks for a peer, 20 picks for a coverage split and 30 for the
  peer cross-check.
- The decision threshold (0.15 PPP) is fixed before the result is seen.
- Final scores are rebuilt from shots and free throws, as the dataset's
  `KNOWN_ISSUES.md` advises, instead of trusting the pre-computed points field.
- Tracking speeds use directly detected positions only. Jumps of 2 ft or more in one
  frame are treated as glitches.
- You can change the subject with `SUBJECT` / `SUBJECT_TEAM`. All numbers recompute,
  and a notice warns that the wording in steps 4 and 5 was written for Huertas.

### 5.1 Is this a sports analytics analysis?

Yes. The main analysis starts from a coaching question and ends with decisions a staff
can act on. The statistics and code are tools, not the goal. Machine learning is only
an optional check (section 6).

| Sports analytics element | Where it appears |
|---|---|
| A basketball question: how do you defend the league's best pick-and-roll handler? | `project.py` step 1, `REPORT.md` section 1 |
| Basketball metrics: points per pick (PPP) and points per shot (PPS) instead of raw FG%, so twos, threes, assists and turnovers are all counted | Steps 3A-3C, `ANALYSIS.md` |
| Tactical context: the five defensive coverages (over, under, switch, ice, blitz), screen location, shot zones, contest level and defender distance | Steps 3B-3C, `analyze.py` |
| Peer benchmarking: he is judged against the 26 busiest handlers, not in a vacuum | Step 3A, 3B.4 |
| Physical data: speed and distance from 25 fps tracking | Step 3D |
| Scouting report: "switch every screen, never go under, deny the middle" | `REPORT.md` 5.1 |
| Game impact in points: about 5.8 points per game on his picks (upper bound), set against games often decided by 5 points or fewer | `REPORT.md` 5.2 |
| The other side's view: how his own team (Tenerife) should counter it | `REPORT.md` 5.3 |
| Recruitment: player profile, physical risk, and "PPP spread across coverages" as a scouting metric you can reuse | `REPORT.md` 5.4 |
| Limits: offence-only data, small samples, coverage labels made by a model, and an effect specific to this player | `REPORT.md` 5.5 |

The league-wide first pass (`analyze.py` and `ANALYSIS.md`) is also sports analytics.
It covers the shot value of each court zone (rim and corner three best, mid-range
worst), how much a contest costs, whether the vendor's shot-quality score can be
trusted, and how drives end (often in a pass, not a shot).

### 5.2 Stage 2b: `analysis\scouting.py`, scouting every player

`project.py` answers the question for one player. `scouting.py` applies the same method
to everyone the season tables can judge, in scouting language (full guide:
`SCOUTING.md`):

| Part | Content |
|---|---|
| Handler cards | One card for each of the 26 handlers with 250+ direct picks: volume, points per pick, how picks end, how opponents defend him and what each coverage costs, screen location, shooting, drives, and a "defend with / avoid" call |
| Scouting sheet | The 26 on one page, sorted by the noise-adjusted coverage spread |
| Role boards | Shooters (150+ FGA, n=108), handlers (100+ picks, n=81), screeners (150+ picks, n=55), drivers (100+ drives, n=69) |
| `--player` lookup | One player's rank in every role, plus his card if he has one |

It differs from `project.py` in a few ways. Every effect and ranking is noise-adjusted
with empirical-Bayes shrinkage (the method of `ml_project.py` Model 2). People listed
under two ids are merged. Shooting is ranked by field-goal points per attempt, because
the vendor's `points_per_shot` includes free throws. Huertas's card reproduces the
report's numbers exactly and shows the shrunk switch effect of -0.070 ("a lean"). Of
the 26 handlers, none has a clear best coverage, 19 have a lean (switch for 18) and 7
have none. It needs only Python 3 and it only prints.

---

## 6. Why `ml_analysis\` is a separate folder

`ml_analysis\` is not part of the main analysis. It is a companion that tests the main
result with machine learning. I kept it apart for three reasons:

1. **Dependencies.** It needs `numpy` and `scikit-learn`. Keeping it separate lets
   `analysis\` stay standard-library-only and run on a machine with just Python.
2. **A different job.** `analysis\` produces the finding. `ml_analysis\` challenges it.
   Each script either supports it, qualifies it, or adds nothing. It never replaces the
   report.
3. **A different unit of data.** `project.py` works mainly from the season aggregates
   (293 games). Most ML scripts work from 823 individual direct picks in the 10 tracked
   games (built once in `ml_common.py`), plus 1,433 shots for the shot model.

Here is what it found (details in `ml_analysis\README.md`). I re-ran all five scripts
when I wrote this page, and they exited with code 0 and gave the same numbers as that
README.

| Script | Question | Result |
|---|---|---|
| `ml_project.py` Model 1 | Can a home-made shot model beat the vendor's `shotQuality`? | No. Vendor AUC 0.696 against 0.641 (logistic regression) and 0.582 (gradient boosting). |
| `ml_project.py` Model 2 | How much of his -0.238 switch penalty is noise? | Empirical-Bayes shrinkage pulls it to about -0.07 (range -0.156 to -0.024 depending on the noise assumption). The direction holds, and the size is probably overstated. |
| `pick_outcome_model.py`, `model_comparison.py`, `metrics_report.py`, `neural_network_test.py` | Can coverage, screen location and quarter predict whether a pick ends well? | No detectable skill (all AUCs about 0.46-0.49, inside the no-skill band). They neither confirm nor contradict the switch finding. |

The main effect on the project is the caveat in `README.md` and `REPORT.md` that the
raw -0.238 should be read as an upper estimate.

### 6.1 Do the ML models fit the data well?

The shot model fits moderately. The pick models don't fit at all.

To read the numbers: an AUC of 0.5 is a coin flip and 1.0 is perfect. With only 823
picks, a model that has learned nothing still lands anywhere between 0.46 and 0.54 by
luck (the "no-skill band"). All scores below are on data the model did not train on.

| Model | Data | Score on unseen data | Verdict |
|---|---|---|---|
| Logistic regression, shot made or missed | 1,433 shots (430 held out) | AUC 0.641, Brier 0.225 (always guessing the average scores 0.243) | Moderate fit. It is clearly above chance, and it learns that longer shots go in less often and that a defender further away helps. |
| Gradient boosting, shot made or missed | Same | AUC 0.582, Brier 0.243 | Weak. It ranks shots a little, but its probabilities are no better than always guessing the average. |
| Vendor `shotQuality` (benchmark, not ours) | Same | AUC 0.696, Brier 0.213 | Best of the three. Our models don't beat it. |
| Random forest, pick outcome | 823 picks, 5-fold CV | AUC 0.490 | No fit. It is inside the no-skill band. |
| Logistic regression / gradient boosting, pick outcome | Same | AUC 0.465 / 0.465 | No fit. |
| Neural nets 1x8 / 16x8, pick outcome | Same | AUC 0.463 / 0.468 | No fit. |

Two more signs that the pick models don't fit:

- **Accuracy below the trivial baseline.** Always guessing "positive" is right 54.6% of
  the time, and the models score 48.2% to 49.9%.
- **They overfit.** Each model scores higher on the picks it trained on than on new
  ones (for example, gradient boosting 0.630 against 0.465). It has memorised noise and
  not learned a rule.

The pick models fail because they only see the coverage type, the screen location and
the quarter (15 yes/no columns). Those don't decide whether a pick ends well. Shooting
skill, spacing and the players involved do, and none of that is in the input. The code
isn't at fault. The same pipeline gives a real signal on shots, where the inputs
(distance, defender distance) do drive the result.

### 6.2 Making the models better (`ml_analysis\improved_models.py`)

A follow-up script rebuilds both models with richer inputs that don't reveal the result
(contest level, shot context, shot clock, and each player's season quality computed
without the 10 tracked games). It also grades them more strictly with leave-one-game-out
testing, so every play is predicted by a model that never saw that game.

| Model | Before (old inputs, same strict test) | After | Benchmark |
|---|---|---|---|
| Shot made or missed | AUC 0.622, Brier 0.231 | AUC 0.668, Brier 0.218 (gain +0.046, range +0.024 to +0.068) | Vendor 0.715, Brier 0.207 |
| Pick ends well | AUC 0.450 (below chance) | 0.514 with all new inputs (inside the no-skill band); 0.563 with shot clock and handler quality (above the band, but I chose the inputs after looking, so it is a lead) | No-skill band 0.46-0.54 |

The shot model is now clearly better but still behind the vendor's score, and most of
the gain comes from the contest level. The pick model finds a weak real signal. It
comes from the shot clock (62% of picks with 18+ seconds left end well, against 41%
with under 6), not from the defensive coverage. Single picks stay mostly unpredictable,
and more tracked games would help most. The full numbers are in
`ml_analysis\README.md`.

**What this means for the main finding.** Nothing breaks. `project.py` doesn't use any
of these models. Its result comes from season totals (111 picks by Huertas against a
switch alone). The pick models neither confirm nor contradict it. The one ML piece that
matters, the empirical-Bayes shrinkage, is a statistical correction and not a
prediction model. It says the true size of the effect is probably about -0.07, not
-0.238.

---

## 7. How the pieces relate

| Folder / file | Role | Needs | Writes files? |
|---|---|---|---|
| `opendata-basketball\` | The data (third-party) | - | Never modified |
| `analysis\analyze.py` | Stage 1: explore and validate all three layers | Python 3 only | No (prints only) |
| `analysis\project.py` | Stage 2: the hypothesis test and scouting report | Python 3 only | No (prints only) |
| `analysis\scouting.py` | Stage 2b: scouting cards and role boards for every player | Python 3 only | No (prints only) |
| `analysis\*.md`, `RUN_FLOW.txt` | The explanations of the above, ordinary documents | - | - |
| `analysis\*.txt` | Saved reference outputs of the two scripts | - | Only if you redirect into them |
| `docs\make_charts.py` | Stage 3: PNG charts from `project.py`'s own numbers | matplotlib | Yes, `docs\images\` (or `--out`) |
| `ml_analysis\` | Stage 4: machine-learning second opinion (`improved_models.py` has the stronger models of section 6.2) | numpy, scikit-learn | No (prints only) |

---

## 8. How to reproduce this

```
cd c:\Integration\data_analyze_b
python analysis\analyze.py > my_analyze_report.txt
python analysis\project.py > my_report.txt
python analysis\scouting.py > my_scouting.txt
```

Use new file names. The `>` overwrites its target, and `report.txt` and
`project_report.txt` are the reference copies. Each run takes about 3 to 12 seconds. A fresh
run should match the reference copies line for line (I checked this when I wrote this
page).
