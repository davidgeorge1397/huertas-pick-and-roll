# Where Everything Is

A map of what is stored where, and why.

If a term is unfamiliar, `GLOSSARY.md` explains all of them. The ones this page needs are
below.

---

## Terms on this page

**File types**

- **CSV**: a plain-text spreadsheet file, the kind Excel opens. Used for the season totals.
- **JSON**: a plain-text format for structured, labelled data. Used for the per-game event
  files.
- **JSONL**: "JSON Lines", one complete JSON record per line. Good for huge files, because
  you can read and discard one line at a time.
- **`.gz` / gzip**: a compression format. The position files are JSONL compressed with gzip,
  which is why one game is 30-44 MB on disk but about 150 to 215 MB unpacked.
- **`.md` / Markdown**: a plain-text document format with simple headings and tables. All
  the write-ups here are Markdown.
- **`.py`**: a Python script, a file of code you can run.
- **`.txt`**: a plain text file. Used here for the saved output of a run.

**What the data contains**

- **Aggregates**: season totals already added up, one row per player per team, as CSV. The
  picks file has around 700 columns because it splits everything by coverage, location and
  outcome.
- **Dynamic Events**: the per-game event layer: 20 lists (shots, picks, drives, free throws,
  possessions, chances...) describing everything that happened in a game.
- **Tracking data**: the positions of all ten players and the ball, recorded 25 times a
  second and worked out from TV footage by software.
- **Frame**: one snapshot of where everyone was standing. Roughly 120,000 to 175,000 per
  game.
- **Broadcast tracking**: the technique behind all of this: taking positions from ordinary TV
  footage with computer vision and no sensors in the arena.
- **`player_id_aliases.csv`**: nine players were given two ID numbers by mistake (18 rows in
  the file). It links the duplicates so they aren't counted as two people.
- **`KNOWN_ISSUES.md`**: a file the dataset's publisher ships listing the flaws in their own
  data. Worth reading before trusting anything.

**Basketball words in file and column names**

- **Pick** / **screen**: the same thing. A teammate stands in the defender's path so the ball
  handler gets a moment free. The `picks` files are about these.
- **Handler**: the player with the ball, who uses the screen.
- **Coverage**: the defence's choice of how to handle the screen (over, under, switch, ice,
  blitz). Most of the 700 columns in the picks file are "this statistic, split by coverage".
- **Drive**: attacking the basket off the dribble.
- **Shots / free throws**: shots from the floor, and the uncontested shots awarded after a
  foul.

**Technical words**

- **Read-only**: the scripts only read the dataset. They never change or delete any of it, so
  the data folder could be replaced wholesale without affecting the code.
- **Script**: a file of code you run. The two main ones are `project.py` (the main report)
  and `analyze.py` (the earlier exploratory pass). The others are optional and listed below.
- **Redirect (`>`)**: sends the text output into a file instead of the screen. It is how the
  `.txt` output files were made.

---

## The big picture

There is one folder of data that I only read, and three folders of my own work:

```
c:\Integration\data_analyze_b\
|
+-- opendata-basketball\   <-- THE DATA (someone else made this; I only read it)
|
+-- analysis\              <-- THE MAIN WORK (the scripts and the write-ups)
+-- docs\                  <-- picture charts, one combined document, code explained
+-- ml_analysis\           <-- an optional machine-learning "second opinion"
|
+-- START-HERE.md          <-- the first page to read
+-- fix_header.py          <-- a small repair/diagnosis tool for project.py
```

I never touched the data folder. Everything I produced went into the other folders. If you
deleted them, the data would be untouched and you could start over.

---

## Part 1: The data (`opendata-basketball\`)

A free public dataset from a company called **SkillCorner**. Their software works out where
every player was standing, several times a second, from TV broadcasts of basketball games.
No sensors in the arena.

It covers the **Spanish top league (Liga ACB), 2025-2026 season**.

```
opendata-basketball\
+-- README.md            what the dataset is
+-- data\                the actual numbers
|   +-- matches.json         list of the 10 detailed games
|   +-- player_id_aliases.csv nine players have two ID numbers; this links them
|   +-- aggregates\          SEASON TOTALS  (see below)
|   +-- matches\             DETAILED GAMES (see below)
+-- docs\                the instruction manual
```

### `data\aggregates\`: the season summary

Three spreadsheets. Each row is one player's whole season. A player who was traded gets one
row per club plus a "total" row, which the scripts always skip.

| File | What's in it |
|---|---|
| `acb_shotsaggregates_20252026.csv` | every player's shooting, broken down many ways |
| `acb_picksaggregates_20252026.csv` | every player's screen plays. This is the one I mainly used |
| `acb_drivesaggregates_20252026.csv` | every player's drives to the basket |

These files are small (under 1 MB each) but very wide. The screens file has roughly 700
columns. That's because it doesn't just say "he scored 300 points". It says how many he
scored on screens when the defence switched, when they went under, when they went over, and
so on. That detail is what made my question answerable.

