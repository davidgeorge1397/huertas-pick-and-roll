# Start Here

For anyone who wants to run the project. You don't need to know how to code or know
anything about basketball statistics. Follow the steps in order.

---

## What it does

It's a small program that reads basketball data and prints a report answering one
question: **what is the best way to defend the busiest and most efficient screen-user in
the Spanish league?**

You run it and read the report on your screen. Nothing is changed, deleted, installed or
sent anywhere.

---

## What was already here and what was added

The raw data was already here. The scripts and write-ups were added for the analysis.

### Already here (read-only)

```
opendata-basketball\
```

A free public dataset from a company called **SkillCorner**. It covers Spain's top league
(Liga ACB), season 2025-2026:

- `data\aggregates\`: three spreadsheets with full-season totals for every player (shooting,
  screens/picks, drives to the basket).
- `data\matches\`: ten folders, one per game, each with detailed events (every shot, pass,
  screen) and raw player positions recorded 25 times a second.
- `docs\`: the manual that came with the dataset. It explains each column and lists the
  data's own known flaws.

Nothing in this folder was created or changed by the analysis. The scripts only read it.

### Added for the analysis

```
analysis\     the main analysis: the scripts and their write-ups
docs\         a script that makes picture charts, plus one combined document
ml_analysis\  an optional machine-learning "second opinion" (needs extra packages)
```

- **`analysis\analyze.py`**: the first script. It looked around the dataset ("what do I
  have here, and can I trust it?") without focusing on any one player.
- **`analysis\project.py`**: the main script. The first script showed that the data records
  how each screen was defended, so this one tests one specific question about one player.
- **`analysis\report.txt`** and **`analysis\project_report.txt`**: the saved output of the
  two scripts above, so you can read the results without running anything. They were
  regenerated from the current scripts, so a fresh run should reproduce them line for line.
- **`analysis\*.md`** (README, REPORT, GUIDE, GLOSSARY, HOW-IT-WORKS, WHERE-THINGS-ARE,
  PITCH, ANALYSIS): the question, the findings, how to run things and what every term
  means. The scripts don't generate these files.
- **`docs\make_charts.py`**: draws the same findings as proper picture charts (saved in
  `docs\images\`) instead of the keyboard-character charts the main script prints.
- **`docs\DOCUMENTATION.md`**: everything in one document with the charts included, ready
  to turn into a PDF.
- **`docs\check_doc.py`**: checks `DOCUMENTATION.md` for formatting problems before it's
  turned into a PDF.
- **`fix_header.py`**: checks the comment block at the top of `project.py` and repairs it
  only if you ask. By default it just reports. You won't normally need it.
- **`ml_analysis\`**: a few machine-learning scripts that give a second opinion on the same
  question, with their own `START-HERE.md`. They need two extra packages (numpy and
  scikit-learn) and nothing else in the project depends on them.

| | Already there, or added? |
|---|---|
| `opendata-basketball\` | Already there. Untouched, read-only. |
| `analysis\` | Added, to run the analysis and explain it. |
| `docs\` | Added, for picture charts and one combined write-up. |
| `ml_analysis\` | Added, an optional machine-learning second opinion. |
| `fix_header.py` | Added, a small diagnose-or-repair tool. Not part of the analysis. |

---

## What you need

One thing: **Python**, the free program that runs the scripts. If you're not sure you have
it, Step C below will tell you.

Nothing else is needed for the main report, and no internet once Python is installed. Only
the optional charts (`docs\make_charts.py`) need `matplotlib`, and the optional
`ml_analysis\` folder needs `numpy` and `scikit-learn`.

---

## Running it

### Step A: open a terminal

On Windows, press the Start button, type `cmd` and press Enter. A dark window opens. You
type commands into it instead of clicking.

### Step B: go to the project folder

```
cd c:\Integration\data_analyze_b
```

Nothing seems to happen. That's normal. You're now inside the folder.

### Step C: run it

```
python analysis\project.py
```

### Step D: wait

Text scrolls down the screen. That's the report being printed. It takes about **3 to 12 seconds**, mostly spent reading a large file of player positions. If the screen looks stuck
for a few seconds, it isn't.

### Step E: done

When the text stops and the cursor comes back, it's finished. You can scroll up to read it,
or save it to a file (next section).

---

## The text went by too fast

Save it to a file and read it at your own pace:

```
python analysis\project.py > analysis\my_report.txt
```

The `>` sends the output to a file instead of the screen. Open `analysis\my_report.txt` in
Notepad or VS Code. Use a new file name, because `>` replaces a file that already exists
without asking.

A copy is already saved as `analysis\project_report.txt`. You can open it right now without
running anything. It was made by the current script, so a fresh run should match it line for
line.

---

## What the report says

Five parts, in the order the work was done:

1. **The question**: who is being studied and what we want to find out.
2. **Checking the data**: the numbers are checked for mistakes before they're used. This
   part found no problems. For example, all 10 final scores rebuilt from the raw events
   match the official results.
3. **The analysis**: is this player really unusual, does his performance change with how he
   is defended, and why.
4. **Charts**: simple drawings made of keyboard characters (`#`, `*`), so they display on
   any computer.
