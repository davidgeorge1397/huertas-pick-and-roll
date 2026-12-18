# How to Use This

For anyone who wants to run the project. You don't need to know how to code.

If a word is unfamiliar, `GLOSSARY.md` explains every term used in the project. The
short list below covers what this page needs.

---

## Words used on this page

- **Script**: a file of instructions the computer runs. The two that matter here are
  `project.py` (the main report) and `analyze.py` (an earlier, simpler look at the data).
  There are a few optional helpers too (charts, a document checker, a machine-learning
  folder). `docs/SCRIPTS-OVERVIEW.md` lists them.
- **Python**: the language the scripts are written in. It is the only thing you need
  installed.
- **Terminal** (also called the command line, or `cmd` on Windows): a window where you
  type commands instead of clicking.
- **`cd`**: short for "change directory". It moves you into a folder.
- **Redirect (`>`)**: puts the text output into a file instead of showing it on screen.
- **Pick** or **screen**: two words for the same thing. A teammate stands in the
  defender's way so the player with the ball gets a moment of freedom. It is the most
  common play in basketball.
- **Coverage**: how the defence deals with that screen. Three matter here: **over** (the
  defender chases over the top), **under** (he cuts behind it) and **switch** (the two
  defenders trade who they guard).
- **Points per screen** (PPP, "points per pick", in the report): each time this player
  uses a screen, how many points does his team score on average? It is the main number in
  the project.
- **Hypothesis**: a claim written down before you look at the answer, so you can't
  change it afterwards to fit.
- **Tracking data**: the positions of all ten players on the court, recorded 25 times a
  second and worked out from TV footage by software.

---

## What it does

The data is a season of the Spanish league: every shot, pass and screen, plus the
position of all ten players 25 times a second.

The program reads it and answers one question: **how do you defend Marcelinho Huertas,
the best pick-and-roll player in Spain?**

You run it and it prints a report. It changes nothing, installs nothing and doesn't need
the internet.

---

## Running it

### Step 1: open a terminal

On Windows, press the Start button, type `cmd` and press Enter. A dark window opens.

### Step 2: go to the project folder

```
cd c:\Integration\data_analyze_b
```

Nothing visible happens. That's normal.

### Step 3: run it

```
python analysis\project.py
```

### Step 4: wait

Text scrolls past. The run takes about 3 to 12 seconds on a typical laptop, longer on a
slow disk. Most of that time goes on reading one large compressed file with 154,021
snapshots of player positions (game 184439). If it looks stuck, it isn't.

When the scrolling stops, it's done.

---

## The output went by too fast

Save it to a file instead:

```
python analysis\project.py > my_report.txt
```

Then open `my_report.txt` in Notepad or VS Code. Use your own file name. `>` replaces a file
that already exists without asking, and `analysis\project_report.txt` is the saved
reference copy the other documents quote.

A copy of the output is already saved in `analysis\project_report.txt`, so you can read
it without running anything.

---

## What the report contains

Five parts, in the order I did the work.

1. **Objective and hypothesis.** The question, which player and why, and what result would
   prove me wrong. I wrote that down before looking at the answer.
2. **Data quality.** What I checked before trusting the numbers. The main check is at the
   end: I rebuilt all ten final scores from the raw events, and all ten matched the
   official results exactly.
3. **The analysis.** Four parts:
   - 3A: is this player really unusual, or just someone I liked the look of?
   - 3B: the main test. Does his performance change with how he is defended?
   - 3C: why does it change?
   - 3D: a check against the raw position data, which is independent of everything above.
4. **Charts.** Three pictures drawn with keyboard characters (`#`, `x`, `O`), so they show
   up in any text window. Seven proper image files are made separately by
   `docs/make_charts.py` and saved in `docs/images/`.
5. **Conclusions.** The answer, what to do about it, what it is worth in points, and what
   the analysis can't tell you.

---

## The short version of the result

Among the 26 ball handlers with at least 250 direct pick-and-rolls this season, Huertas
has the most and scores the most per screen. How well he does depends a lot on how the
defence guards the screen:

| The defence... | He scores per screen | |
|---|---|---|
| goes **under** | **1.16 points** | the best of any handler and coverage in the sample |
| goes **over** | 0.91 points | very good |
| **switches** | **0.68 points** | worse than an average guard |

So the advice is to switch and never go under. That is worth up to about 6 points a game,
and half the games in this data were decided by 5 points or fewer.

**Why it may work.** A switch leaves him one-on-one against a taller player, and speed is
the usual way to beat that. In the one game where he has position data, he ranks 18th of
the 23 tracked players for top speed. That is a hint, not proof, because it is a single
game. His two-point shooting also drops from 81% against "under" to 32% against a switch,
on few attempts.

**How sure is it?** Less sure than the table looks. The 0.68 comes from 111 screens, and
the comparison with other handlers shows that a gap this big is partly luck at these
sample sizes. The direction holds up (the confidence intervals in the report don't
overlap). Read the exact number as an upper estimate. The `ml_analysis` folder puts
numbers on this.

---

## When something goes wrong

**`'python' is not recognized`.** Python isn't installed, or Windows can't find it. Try
`py analysis\project.py`. If that fails too, install Python from python.org.

**`No such file or directory` or `FileNotFoundError`.** You're in the wrong folder. Run
`cd c:\Integration\data_analyze_b` again. Type `dir` to check: you should see a folder
called `analysis`.

**It seems frozen.** Give it time, especially the first run or on a slow disk. Reading the
position data is the slow part. The game's file is about 32 MB compressed (the ten files
are 30 to 44 MB each) and all 154,021 lines have to be decoded.

**The text looks garbled or the charts are misaligned.** The window is too narrow. The
report is laid out for 80 characters. Widen the window or read the saved `.txt` file.

---

## Do I need to install anything?

No. The script uses only what comes with Python, with no pandas or numpy. I did that on
purpose so it still runs on a machine with nothing set up.

---

## Changing the player

Open `analysis/project.py` and look near the top for these two lines:

```python
SUBJECT = "Marcelinho Huertas"
SUBJECT_TEAM = "Lenovo Tenerife"
```

Change the name and the team, then run it again. Use the exact spelling from the data.
Section 3A of the report lists all 26 high-volume handlers. A name that isn't in the table
stops the script with a message.

Two things to know:

- The numbers are recomputed for the new player, but the written conclusions in steps 4
  and 5 were written for Huertas. For anyone else the report prints a notice. Read those
  paragraphs as a template, not as findings.
- Sections 3D and 4.3 use the raw position data, which only exists for 10 games. If your
  player wasn't in those 10 games, those sections print a short notice and skip
  themselves. The rest still works.

---

## Which file to read

| If you want... | Open |
|---|---|
| the findings written up | `REPORT.md` |
| to present it in 90 seconds | `PITCH.md` |
| the raw numbers and every table | `project_report.txt` |
| to know where everything is | `WHERE-THINGS-ARE.md` |
| to see how the data was processed | `HOW-IT-WORKS.md` |
| to run it yourself | this file |