They cover **293 of the season's 327 games**, nearly the whole season.

### `data\matches\`: the ten detailed games

Ten folders, named after each game's ID number:

```
matches\
+-- 114086\   +-- 114234\   +-- 179612\   +-- 188630\
+-- 114099\   +-- 114243\   +-- 184439\   +-- 191313\
+-- 114169\   +-- 178442\
```

Each folder holds three files. Taking game `184439` (Real Madrid vs Tenerife) as the example:

| File | Size | What it is |
|---|---|---|
| `184439_game_data.json` | tiny | who played, which team, shirt numbers, the date |
| `184439_dynamic_events.json` | 3 MB | everything that happened, about 7,100 events |
| `184439_tracking_data.jsonl.gz` | 32 MB | where all ten players were standing, 25 times a second |

The `.gz` means it's compressed, like a zip file. Inside are 154,021 lines, one per
snapshot, about 160 MB uncompressed. That is why `project.py` takes several seconds and not
a blink: it has to unpack and read every line. The whole run takes about 3 to 12 seconds
on a typical laptop.

Why only 10 games in this much detail? Because the detail is enormous. Ten games is already
about 375 MB. The season summary covers 293 games with less detail per game. I used both:
the summary for the statistics, and the ten detailed games to check that the summary was
telling the truth.

### `docs\` (inside the data folder): the manual

Written by SkillCorner. I read it before writing any code.

| File | Why it matters |
|---|---|
| `PRIMER.md` | how to read the coordinates, the clocks and the units |
| `KNOWN_ISSUES.md` | the data's own list of its flaws |
| `aggregates_columns.md` | what each of the roughly 700 columns means |
| `data_dictionary\` | 23 files: one per event type (20), plus `game_data`, `tracking_data` and an index |

`KNOWN_ISSUES.md` is the one to read first. It says which numbers not to trust. For example,
one points field is unreliable and you should add up the shots yourself. I followed that,
and it's why my score check came out exact.

---

## Part 2: The main work (`analysis\`)

22 files: twelve to read, four scripts and six saved outputs.

```
analysis\
|
+-- [ READ THESE ]
|   +-- README.md              start here, a one-page overview
|   +-- REPORT.md              the report: the findings written up
|   +-- PITCH.md               a 90-second script for presenting it out loud
|   +-- GUIDE.md               how to run the script (for non-technical readers)
|   +-- GLOSSARY.md            every term used anywhere, explained from scratch
|   +-- WHERE-THINGS-ARE.md    this file
|   +-- HOW-IT-WORKS.md        how the data was processed, step by step
|   +-- ANALYSIS.md            the broader league-wide findings from the first pass
|   +-- ANALYSIS-SYSTEM.md     what system was built on the data, and why ml_analysis is separate
|   +-- SCOUTING.md            how to read the player scouting cards and role boards
|   +-- SHOT-QUALITY.md        what makes one shot better than another
|   +-- RUN_FLOW.txt           what the computer does, in order, when you run project.py
|
+-- [ THE CODE ]
|   +-- project.py             the main analysis  <-- the important one
|   +-- analyze.py             an earlier, broader exploration
|   +-- scouting.py            the same method applied to every player (scouting cards, boards)
|   +-- shot_quality.py        shot quality: location, defence, movement, spacing, context
|
+-- [ SAVED OUTPUT: what the scripts printed ]
    +-- project_report.txt     the reference copy of project.py's output
    +-- report.txt             the reference copy of analyze.py's output
    +-- run_output.txt, run_demo_output.txt, project_report_check.txt,
        analyze_output_check.txt
                               extra copies saved while checking that a re-run gives
                               the same text (the first three match project_report.txt,
                               the last matches report.txt)