5. **The conclusion**: the answer, what it's worth in points per game, and what the analysis
   can't tell you.

### The short version

The player is Marcelinho Huertas. He is the busiest pick-and-roll player in the Spanish
league and the most efficient of the 26 busiest. How well he does depends a lot on how the
other team defends his screens:

| The defence... | He scores | Verdict |
|---|---|---|
| goes **under** the screen | 1.16 points | Worst choice for defenders |
| goes **over** the screen | 0.91 points | Still not good for defenders |
| **switches** defenders | 0.68 points | Best choice for defenders |

If you're coaching the other team, tell your players to switch on his screens and not go
under them. That could be worth roughly 6 points a game on his screens alone. It is an
upper estimate, because the real effect is probably smaller than the raw figures suggest.
In a league where many games are decided by a few points, that is a lot. This is a finding
about one player and not a rule for the league: only 14 of the 26 busiest handlers score
worse against a switch.

---

## When something goes wrong

**`python is not recognized`.** Python isn't installed, or Windows can't find it. Try `py`
instead of `python`:

```
py analysis\project.py
```

If that fails too, install Python from python.org.

**`No such file or directory` or `FileNotFoundError`.** You're probably in the wrong
folder. Run the `cd` command from Step B again. Type `dir` and press Enter to check: you
should see a folder named `analysis`.

**It seems frozen.** Give it half a minute (a normal run takes about 3 to 12 seconds). It is
reading a very large compressed file of player movement data and doesn't show progress while
it does.

**The text or charts look messed up.** Your terminal window is probably too narrow. Make it
wider, or open a saved report (for example `analysis\project_report.txt`) in Notepad or VS
Code.

---

## Changing the player

Open `analysis\project.py` in any text editor and look near the top for these two lines:

```python
SUBJECT = "Marcelinho Huertas"
SUBJECT_TEAM = "Lenovo Tenerife"
```

Replace the name with another player's exact name as it appears in the data (Step 3A of the
report lists the 26 busiest handlers to copy from). Change `SUBJECT_TEAM` to that player's
team, save, and run it again as in Step C.

Two of the later sections need the detailed position data, which only exists for 10 games.
If your player wasn't in one of those games, those two sections skip themselves and say so.
The rest of the report still works. The wording of the conclusions was written for Huertas,
so for anyone else the script prints a notice asking you to re-read each sentence before
relying on it.

---

## More detail

| If you want... | Open |
|---|---|
| every basketball and statistics word explained | `analysis\GLOSSARY.md` |
| a more detailed run-through | `analysis\GUIDE.md` |
| the full written report | `analysis\REPORT.md` |
| a 90-second spoken summary | `analysis\PITCH.md` |
| the raw numbers and full output | `analysis\project_report.txt` |
| a map of what lives where | `analysis\WHERE-THINGS-ARE.md` |
| how the data was cleaned and processed | `analysis\HOW-IT-WORKS.md` |
| what makes one shot better than another | `analysis\SHOT-QUALITY.md` |
| the code explained in plain English | `docs\CODE-EXPLAINED.md` |
| what every script does and needs | `docs\SCRIPTS-OVERVIEW.md` |
| the best result of each analysis | `docs\BEST-RESULTS.md` |
| everything in one document with charts | `docs\DOCUMENTATION.md` |
| what changed in this revision | `docs\CHANGES.md` |
| the machine-learning second opinion | `ml_analysis\START-HERE.md` |

If you only read one more file, make it `analysis\GUIDE.md`.
