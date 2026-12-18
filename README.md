# How to Stop the Best Pick-and-Roll Player in Spain

A data-driven scouting study of Marcelinho Huertas (Lenovo Tenerife), Liga ACB 2025-2026,
built on SkillCorner's open basketball tracking data.

Video (3 min): <ADD YOUTUBE LINK HERE>

## Why this problem

The pick-and-roll is the most common play in basketball, and defences choose how to guard it:
go **over** the screen, go **under** it, or **switch** defenders. The SkillCorner data labels
which choice was made on every screen. That makes a concrete coaching question answerable:
*does one star's output depend on how he is defended?*

Huertas is the natural subject. Among the 26 handlers with at least 250 direct picks, he has
the highest volume (664) and the highest efficiency (0.914 points per pick, against a peer
average of 0.715). If any single player is worth a dedicated game plan, it is him.

## What I did

1. **Explored the whole dataset first** (`analyze.py`): shot value by court zone and
   defender distance across 38,029 shots, and the quality of the tracking data. This is how
   the subject was found.
2. **Audited the data.** I rebuilt all 10 final scores from raw shot and free-throw
   events. All 10 match the official results, so the event data can be trusted.
3. **Fixed the test before looking.** The hypothesis was "his production depends on the
   coverage". The decision rule was written in advance: a best-minus-worst gap above 0.15
   points per pick counts as real.
4. **Split his picks by coverage** and compared him with the 26-handler peer group.
5. **Checked the mechanism** in the 25 frames-per-second tracking data of the one game
   where he was tracked.
6. **Stress-tested the result** with empirical-Bayes shrinkage, which removes the share of
   the gap that is just small-sample luck.
7. **Tested machine learning** (`ml_analysis/`). Shot-make models and pick-outcome models,
   with strict leave-one-game-out testing.
8. **Generalised the method** into a scouting tool (`scouting.py`) that gives every handler,
   shooter, screener and driver a noise-adjusted ranking.

## Result

![Points per pick by coverage](docs/images/01-coverage-efficiency.png)

| Coverage | Picks | Points per pick |
|---|---|---|
| Under | 119 | 1.160 |
| Over | 431 | 0.907 |
| Switch | 111 | 0.676 |

His best-to-worst gap is 0.484, about three times the 0.15 threshold, so the "coverage-proof"
hypothesis is rejected. He scores on 10.8% of his picks against a switch, against 27.1% over
and 34.5% under. The recommendation is to switch his screens and never go under. On the raw
numbers that is worth about 5.8 points a game.

**Honest caveats.** Shrinkage cuts his switch penalty from -0.238 to about -0.07 points per
pick (roughly 1.7 points a game), so treat 5.8 as an upper bound. Only 14 of the 26 handlers
are hurt by switching, so this is a finding about him, not a league rule. The speed evidence
comes from a single game and is a hint, not proof.

**Machine learning.** My best shot-make model reaches an AUC of 0.668, up from 0.622 once
contest level is added, but still below the provider's own shot-quality score (0.715). Models
of how a single pick ends stay inside the no-skill band (AUC 0.46 to 0.54). I report both
as results: the provider's score is the one to use, and coverage alone does not predict a
single pick.

## Implications and open-source potential

- **For coaches and scouts:** the method turns "how do we defend him?" into a testable,
  noise-adjusted answer. `scouting.py` applies it to every handler, shooter, screener and
  driver in the league, and ranks them with the noise removed.
- **For analysts:** the core pipeline uses only the Python standard library, so it runs
  anywhere. Change two constants (`SUBJECT`, `SUBJECT_TEAM`) in `analysis/project.py` to
  study another player.
- **For the community:** the audit, the pre-registered threshold and the shrinkage step are
  reusable for any "is this player scheme-dependent?" question. The same approach should
  carry over to other leagues if the data is published in the same format.

## Repository layout

```
analysis/     project.py (main study), analyze.py, scouting.py, shot_quality.py, reports
docs/         make_charts.py, full DOCUMENTATION.md, charts in docs/images/
ml_analysis/  optional machine-learning checks (need numpy and scikit-learn)
START-HERE.md plain-language walkthrough for non-programmers
```

## Reproduce the results

**Requirements:** Python 3.8 or newer (tested on 3.10), and git. The main analysis needs no
extra packages. The data is not included in this repository and must be downloaded once.

```
git clone https://github.com/davidgeorge1397/huertas-pick-and-roll.git
cd huertas-pick-and-roll

git lfs install
git clone https://github.com/SkillCorner/opendata-basketball.git
```

The second clone creates `opendata-basketball/` inside the project folder. The scripts look
for the data there, relative to their own location, so you can run them from any directory.
The data is MIT-licensed by SkillCorner, and its tracking files use Git LFS, so run
`git lfs install` before cloning it.

**Run the main study (about 3 to 12 seconds):**

```
python analysis/project.py
```

It prints a report of about 580 lines. A fresh run reproduces `analysis/project_report.txt`
exactly. To check this yourself:

```
python analysis/project.py > my_report.txt
fc my_report.txt analysis/project_report.txt        (Windows)
diff my_report.txt analysis/project_report.txt      (Linux, macOS)
```

**Optional extras, in a clean virtual environment:**

```
python -m venv .venv
.venv\Scripts\activate                 (Linux, macOS: source .venv/bin/activate)
pip install -r requirements.txt

python docs/make_charts.py             # redraws the 7 charts in docs/images/
python analysis/scouting.py            # league-wide scouting cards and boards
python analysis/shot_quality.py        # what makes one shot better than another
python ml_analysis/improved_models.py  # machine-learning second opinion
```

## Data credit and licence

Data: SkillCorner Open Data (Basketball), Liga ACB 2025-2026, MIT licence. Please credit
SkillCorner if you reuse it. The code, text and charts in this repository are released
under the MIT licence (see `LICENSE.md`).