```

### Why there are four scripts

This reflects how the work happened and not how it is usually presented.

**`analyze.py` came first.** I didn't know anything about this data, so I wrote something
that looked around: how many games, how accurate the positions are, which shots are worth
the most, whether the data can be trusted at all. It answered "what do I have here?"

**`project.py` came second.** The exploration showed that the screens file records how the
defence played each screen. That is unusual and valuable. So I searched all 314 player-team
rows of the screens table for someone whose performance might depend on it, found Huertas,
and wrote a focused script to test it.

I kept both, because the first is the record of how the subject was found. Picking a player
and then justifying him would be backwards, and this shows the order was the right way round.

**`scouting.py` came third.** Once the method worked for one player, I applied it to
everyone: a scouting card for each of the 26 busiest pick-and-roll handlers, and league
boards for shooters, handlers, screeners and drivers, with noise-adjusted rankings. It
imports the loaders and thresholds from `project.py`, so the numbers always agree. See
`SCOUTING.md`.

**`shot_quality.py` came last.** It asks a separate question: what makes one shot better
than another. It uses the tracking frames and the event data of the ten detailed games and
reuses the loaders from `project.py`. See `SHOT-QUALITY.md`.

### What each reading file is for

| File | Read it when you want... | Length |
|---|---|---|
| `README.md` | the 30-second version | 1-2 pages |
| `REPORT.md` | the full findings, tables, conclusions and caveats | about 10 pages |
| `PITCH.md` | to present this to a room in 90 seconds | 2 pages |
| `GUIDE.md` | to run it yourself, explained simply | 3 pages |
| `GLOSSARY.md` | to look up any word you don't know | about 8 pages |
| `WHERE-THINGS-ARE.md` | to know what's stored where (this file) | 4 pages |
| `HOW-IT-WORKS.md` | to understand how the numbers were produced | 5 pages |
| `ANALYSIS.md` | the league-wide findings from the first pass | about 6 pages |
| `ANALYSIS-SYSTEM.md` | how the data layers, scripts and the ML folder fit together | 4 pages |
| `SCOUTING.md` | to read the player scouting cards and role boards | 4 pages |
| `SHOT-QUALITY.md` | what separates good shots from bad ones | 4 pages |
| `RUN_FLOW.txt` | the order in which the script does things | 6 pages |

---

## Part 3: Charts, the combined document and the code walk-through (`docs\`)

```
docs\
+-- DOCUMENTATION.md     the whole project in ONE document, with 7 charts embedded
+-- CODE-EXPLAINED.md    project.py explained in plain English, for non-programmers
+-- SCRIPTS-OVERVIEW.md  what every script in the project does and how to run it
+-- BEST-RESULTS.md      the best result of each analysis and script
+-- CHANGES.md           what was revised in this version, and why
+-- PRESENTATION.md      slide-by-slide script for presenting the analysis
+-- README.md            how to turn DOCUMENTATION.md into a PDF
+-- make_charts.py       draws the 7 charts (needs matplotlib)
+-- make_work_report.py  builds WORK-REPORT.docx, a Word summary of the later work
+-- WORK-REPORT.docx     the Word report written by make_work_report.py
+-- check_doc.py         checks DOCUMENTATION.md is safe to convert to PDF
+-- images\              the 7 chart PNG files (and work-report\ with 5 more)
```

`make_charts.py` is the one script that writes files. By default it saves the seven pictures
into `docs\images\` and replaces the ones already there. Use `--out SOME_FOLDER` to send them
somewhere else.

---

## Part 4: The machine-learning second opinion (`ml_analysis\`)

An optional extra. It asks the same question a different way, with machine-learning models,
and finds that the models learn little from the pick data (the headline scores sit inside
the "no better than guessing" band). It needs two extra packages (numpy and scikit-learn).
Nothing in `analysis\` does.

```
ml_analysis\
+-- START-HERE.md          beginner's guide to this folder
+-- README.md              overview and results
+-- METRICS-SUMMARY.md     the numbers, in tables
+-- METRICS-GLOSSARY.md    every metric explained from scratch
+-- CODE-EXPLAINED.md      the scripts explained in plain English
+-- SESSION-LOG.md         the history of how this folder was built and revised
+-- ml_common.py           code shared by all the scripts below
+-- ml_project.py          the main script (shot model and "switch" shrinkage estimate)
+-- pick_outcome_model.py  predicts whether a pick works out
+-- model_comparison.py    compares several model types
+-- metrics_report.py      a long list of scores for each model
+-- neural_network_test.py a small neural network, for completeness
+-- improved_models.py     stronger shot and pick models (richer inputs, leave-one-game-out test)
```

---

## Which files change

Useful to know before you start poking at things.

| | Changes when you run the scripts? |
|---|---|
| `opendata-basketball\` (all of it) | Never. Read-only. |
| `analysis\*.md`, `docs\*.md`, `ml_analysis\*.md` (the write-ups) | No. They are ordinary documents, not script output |
| all `.py` files | No, only if you edit them |
| `analysis\*.txt` (saved output) | Only if you redirect output into them with `>` |
| `docs\images\*.png` | Yes, if you run `docs\make_charts.py` without `--out` |

So the files you can overwrite by accident are the saved outputs and the chart pictures, and
you can regenerate them by running the scripts again. When you want your own copy of a
report, send it to a new file name (for example `python analysis\project.py > my_report.txt`)
so the reference copies stay as they are.

---

## Sizes

As Windows File Explorer shows them.

| Thing | Size |
|---|---|
| The three season spreadsheets | 1.5 MB total |
| The event files (10 games) | 32 MB total |
| The position files (10 games) | **344 MB total** (each file 30-44 MB) |
| Everything I wrote, with chart images | about 1.6 MB |
| Everything I wrote, text and code only | under 1 MB |

The position data is about 99% of the bulk. What I wrote is roughly the size of a couple of
photographs. The data is the heavy part and the analysis is a thin layer on top.

---

## In one sentence

`opendata-basketball\` is the data, which I only read. `analysis\` is the main work, and
`docs\` and `ml_analysis\` are extras. Read `analysis\REPORT.md` for the findings and
`analysis\GUIDE.md` for how to run things.
