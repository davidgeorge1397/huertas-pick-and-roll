# Pick-and-Roll Coverage Study

**How to Stop the Best Pick-and-Roll Player in Spain**
Subject: Marcelinho Huertas (Lenovo Tenerife), Liga ACB 2025-2026
Data: SkillCorner Open Data (Basketball), in `../opendata-basketball/`

---

## Everything in one document

`../docs/DOCUMENTATION.md` holds the whole project in one file: all 12 sections and 7
generated charts, written in plain ASCII so it converts to PDF without errors. See
`../docs/README.md` for how to export it.

## Where to start

| File | Answers |
|---|---|
| **`GLOSSARY.md`** | What does this word mean? Start here if any term below is unfamiliar. Every basketball, statistics, data and technical term in the project, explained from scratch. |
| **`GUIDE.md`** | How do I run this? Step by step, no technical background needed. |
| **`WHERE-THINGS-ARE.md`** | What is stored where, and why? A map of the folders. |
| **`HOW-IT-WORKS.md`** | How was the data processed and what was done? Includes the decisions made and the mistakes found and fixed. |
| **`ANALYSIS-SYSTEM.md`** | What system was built on the data, and why is `ml_analysis\` separate? The three data layers, the four stages, and what each script reads and computes. |
| **`SCOUTING.md`** | How does each player perform and how should he be defended? Scouting cards for the 26 busiest pick-and-roll handlers, and league boards for shooters, handlers, screeners and drivers (`scouting.py`). |
| **`SHOT-QUALITY.md`** | What makes one shot better than another? Location, defender distance, movement, spacing and context, from `shot_quality.py`. |
| **`../docs/CODE-EXPLAINED.md`** | I tried to read the code and got lost. Every snippet of `project.py` in plain English, starting from what a variable is. |

### Terms you need for this page

Full definitions are in `GLOSSARY.md`.

- **Pick** (also called a **screen**): a teammate stands in the path of the defender guarding
  the ball, and the defender runs into him and loses a step. It is the most common play in
  basketball and the subject of this project.
- **Ball handler** (or **handler**): the player with the ball, who uses the screen. Here:
  Marcelinho Huertas.
- **Direct pick**: the data provider's own flag. The screen ended with a shot, an assist
  chance or a foul by the handler or the screener right after it. That is about half of all
  screen events. The season tables count only direct picks, so this project does too.
- **Coverage**: the defence's choice of how to deal with the screen. There are five: **over**
  (chase him over the top), **under** (cut behind the screen), **switch** (the two defenders
  trade who they guard), **ice** (refuse the screen and force him sideways) and **blitz**
  (both defenders attack the ball). The dataset labels every screen with which one was
  played, and that is what makes this project possible.
- **PPP, points per pick**: the central number. Each time the handler uses a screen, how
  many points does his team score on average? It counts his shot, his pass that leads to
  someone else scoring, and turnovers that produce nothing. For scale: **0.715** is average
  for a busy handler, **0.914** was Huertas's season figure (best of the 26 busy handlers),
  and **0.676** is what he drops to against a switch.
- **Peer group**: the 26 handlers in the league with 250 or more direct picks. It lets
  Huertas be judged against comparable players.
- **H1 / H0**: the two competing claims, written down before looking at the answer. **H1**:
  his production depends on the coverage. **H0** (the boring default): it doesn't, and he is
  coverage-proof. "H0 rejected" means the data fits that explanation badly enough that we
  stop believing it.
- **Spread**: best value minus worst. His spread across coverages is 1.160 - 0.676 =
  **0.484 PPP**.
- **Threshold**: the line, fixed in advance at 0.150 PPP, above which the effect counts as
  real. Fixing it beforehand stops you picking whichever number looks best afterwards.
- **Sigma / standard deviation**: how spread out a group of numbers is. "1.75 standard
  deviations below the peer mean" means Huertas is unusually far below the group average
  (second lowest of 26). Part of that distance is sampling noise (see the caveat below), so
  read it as "probably unusual" and not as proof.
- **25 fps tracking**: the raw position data. Where all ten players were standing, recorded
  25 times a second and taken from TV footage by computer vision.

## The main files

| File | What it is |
|---|---|
| **`REPORT.md`** | The report: objective, hypothesis, data quality, analysis, charts, conclusions and recommendations. |
| **`PITCH.md`** | A timed 90-second script to record as video or audio, with delivery notes and likely questions. |
| `project.py` | The analysis code. Pure Python standard library, no pandas needed. |
| `project_report.txt` | The saved console output of the analysis (the reference copy). |

### Supporting files

| File | What it is |
|---|---|
| `analyze.py` / `report.txt` | The earlier exploratory pass over the whole dataset, which is how the subject was found. |
| `scouting.py` / `SCOUTING.md` | The same method applied to every player: handler scouting cards, a one-page scouting sheet and four noise-adjusted role boards. Run `python analysis/scouting.py`. |
| `shot_quality.py` / `SHOT-QUALITY.md` | What separates good shots from bad ones in the 10 tracked games. Run `python analysis/shot_quality.py`. |
| `ANALYSIS.md` | League-wide findings from the first pass: shot economics, contest effects, shot-quality calibration and tracking quality. |

---

## Running it

```
python analysis/project.py
```

It takes about 3 to 12 seconds on a typical laptop, mostly spent reading one 32 MB gzipped
tracking file (154,021 frames). To keep your own copy of the output, write it to a new file
name. The redirect `>` replaces its target without asking:

```
python analysis/project.py > my_report.txt
```

`project_report.txt` is the reference copy the documents quote. Only overwrite it on
purpose, after reviewing a changed report.

---

## The result in one table

Huertas leads Liga ACB in pick-and-roll **volume** (664 direct picks) and **efficiency**
(0.914 points per pick, first of 26 high-volume handlers). Split by how the defence guards
the screen, that average falls apart:

| Coverage | Picks | Points per pick | |
|---|---|---|---|
| Under | 119 | **1.160** | best handler-coverage pair in the 26-handler sample |
| Over | 431 | 0.907 | very good |
| Switch | 111 | **0.676** | below the 0.715 peer average |

The spread is **0.484 PPP**, 3.2 times the 0.150 threshold set before the analysis began.
The recommendation is to switch every screen and never go under. That is worth about 5.8
points a game, in a dataset where half the games were decided by five points or fewer.

The caveat that runs through the whole report: this is **specific to him**. League-wide the
switch penalty is only -0.024 PPP, and only 14 of 26 handlers are hurt by it at all. The
other 12 are flat or do better against it. Huertas is the second most affected of 26 (-0.238,
1.75 standard deviations below the peer mean), which is what makes it a scouting edge.

A second caveat, added after checking the arithmetic. At these sample sizes, one handler's
switch delta has a standard error of 0.08 to 0.16 PPP (typically 0.11), about the size of
the 0.12 spread across handlers. So part of the spread is luck, and 1.75 overstates how
unusual he is. An empirical-Bayes shrinkage estimate (`../ml_analysis/ml_project.py`,
Model 2) pulls his -0.238 to about -0.07 (range -0.16 to -0.02, depending on the noise
assumed). The direction survives and the size is probably well below the raw figure, so read
-0.238 as an upper estimate.

---

## How project.py is organised

It follows five steps in order:

1. **`step1_objective()`**: subject selection, question, H1/H0 and the decision rule fixed in
   advance.
2. **`step2_data_audit()`**: source inventory, four quality checks (duplicate ids,
   traded-player rows, grain uniqueness, coverage-split integrity), and a ground-truth check
   that rebuilds all 10 final scores from raw events (10/10 exact).
3. **`step3a` to `step3d`**: league context, the hypothesis test, a peer-group check against
   false positives, the possible mechanism, and a check against the raw 25 fps tracking data.
4. **`step4_visuals()`**: coverage bar chart, usage-against-vulnerability scatter, shot map.
5. **`step5_conclusions()`**: verdict, scouting report, expected value in points per game,
   the opponent's counter, recruitment relevance, limitations and next steps.

**Data credit:** SkillCorner Open Data (Basketball), Liga ACB 2025-2026.
