# The Code, Explained Step by Step

You do not need to know Python to follow this. Every piece of code below is followed by
a plain-English translation of what it does and why it is there.

This document walks through `analysis/project.py`, the main analysis script, and then
`docs/make_charts.py`, which draws the PNG charts. Read it top to bottom, or jump to
whatever part you were stuck on.

Every number quoted here comes from a real run of the script (about 3 to 12 seconds, about
580 lines of output). If you change the data or the settings at the top of the script,
the script's own output changes, but the numbers in this document do not.

---

## Contents

1. The 60-second version
2. Python you need to know (six ideas, that is all)
3. The shape of the file
4. The settings at the top
5. The small helper tools
6. Reading the data files
7. Step 1: the objective
8. Step 2: checking the data
9. Step 3A: is the player special?
10. Step 3B: the main test
11. Step 3C: why it happens
12. Step 3D: the raw position data
13. Step 4: the text charts
14. Step 5: the conclusions
15. How it all gets kicked off
16. The chart script
17. Analysing a different player
18. Common questions

---

## 1. The 60-second version

`analysis/project.py` is about 1,740 lines, but a large share of that is comments and
the text it prints. The shape is simple. It is a list of instructions that run top to
bottom:

```
1. Print the question and the decision rule       (step1_objective)
2. Check the data is trustworthy                  (step2_data_audit)
3. Do the analysis                                (step3a, 3b, 3c, 3d)
4. Draw text charts                               (step4_visuals)
5. Print the conclusions                          (step5_conclusions)
```

Each of those is one **function** - a named block of instructions. The last lines of
the file call them in order.

Nothing is hidden and nothing is clever. The script reads spreadsheets and event files,
does arithmetic, and prints the answers. It never changes the data and never writes a
file; if you want the report saved, you redirect the output yourself.

---

## 2. Python you need to know (six ideas, that is all)

If these six make sense, the whole file makes sense.

### Idea 1: A variable is a labelled box

```python
SUBJECT = "Marcelinho Huertas"
```

"Create a box called `SUBJECT` and put that text in it." From then on, writing
`SUBJECT` means that text. Change it in one place and the whole script follows.

### Idea 2: A function is a named recipe

```python
def mean(numbers):
    numbers = [n for n in numbers if n is not None]
    return sum(numbers) / len(numbers) if numbers else None
```

`def` means "define a recipe." This one is called `mean`, it takes a list of numbers
called `numbers`, throws away any blanks, and gives back the sum divided by how many
there are - the average. (If the list is empty it gives back `None`, Python's word for
"nothing here", instead of crashing.)

Defining a recipe does not run it. Later, writing `mean([2, 4, 6])` runs it and gets
back `4`.

### Idea 3: A list is an ordered row of things

```python
COVERAGES = ["over", "under", "switch", "ice", "blitz"]
```

Five pieces of text in a fixed order. Square brackets mean a list.

### Idea 4: A dictionary is a labelled set of things

```python
picks_by_coverage = {"over": 431, "under": 119, "switch": 111}
```

Curly braces with labels. Instead of asking for "the second one," you ask for
`picks_by_coverage["under"]` and get `119`. This is how each player's row of data is
stored: you look things up by column name, not by position.

When a label might be missing, `row.get("label")` returns `None` instead of crashing,
and `row.get("label", 0)` returns `0` instead.

### Idea 5: A loop repeats for each item

```python
for cov in COVERAGES:
    print(cov)
```

"For each item in that list, call it `cov`, and print it." Prints five lines. This is
how the script handles 26 players without writing 26 near-identical blocks.

### Idea 6: Indentation shows what belongs to what

Python uses indentation instead of brackets. Everything indented under a `def` or a
`for` belongs to it:

```python
for cov in COVERAGES:
    print(cov)          # indented - runs five times
print("done")           # not indented - runs once, at the end
```

That is genuinely all the Python needed. Two more bits of notation you will see:

- `"%s picks" % 5` fills a placeholder in some text. `%s` means "text goes here",
  `%d` a whole number, `%.3f` a number with three decimals, `%%` a literal percent
  sign. `%-8s` pads text to 8 characters, left-aligned; `%7.1f` pads a number to 7
  characters wide. The padding is what makes the printed tables line up in columns.
- `#` starts a comment: a note for the human reader that Python ignores.

---

## 3. The shape of the file

`analysis/project.py` is laid out in this order. The functions are defined in the order
they run, so reading the file top to bottom is the same as watching the analysis happen.

| Part | What lives there |
|---|---|
| Header comment | What the script does, how to run it, what it reads and writes |
| Imports and paths | The five toolkits and the folder locations |
| Settings | `SUBJECT`, the thresholds, the court geometry |
| Helpers | Small tools used everywhere (numbers, averages, loaders, wording) |
| `step1_objective` | Prints the question, the hypotheses and the decision rule |
| `step2_data_audit` | Data inventory and quality checks |
| `step3a_context` | Where the subject ranks among his peers |
| `step3b_coverage` | **The main test** |
| `step3c_mechanism` | Why the worst coverage hurts him |
| `step3d_tracking` | Raw events and 25 fps positions for one game |
| `step4_visuals` | Text charts, plus two chart-drawing helpers |
| `step5_conclusions` | Verdict, scouting report, limitations, next steps |
| `main` | Calls the steps in order |

To find a function in the file, search for `def ` followed by its name, for example
`def step3b_coverage`. This document deliberately gives no line numbers: they would go
stale the next time anyone edits the file.

### The first lines

```python
import csv
import gzip
import json
import math
import os
from collections import defaultdict
```

`import` means "let me use a toolkit that comes with Python." Five toolkits, plus one
helper:

| Toolkit | What it is for |
|---|---|
| `csv` | reading spreadsheet files |
| `gzip` | opening compressed (zipped) files |
| `json` | reading the event files, which are in JSON format |
| `math` | square roots, and distance between two points |
| `os` | finding files and folders on disk |
| `defaultdict` | a dictionary that starts every new entry at zero (or empty) |

All of them ship with Python. Nothing to install - no pandas, no numpy.

```python
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..", "opendata-basketball", "data")
AGG = os.path.join(ROOT, "aggregates")
MATCHES = os.path.join(ROOT, "matches")
csv.field_size_limit(10**7)
```

"Work out which folder this script is sitting in, then go up one level and into
`opendata-basketball/data`." `AGG` is the folder of season spreadsheets, `MATCHES` the
folder with one sub-folder per tracked game.

Why the fuss? So the script works no matter where you run it from. A hard-coded path
like `c:\Integration\...` would break on anybody else's computer.

The last line raises Python's limit on how long a single spreadsheet cell may be. It is
a safety margin so an unusually large cell cannot stop the script with an error.

---

## 4. The settings at the top

All the knobs live in one place, so the text the script prints and the code that does
the work can never disagree about them.

| Name | Value | What it means |
|---|---|---|
| `PICKS_FILE` | `acb_picksaggregates_20252026.csv` | The pick-and-roll season spreadsheet |
| `SUBJECT` | `"Marcelinho Huertas"` | The player studied (exact spelling of the spreadsheet) |
| `SUBJECT_TEAM` | `"Lenovo Tenerife"` | Picks the right row if a player changed club |
| `DEFAULT_SUBJECT` | `"Marcelinho Huertas"` | The player the wording of steps 4-5 was written for |
| `SUBJECT_SHORT` | `"Huertas"` | Last word of `SUBJECT`, used inside sentences |
| `COVERAGES` | over, under, switch, ice, blitz | The five coded ways of defending a screen |
| `PEER_MIN_PICKS` | 250 | A handler needs this many direct picks to count as a "peer" |
| `MIN_COVERAGE_PICKS` | 20 | A coverage needs this many picks to be called reliable |
| `PEER_COVERAGE_MIN_PICKS` | 30 | A peer needs this many picks against the worst coverage to enter the 3B.4 comparison |
| `SPREAD_THRESHOLD` | 0.15 | Best-minus-worst points per pick above which H0 is rejected |
| `TRACKING_FPS` | 25 | Snapshots per second in the tracking files |
| `MAX_STEP_FT` | 2.0 | A one-snapshot jump of this size or more is a tracking glitch |
| `MIN_SPEED_SAMPLES` | 5,000 | Detected speed readings needed before a player is ranked in 3D.4 |
| `SEASON_GAMES_INCLUDED` / `SEASON_GAMES_TOTAL` | 293 / 327 | Games in the season spreadsheets versus the whole season |
| `HALF_COURT_FT` | 47.0 | Centre line to the baseline, in feet |
| `HALF_WIDTH_FT` | 25.0 | Sideline to the middle of the court, in feet |
| `HOOP_X_FT` | -41.75 | Where the hoop sits on the length of the court (5.25 ft in front of the baseline) |

Two of these are documentation rather than calculation: `SEASON_GAMES_INCLUDED` and
`SEASON_GAMES_TOTAL` are copied from the dataset's own README ("293 of the 327 games").
They are printed in the limitations section and quoted in the caption of chart 7.

**Why 250, 20 and 30?** Any cut-off is a judgement call, so the script states each one
openly instead of burying it. 250 picks leaves 26 handlers - enough for a meaningful
comparison while excluding anyone who barely played. 20 picks is the smallest sample the
script will quote an efficiency from. 30 is slightly stricter for the peer comparison,
because there the numbers are subtracted from each other and noise adds up.

---

## 5. The small helper tools

These are the short recipes at the top. They exist because the same small job comes up
dozens of times, and writing it once is better than writing it fifty times.

### Turning text into numbers

```python
def to_float(text_value):
    try:
        return float(text_value)
    except (TypeError, ValueError):
        return None
```

Spreadsheet files store everything as text. The value `"0.914"` is text, not a number,
and you cannot do arithmetic on text.

`float(...)` converts text to a number. But some cells are **empty** - a player with no
screens against a blitz has a blank. Trying to convert a blank crashes the program.
`try / except` means "attempt this; if it fails, do that instead." So:

- `to_float("0.914")` gives the number `0.914`
- `to_float("")` gives `None` - "nothing here"

```python
def num(row, column):
    return to_float(row.get(column)) or 0.0
```

`num` is the everyday version: the number in that column, or `0.0` if the cell is blank
or the column does not exist. It is used wherever a blank genuinely means "none".
Where a blank means "unknown" - for example an efficiency against a coverage the player
never faced - the script uses `to_float` and keeps the `None`, so it is never mistaken
for a real zero.

### Reading a spreadsheet

```python
def load_csv(file_name):
    with open(os.path.join(AGG, file_name), encoding="utf-8-sig", newline="") as fh:
        return list(csv.DictReader(fh))
```

Three things are happening:

- `open(...)` opens the file. `with` guarantees it gets closed afterwards, even if
  something goes wrong.
- `csv.DictReader` reads each row as a **dictionary** (Idea 4), using the header row for
  the labels. So you can write `row["handler_ppp"]` instead of counting to column 417
  by hand. The picks spreadsheet has 684 columns, so this matters enormously.
- `encoding="utf-8-sig"` handles an invisible marker some programs put at the start of
  CSV files. Without it, the first column name comes out subtly wrong and every lookup
  on it fails.

The result is a list of dictionaries - one per player-and-team.

### Removing the double-counting rows

```python
def real_rows(all_rows):
    return [row for row in all_rows if row["team_name"] != "total"]
```

That bracket expression reads: "for every row in `all_rows`, keep it if its
`team_name` is not `total`."

**Why this exists.** Players who changed clubs mid-season get one row per club *plus* an
extra summary row labelled `"total"`. Add up every row and those five players count
twice. This filter is applied before any total or ranking is calculated. It is a small
function, but leaving it out would quietly corrupt every league-wide number.

### Printing headings and bars

```python
def print_section_banner(title):
    print("\n" + "=" * 78)
    print(title)
    print("=" * 78)
```

`"=" * 78` means "the equals character, 78 times", and `\n` means a blank line. So this
prints a heading wrapped in `====` lines. `print_subsection_heading` does the same with
a title underlined by dashes. Purely cosmetic - it makes the output readable.

```python
def ascii_bar(value, max_value, width=34, fill_char="#"):
    if max_value <= 0:
        return ""
    return fill_char * max(0, int(round(width * value / max_value)))
```

Turns a number into a row of `#` characters. If `value` is half of `max_value`, you get
half the full width. `width=34` is a **default**: if nobody specifies a width, it uses
34, which is why some calls say `ascii_bar(x, y)` and others `ascii_bar(x, y, 26)`. The
`if max_value <= 0` line prevents a divide-by-zero crash on empty data.

### Average, percentile, correlation

`mean` is shown in Idea 2. The next two do more:

```python
def percentile(numbers, fraction):
    sorted_numbers = sorted(n for n in numbers if n is not None)
    if not sorted_numbers:
        return None
    return sorted_numbers[min(len(sorted_numbers) - 1, int(fraction * len(sorted_numbers)))]
```

A **percentile**: sort all the values, then pick the one at a given position.
`percentile(speeds, 0.95)` sorts every speed and returns the value 95% of the way up.

**Why not just use the maximum?** Because the maximum is usually a glitch. The
exploration script `analysis/analyze.py` found a raw top speed of 39 feet per second -
about 27 mph, close to the fastest sprint speed ever recorded for a human - which is an
artefact of the software briefly losing a player and re-finding him elsewhere. The 95th
percentile ignores those freak values and gives a figure you can trust.

```python
def pearson_correlation(xs, ys):
    valid_pairs = [(x, y) for x, y in zip(xs, ys) if x is not None and y is not None]
    if len(valid_pairs) < 3:
        return None
    ...
```

It measures **correlation**: whether two things rise and fall together. The answer runs
from -1 to +1:

- **+1** - they move together perfectly
- **0** - no relationship at all
- **-1** - one rises exactly as the other falls

It is used once, for one purpose: to check whether running more screens usually goes
with being more (or less) efficient at them. The answer is **0.38**, a moderate
relationship. So volume and efficiency are related, but loosely - leading *both* lists
is unusual, not an inevitability. (`zip` pairs the two lists up; the rest measures how
much the pairs vary together against how much they vary on their own, which gives a
result that does not depend on the units.)

### Honest error bars

```python
def wilson_confidence_interval(successes, trials, z_score=1.96):
    """95% confidence interval for a proportion - keeps small samples honest."""
```

If a player scores on 3 of 5 screens, that is "60%" - the same percentage as 300 of 500,
but a far shakier number. This function returns a realistic **range** around a
percentage: wide when the sample is small, narrow when it is large. It is used in step
3C.5. It returns fractions between 0 and 1, so the caller multiplies by 100 to print
percentages.

```python
def points_per_pick_se(ppp, n_picks, n_total=None):
```

The same idea for **points per pick** (PPP). Each pick ends in roughly "0 points or 2
points", and the spread of such outcomes around an average of `p` is about `p * (2 - p)`.
Dividing by the number of picks gives the **standard error** (SE): the typical amount by
which a PPP figure would wobble if the season were replayed. It is approximate - three
pointers push the true spread up, free throws and passes pull it down - and the script
says so wherever it uses it. When `n_total` is given, the function returns the noise of
a *difference* between "PPP on these picks" and "PPP on all picks", where the first set
is part of the second.

### Wording helpers

```python
ordinal(2)        # '2nd'          ordinal(18) -> '18th'
possessive("Huertas")   # "Huertas'"      possessive("Perry") -> "Perry's"
fmt_pct(28.8)     # '28.8%'         fmt_pct(None) -> 'n/a'
```

These exist so the printed sentences are grammatical whatever the numbers turn out to be
("2nd-most-punished", not "2-most-punished").

### Rates by coverage

```python
def coverage_rate(row, field, coverage):
    picks = num(row, "handler_picks_vs_%s" % coverage)
    if not picks:
        return None
    return 100 * num(row, "handler_%s_vs_%s" % (field, coverage)) / picks
```

"Of the picks against this coverage, what percent carried this event?" With
`field="shot_taken"` and `coverage="switch"` it reads the columns
`handler_shot_taken_vs_switch` and `handler_picks_vs_switch` and divides one by the
other: about 29 shots for every 100 picks. Column names follow a predictable pattern, so
one function serves every event and every coverage.

---

## 6. Reading the data files

### Finding the games

```python
def game_ids():
    return sorted(entry for entry in os.listdir(MATCHES) if os.path.isdir(os.path.join(MATCHES, entry)))
```

"List everything in the `matches` folder, keep only the folders, and sort them." Gives
back the ten game IDs: `114086`, `114099`, and so on. The ten names are not hard-coded:
add an eleventh game folder and the script picks it up.

### Reading one game's files

```python
def load_events(game_id):
    events_path = os.path.join(MATCHES, game_id, "%s_dynamic_events.json" % game_id)
    with open(events_path, encoding="utf-8") as fh:
        return json.load(fh)
```

`"%s_dynamic_events.json" % game_id` builds a filename: feed it `"184439"` and you get
`"184439_dynamic_events.json"`. `json.load` reads the whole file and turns it into nested
dictionaries and lists, so afterwards `events["shots"]` is every shot in that game and
`events["picks"]` is every screen. `load_game_data` does the same for the game's
`_game_data.json` (team names, rosters, date).

### Official scores

```python
def official_scores():
    ...
    return {str(m["id"]): {m["home_team"]["id"]: m["home_score"],
                           m["away_team"]["id"]: m["away_score"]}
            for m in matches}
```

Reads `data/matches.json` and returns, for each game, "team id -> final score". It is
used twice: to check the scores rebuilt from events in Step 2, and to work out how close
the games were in Step 5. If the file is missing it returns an empty result and the
script says so instead of crashing.

### Two ids for one person

```python
def alias_map():
    ...
    mapping[row["player_id"]] = row["canonical_player_id"]
```

Nine players carry two `player_id` values across the season. The file
`player_id_aliases.csv` lists every affected id, with the "official" id mapping to itself,
so it has 18 rows for 9 people. The columns are read **by name**, not by position - an
earlier version read the wrong column, which is the kind of quiet bug this prevents.

### Finding the subject's id number in each game

```python
def subject_ids_by_game():
    ids = {}
    for game_id in game_ids():
        game_data = load_game_data(game_id)
        for team_side in ("homeTeam", "awayTeam"):
            for roster_entry in (game_data.get(team_side) or {}).get("players", []):
                full_name = ("%s %s" % (roster_entry.get("firstName", ""),
                                        roster_entry.get("lastName", ""))).strip()
                if full_name == SUBJECT:
                    ids[game_id] = roster_entry["playerId"]
    return ids
```

The season spreadsheets identify players by **name**; the per-game event and tracking
files identify them by a **number**. A shot record says `"shooterId": 59122`, not
`"shooterId": "Huertas"`. So to find his shots, the script first needs his number.

It loops over every game, both teams, every player on the roster, joins first and last
name, and compares it with `SUBJECT`. The result is a dictionary like
`{"184439": 59122}` - **game by game**, because a person's id can differ between games
(see the alias note above) and must never be reused across games. If he is in no
tracked game, the dictionary is empty and the later steps skip themselves.

`roster_entry.get("firstName", "")` means "the first name, or empty text if that field is
missing"; `p["firstName"]` would crash on a record where it is absent.

### Choosing the game for the deep dive

```python
def pick_deep_dive_game(ids_by_game):
```

Of the tracked games he played in, pick the one where he handled the most **direct** picks
(ties go to the lowest game id). Here he is in exactly one tracked game - `184439`, Real
Madrid vs Lenovo Tenerife, 19 April 2026 - so that is the game. It returns `(None, None)`
if he is in none.

### Other lookups

- `league_mean_defender_distance()` - the average distance (in feet) of the closest
  defender over **every** shot in the ten tracked games. Used in 3D.3 as the yardstick.
- `subject_row(rows)` - finds the subject's own row in a season table, never the `total`
  row, and uses `SUBJECT_TEAM` to choose the right club for a traded player. If the name
  or team does not match, it stops with a readable message listing the teams found.
- `best_peer_mark(peer_group)` - the highest PPP any peer posts against any single
  coverage (with at least 20 picks). Step 5 uses it to say "the best of any peer
  against any coverage".
- `main_screener(ids_by_game)` - counts who set the subject's direct picks in the tracked
  games and returns the most frequent screener by name (Giorgi Shermadini, 21 of 38 in
  game 184439). Step 5.7 names him from this instead of a typed-in name.
- `narrative_notice()` - prints a warning when `SUBJECT` is not the default player. See
  section 17.

---

## 7. Step 1: the objective

```python
def step1_objective():
    print_section_banner("STEP 1 - OBJECTIVE AND HYPOTHESIS")
    all_pick_rows = real_rows(load_csv(PICKS_FILE))
    subject = subject_row(all_pick_rows)
    ...
    print("""
SUBJECT
  %s (%s), pick-and-roll ball handler,
  2025-2026 Liga ACB season.
  ...
""" % (SUBJECT, SUBJECT_TEAM, ...))
```

This function states the question, the two hypotheses and the decision rule.

- **H1 (the claim to test):** his production is *scheme-dependent* - it varies materially
  by the coverage the defence plays.
- **H0 (the default):** it is flat - he is "coverage-proof".
- **The rule:** reject H0 if the gap between his best and worst reliable coverage is
  more than **0.15 points per pick** - about 21% of the 0.715 peer average.

It does a little arithmetic first - his volume rank and efficiency rank among all 314
rows and among the 26 handlers with 250+ picks - so the "why this subject" paragraph is
**computed, not typed**. Result: 664 direct picks (rank 1) at 0.914 points per pick
(rank 1 of 26). If the subject is changed, the paragraph updates itself.

Triple quotes `"""` let text run over many lines. At the end, `% (SUBJECT, ...)` fills
the `%s`, `%d` and `%.3f` placeholders in order.

**Why have a function that only prints?** Because the rule is stated up front, in the
output itself, before the test runs. A reader can see what the verdict is judged by. The
text also warns that "the best-minus-worst gap of noisy estimates is biased upwards, so a
pass on the threshold alone is not proof" - which is why Step 3B does not stop at the
threshold.

---

## 8. Step 2: checking the data

The longest boring function, and one of the most important. It prints an inventory and
then runs four checks plus one outside-world check.

### 2.1 Inventory

Loads the three season spreadsheets and prints their sizes: shots 326 rows, picks 319
rows (684 columns), drives 301 rows. Then it counts the event families in the first
game's event file (20 lists, such as `shots`, `picks`, `free_throws`) and notes the
tracking frame rate (25 fps). Nothing is filtered yet - these counts still include the
`total` rows.

### 2.2 The four checks

**(a) Duplicate person ids.** Some people appear under two ids. The script merges each
alias into its official id, adds up their picks, and asks one question: *would merging
change who counts as a peer?*

```python
merged_peer_keys = {key for key, total in merged_picks.items() if total >= PEER_MIN_PICKS}
peer_effect = "does not change" if raw_peer_keys == merged_peer_keys else "CHANGES"
```

The two sets are compared: the peer group before merging and after. A `{...}` built this
way is a **set** - a collection that holds each item once and can be compared as a whole.
Result: 9 people carry two ids (18 rows), and merging them does **not** change the
26-handler peer group, so the analysis is safe from this problem.

**(b) The double-counting trap.** Counts the `total` rows that `real_rows()` removes:
**5**. Reported so the reader can see exactly what is being dropped.

**(c) Is each row unique?**

```python
seen_player_team_keys = set()
n_duplicate_keys = 0
for row in pick_team_rows:
    player_team_key = (row["player_id"], row["team_id"])
    if player_team_key in seen_player_team_keys:
        n_duplicate_keys += 1
    seen_player_team_keys.add(player_team_key)
```

A set refuses duplicates, which makes it ideal for spotting repeats. Each row gets a key
of player-plus-team; if that key has been seen before, it is counted as a duplicate.
Result: 314 rows, 314 unique keys, 0 duplicates.

**(d) Do the parts add up to the whole?** Adds up the "total picks" column over every
player, then adds up the five coverage columns over every player. If the file is
internally consistent, the two should match. Result: **22,085 versus 22,083** - 99.99%
accounted for; two picks out of 22,085 have no coverage label.

### 2.3 The check that actually matters: the official scores

```python
score_by_team = defaultdict(int)
for shot in events["shots"]:
    if shot.get("outcome"):                       # outcome == shot went in
        score_by_team[shot["offTeamId"]] += 3 if shot.get("three") else 2
for free_throw in events["free_throws"]:
    if free_throw.get("outcome"):
        score_by_team[free_throw["offTeamId"]] += 1
```

For each of the ten tracked games, this rebuilds the final score from scratch. For every
shot that went in, add 3 points if it was a three and 2 otherwise; for every free throw
that went in, add 1. `+=` means "add to what is already there", and `defaultdict(int)`
starts every team at zero so no setup is needed. `3 if ... else 2` is a compact
if-else.

Then it compares the rebuilt score, team by team, with the **official** final score from
`matches.json`:

```python
elif dict(score_by_team) == expected_score:
    verdict = "OK"
```

**Why this is the most important check in the project.** The first four compare the data
with itself, which proves only that it is self-consistent - it could be consistently
wrong. This one compares it with the outside world. All **10 of 10** rebuilt scores
match the official results exactly. That is what makes the later numbers trustworthy
rather than merely plausible. (The script prints that the dataset's own `KNOWN_ISSUES.md`
warns against one other score field, which is why the scores are rebuilt from shots and
free throws.)

### 2.4 The rules in force

A printed list of the preparation rules applied throughout: drop `total` rows, use points
per pick instead of raw shooting percentage so twos and threes compare, remember that the
pick spreadsheets count **direct** picks only, the two minimum-sample gates, the Wilson
intervals, and the tracking rules for Step 3D.

A word on "direct": the data provider flags a pick as direct when the ball handler or the
screener shot, was assisted, or was fouled right after the screen. About half of all pick
events are flagged this way. All of the season spreadsheets count direct picks only, so
every "picks" figure in this project means direct picks.

---

## 9. Step 3A: is the player special?

### Building the comparison group

```python
all_pick_rows = real_rows(load_csv(PICKS_FILE))
peer_group = [row for row in all_pick_rows if num(row, "handler_total_picks") >= PEER_MIN_PICKS]
peer_group.sort(key=lambda row: -num(row, "handler_total_picks"))
if not peer_group:
    raise SystemExit("No handler has %d+ direct picks - nothing to compare against." % PEER_MIN_PICKS)
subject = subject_row(all_pick_rows)
```

1. Load the picks spreadsheet and strip out the double-counting rows.
2. Keep only handlers with **250 or more** direct picks - that leaves 26.
3. Sort them by pick count, biggest first.
4. Stop with a clear message if nobody qualifies; then pull out the subject's row.

`key=lambda row: -num(...)` is the sorting instruction. A `lambda` is a throwaway
mini-function; here it says "sort by this value", and the **minus sign** reverses the
order so the biggest comes first.

### The table and the marker

The script prints all 26 handlers with a bar for volume. The subject's line gets a `<<<`
marker, decided by `row is subject`: `is` asks "is this literally the same row?", not
"does it look similar?".

### Where does he rank?

```python
peer_ppp_values = [num(row, "handler_ppp") for row in peer_group]
subject_rank = 1 + sum(1 for ppp in peer_ppp_values if ppp > subject_ppp)
```

The rank line is a neat trick: **count how many players are better than him, then add
one.** If nobody is better, that is 0 + 1 = rank 1. No sorting needed.

Result: peer average 0.715 PPP, best 0.914 (him), worst 0.543; he is +0.199 above the
average (+27.9%).

### The check that gives the project its reason

The script feeds two lists into `pearson_correlation()`: how many screens each peer ran
and how efficient they were. The answer is **r = 0.382**, a *moderate* relationship.
Because it is only moderate, topping both lists is unusual rather than an automatic
result of the peer-group cut. The printed interpretation changes with the data: if he
did not lead both lists it would say so instead.

### Handing results onward

```python
return subject, peer_group, peer_avg_ppp
```

`return` gives values back to whoever called the function. These three go to Step 3B, so
nothing is read twice.

---

## 10. Step 3B: the main test

This is the function that answers the question. It takes the three results from 3A and
returns a dictionary of findings that later steps reuse.

### 3B.1 and 3B.2: pulling out the numbers

```python
picks_by_coverage = {cov: num(subject, "handler_picks_vs_%s" % cov) for cov in COVERAGES}
ppp_by_coverage = {cov: to_float(subject["handler_points_per_pick_vs_%s" % cov]) for cov in COVERAGES}
```

Two dictionaries built in one line each. The expression `"handler_picks_vs_%s" % cov`
builds a column name for each coverage (`handler_picks_vs_over`,
`handler_picks_vs_under`, and so on), so five lookups come from one line.

`picks_by_coverage` ends up as: over 431, under 119, switch 111, ice 2, blitz 1. The
first printed table shows how defences chose to play him: 64.9% over, 17.9% under, 16.7%
switch, almost nothing else.

```python
reliable_ppp_by_coverage = {cov: ppp for cov, ppp in ppp_by_coverage.items()
                            if ppp is not None and picks_by_coverage[cov] >= MIN_COVERAGE_PICKS}
```

"Keep a coverage only if it has a real value **and** at least 20 picks behind it." This
drops `ice` (2 picks) and `blitz` (1 pick): a single pick that happens to produce a
basket would read as a perfect record, and reporting that would be worse than reporting
nothing. The script prints which coverages it dropped and why, so the gap is visible. If
fewer than two coverages survive, there is nothing to compare and it stops with a
message.

The table then lists the survivors, best first, with the difference from his own
season average:

| Coverage | Picks | PPP | vs his season average |
|---|---|---|---|
| under | 119 | 1.160 | +0.246 |
| over | 431 | 0.907 | -0.007 |
| switch | 111 | 0.676 | -0.238 |

### 3B.3: the verdict

```python
best_coverage = max(reliable_ppp_by_coverage, key=lambda c: reliable_ppp_by_coverage[c])
worst_coverage = min(reliable_ppp_by_coverage, key=lambda c: reliable_ppp_by_coverage[c])
ppp_spread = reliable_ppp_by_coverage[best_coverage] - reliable_ppp_by_coverage[worst_coverage]
h0_rejected = ppp_spread > SPREAD_THRESHOLD
```

`max` with `key=` means "find the label whose value is highest", not the value itself,
so `best_coverage` comes out as the text `"under"` and `worst_coverage` as `"switch"`.
`ppp_spread` is the gap between their values: **0.484**, which is 3.2 times the 0.15
threshold.

**This is deliberately not hard-coded.** The script never contains `worst = "switch"`. It
finds whichever coverage is actually worst, so it works for a different player too.

The verdict has a real `else` branch: had the spread been small, the script would print
that H0 is retained and the player is effectively coverage-proof. **The code is capable
of telling you the hypothesis was wrong.**

Next to the verdict, the script prints a rough **standard error** for the spread:

```python
spread_se = math.sqrt(points_per_pick_se(best...) ** 2 + points_per_pick_se(worst...) ** 2)
```

Two independent estimates add their noise "in quadrature" (square, add, square-root).
Result: SE = 0.127, so the spread is about 3.8 standard errors - comfortably above noise.
This SE is approximate, and the script says so. The noise warning in 3B.4 matters more.

### 3B.4: trying to disprove the finding

This is the part to look at most closely. It asks: *is "switch hurts him" something about
him, or would it show up for anyone?*

```python
for row in peer_group:
    picks_vs_worst = num(row, "handler_picks_vs_%s" % worst_coverage)
    ppp_vs_worst = to_float(row.get("handler_points_per_pick_vs_%s" % worst_coverage))
    ppp_overall = to_float(row.get("handler_ppp"))
    if picks_vs_worst >= PEER_COVERAGE_MIN_PICKS and ppp_vs_worst is not None and ppp_overall:
        peer_rows_and_deltas.append((row, ppp_vs_worst - ppp_overall))
```

For every peer with at least 30 picks against the same coverage that hurts the subject,
it works out their **delta**: PPP against that coverage minus their own overall PPP. A
negative delta means the coverage hurt them. All 26 peers qualify here.

```python
n_handlers_hurt = sum(1 for delta in peer_deltas if delta < 0)
mean_delta = mean(peer_deltas)
std_delta = (math.sqrt(sum((delta - mean_delta) ** 2 for delta in peer_deltas) / (n_peers - 1))
             if n_peers > 1 else float("nan"))
subject_z_score = (subject_delta - mean_delta) / std_delta if std_delta else float("nan")
subject_delta_rank = 1 + sum(1 for delta in others_deltas if delta < subject_delta)
```

- `n_handlers_hurt` - how many peers were hurt at all: **14 of 26**.
- `mean_delta` - the average effect across everyone: **-0.024**, which is tiny.
- `std_delta` - the **standard deviation**, how spread out the deltas are: 0.122.
- `subject_z_score` - a **z-score**: how many standard deviations the subject sits from
  the average: **-1.75**.
- `subject_delta_rank` - his rank among the *other* qualifying peers (1 = most hurt).
  Another handler (Facundo Campazzo, -0.244) is hurt slightly more than he is (-0.238),
  so he is **2nd of 26**.

The two `else float("nan")` guards return "not a number" instead of dividing by zero:
the first when there are fewer than two deltas (no spread can be computed), the
second when the spread is exactly zero.

**Why this matters more than the headline.** If switching worked on everyone, the
finding would be a cliche. The code shows it does not: only 14 of 26 are hurt and the
average penalty is negligible. Some handlers do clearly better against it (Kendrick Perry
+0.349, Trent Forrest +0.140). What survives is narrower and more useful: the subject is
about 1.75 standard deviations from the average and the second-most-affected of 26.

The printed "honest reading" is chosen by the code from these numbers - for example the
"extreme case" sentence only appears if the z-score is -1.5 or lower and his rank is in
the top three.

### The noise warning

```python
typical_se = mean([points_per_pick_se(num(row, "handler_ppp"), ..., num(row, "handler_total_picks"))
                   for row, _ in peer_rows_and_deltas])
```

Each delta is itself an estimate built from only 30 to about 110 picks, and it carries
sampling noise: typically **0.11 PPP** (his own: 0.09). That is the same size as the
0.12 spread of deltas across handlers. So part of what looks like a difference between
handlers is just noise, and **the z-score overstates how unusual he is**. The script
prints this warning right under the z-score instead of leaving it for a footnote.

`ml_analysis/ml_project.py` (Model 2) quantifies it with a shrinkage estimate: roughly
13% of the spread between handlers looks real and 87% noise, which pulls his -0.238 down
to about -0.07 (a plausible range of -0.16 to -0.02). The direction of the effect is
supported; its size is much less certain than the raw figure suggests. See
`ml_analysis/CODE-EXPLAINED.md` for how that is done.

### What the function returns

```python
return {
    "worst": worst_coverage, "best": best_coverage,
    "reliable_ppp": reliable_ppp_by_coverage, "picks": picks_by_coverage,
    "spread": ppp_spread, "h0_rejected": h0_rejected,
    "peer_n": n_peers, "peer_n_hurt": n_handlers_hurt,
    "peer_mean_delta": mean_delta, "peer_std_delta": std_delta,
    "subject_delta": subject_delta, "subject_z": subject_z_score, "subject_rank": subject_delta_rank,
}
```

A dictionary with every figure later steps need. Steps 3C, 3D, 4 and 5 read from it, so
no number is ever recomputed or retyped.

---

## 11. Step 3C: why it happens

A number without an explanation is a coincidence. This function looks for the mechanism.
It prints five tables, each limited to the coverages with at least 20 picks.

```python
def tag(cov):
    return "  <- worst" if cov == worst_coverage else ("  <- best" if cov == best_coverage else "")
```

A tiny function defined *inside* another function: it adds `<- best` or `<- worst` at
the end of a table row. It is only needed here, so it lives here.

**3C.1 - What he does with the ball.** For each coverage, the share of his picks that end
in him shooting, passing, assisting, turning it over, or scoring (all produced by
`coverage_rate()`).

**3C.2 - Shot profile.** How often he takes twos versus threes and how often each goes in.

**3C.3 - Passing quality.** Assist rate, assists to the screener, and "assist
opportunity" rate (chances created whether or not they were converted).

**3C.4 - Where the screen is set.** His PPP in the middle of the floor, on the wing, and
on a step-up screen (only locations with 20+ picks are shown).

**3C.5 - Is the gap just noise?** The Wilson 95% interval on the score rate for each
coverage. The script then checks mechanically whether the "worst" interval lies entirely
below the lowest end of all the others and prints the matching sentence.

### What the function found

Four measurements, all from the same row of data, all pointing the same way:

| Measure | vs under | vs over | vs switch |
|---|---|---|---|
| Shoots on (of his picks) | 45.4% | 42.0% | **28.8%** |
| Passes on | 47.1% | 50.8% | **64.9%** |
| Two-point shooting | 81.0% | 66.7% | **31.8%** |
| Turnovers | 6.7% | 10.4% | **12.6%** |

Against a switch he shoots less, passes more, converts far worse, and loses the ball
more often. The score rate tells the same story: 10.8% against a switch (95% range 6.3%
to 18.0%) versus 27.1% over (23.2% to 31.5%) and 34.5% under (26.5% to 43.4%). The
switch interval sits entirely below the others, so the gap is not a small-sample
illusion. (Two-point shooting against a switch is on few attempts, which the conclusions
say.)

### The inconvenient detail that is kept

His **assist** rate barely changes (17.1% versus 17.6%), and his assist-*opportunity* rate
actually **rises** to 34.2% against a switch - his highest. That complicates a clean
story: the switch does not seem to break his vision; he still creates good chances. They
are simply converted less often. Including it changes the advice for his own team - the
fix is better finishers, not asking him to do more - so leaving it out would have made the
analysis less useful, not cleaner.

---

## 12. Step 3D: the raw position data

Everything so far used pre-summarised spreadsheets. This function goes to the raw
event and tracking files for one game, as a check that the season result is not just a
quirk of how the numbers were summarised. If the subject is in no tracked game, it prints
a one-line notice and returns `None`.

### The game and the picks (3D.1, 3D.2)

The game is chosen by `pick_deep_dive_game()`: **184439**, Real Madrid vs Lenovo Tenerife.
Its subject id is `59122`. The script lists every one of his direct picks in that game -
period, clock, coverage, location, region and outcome tags - so a reader can audit single
plays instead of trusting aggregate maths. He handled 58 picks as the ball handler, 38 of
them direct.

A short per-coverage table follows (over 24 picks, under 10, switch 4). It counts the
picks whose outcome tags include FGM or TO. Those tags describe the rest of the
*chance*, not one shot, so several picks can share one basket: the 18 FGM-tagged picks
come from only 8 distinct chances, while he made 11 of 17 shots in the game (3D.3). The
script prints that note under the table. It is titled "tiny sample - mechanism, not
proof" on purpose: one game cannot confirm anything statistically.

### The shots (3D.3)

Prints each of his 17 shots with the shot type, distance, whether it was a three, the
tracking-measured distance to the closest defender, and whether it went in. His average
closest-defender distance is **5.26 ft**, against **4.38 ft** for all shots in the ten
games (`league_mean_defender_distance()`) - on average the nearest defender is about
0.9 ft farther away from his shots than from a typical shot. With 17 shots from one
game, that is a detail to note, not a conclusion.

### Reading the tracking file (3D.4)

```python
with gzip.open(tracking_path, "rt", encoding="utf-8") as fh:
    for raw_line in fh:
        frame = json.loads(raw_line)
```

`gzip.open` reads a compressed file without unzipping it to disk first. `"rt"` means
"read as text." The important part is `for raw_line in fh`: it reads **one line at a
time**, uses it, and discards it before reading the next. The alternative - loading the
whole file - would hold hundreds of megabytes in memory. This is called **streaming**:
memory use stays flat however big the file gets. Each line is one 25 fps snapshot; this
game has 154,021 of them.

**Only trusting positions the software actually saw.**

```python
is_detected = bool(player.get("isDetected")) and speed is not None
if is_detected and player_id is not None:
    detected_speeds_by_player[player_id].append(speed)
```

This is the most consequential decision in the file. Every position record carries a flag
called `isDetected`: 1 if the software genuinely saw the player in that video frame, 0 if
it estimated his position from surrounding frames. The exploration script
`analysis/analyze.py` measured what the difference is worth: seen positions average
**0.84 ft** of error, estimated ones **4.36 ft** - five times worse. The blended average
of 1.52 ft hides this completely. For any measurement about speed, only the directly
detected readings are used. That line collects them for every player on the floor, not
just the subject, so he can be ranked against the others.

**Filtering out teleporting.**

```python
position_xy = player.get("xyz")
...
step_distance = math.hypot(position_xy[0] - subject_previous_position[0],
                           position_xy[1] - subject_previous_position[1])
if step_distance < MAX_STEP_FT:
    subject_distance_covered_ft += step_distance
```

`math.hypot` measures the straight-line distance between two points (Pythagoras): how far
he moved between one snapshot and the next. Any step of 2 feet or more is ignored. At 25
snapshots a second, 2 feet per snapshot would be 50 feet per second - about 34 mph, which
no basketball player does. Such jumps happen when the software loses a player and
re-finds him elsewhere.

```python
if not subject_seen_this_frame:
    subject_previous_position = None
```

If he is off the floor or untracked in a snapshot, the "previous position" is forgotten.
Otherwise, when he returned, the script would measure a step across the gap. Most such
steps would be thrown out by the 2 ft rule above, but a short gap could slip through as
a fake step of movement. Forgetting the position closes that loophole.

**What it measures.** Frames with a position for him: **50,192** (33.5 minutes of
presence). Distance covered: **11,175 ft**. Speed from detected readings only: mean
5.76 ft/s, 95th percentile 13.49 ft/s, "top speed" (the 99.9th percentile, which is safe
from freak readings) 19.62 ft/s.

**Ranking him against the floor.**

```python
p95_speed_by_player = {pid: percentile(speeds, 0.95) for pid, speeds in detected_speeds_by_player.items()
                       if len(speeds) > MIN_SPEED_SAMPLES}
n_players_slower = sum(1 for p95 in p95_speed_by_player.values() if p95 < subject_p95_speed)
speed_rank = n_players_ranked - n_players_slower     # 1 = fastest
```

For every player with more than 5,000 detected readings (which filters out anyone who
barely played), find the 95th-percentile speed. Count how many are strictly slower than
the subject; his rank is the group size minus that. Result: he ranks **18th of 23**, and
22% of the others are slower. If he had too few readings to be ranked, the script says so
and returns `None`.

The printed interpretation depends on the number: if 33% or fewer players are slower than
him, he is in the slowest third and the text says the finding is consistent with a
physical reason why a switch works - it removes the screen advantage and asks him to
beat a bigger defender one-on-one. Otherwise it says the tracking data gives no support to
a speed explanation. Either way the text adds that **one game is thin evidence**, a hint
and not a proof.

The function returns a small dictionary (`game_id`, `rank`, `n_players`, `percentile`,
`p95`) for Step 5 to quote, or `None`.

---

## 13. Step 4: the text charts

The text charts are just arithmetic turned into repeated characters. Every number in
them comes from the Step 3B findings; this step only re-presents them. If the subject is
not the default player, it first prints a notice (section 17).

### 4.1 The bar chart

```python
axis_blocks = 46
axis_max = max(1.15, math.ceil(max(reliable_ppp_by_coverage.values()) / 0.05) * 0.05)
block_value = axis_max / axis_blocks
...
print("  %-*s |%-*s %.3f  (n=%.0f)" % (label_width, cov, axis_blocks, "#" * int(round(ppp / block_value)), ppp, picks_by_coverage[cov]))
```

The axis is 46 characters wide and runs from 0 up to a round number above the best PPP
(here 1.20), so each `#` is worth about 0.026 points per pick; the script prints that
figure. Two extra rows made of dots show his season average and the peer average for
reference. `%-*s` means "pad to a width that is given as an argument", which is how the
labels stay aligned whatever the coverage names are.

The ruler under the bars comes from `ascii_axis_ticks()`, which places each number
label at the exact column of its value and skips any label that would overlap the
previous one. Because bars and ruler use the same scale, every tick sits under the
column it names.

### 4.2 Usage versus vulnerability

A short table of how often each coverage is used against how well it works for him, with
an assessment: the coverage he beats is a "GIFT to him", the one that stops him a
"SOLUTION", the others "neutral". The sentence above it is assembled from the data, so
it says "only" in front of the percentage when the worst coverage really is used less
often than the best one.

```python
def ascii_scatter(points, x_max, y_top, y_bottom, y_step, cell_pct):
```

draws a small scatter plot: usage on the horizontal axis (one column is 2 percentage
points), his PPP on the vertical axis (one row is 0.05 PPP). Each coverage appears as its
first letter. It computes its own scale from the data, and two points in the same cell
are drawn as `*`. The note "The exploitable gap: S sits low and to the left. It works,
yet it is used on only 16.7% of his picks (over: 64.9%)." is printed only when the worst
coverage is used less than the best and within 5 points of the least used one; both
percentages are computed.

### 4.3 The shot map

```python
grid_col = int(round((shot_x + HALF_COURT_FT) / HALF_COURT_FT * (COURT_WIDTH - 1)))
grid_row = int(round((shot_y + HALF_WIDTH_FT) / (2 * HALF_WIDTH_FT) * (COURT_HEIGHT - 1)))
```

`court_grid` is a rectangle of blank spaces, 19 rows of 52 characters, like graph paper.
For each shot, the real court position (in feet) is converted into a grid square. The
court runs from -47 to 0 feet lengthwise, so `(x + 47) / 47` turns that into a fraction
from 0 to 1, and multiplying by the grid width gives a column; the same idea gives the row.
The script writes `O` for a basket and `x` for a miss, `*` if both landed in the same
square, and an `H` for the hoop on the middle row. A shot beyond the centre line or the
sideline is drawn on the nearest edge and counted in a note instead of being silently
dropped.

All 17 of his shots come from the one tracked game he appears in, and the last line says
so: "17 shots from 1 of the 10 tracked games (184439), 11 made (64.7%)." Fourteen of the 17
are 10 to 20 ft from the hoop, one is at the rim, and two are threes - mostly mid-range
jumpers, but from a single game that is an illustration, not a season profile.

---

## 14. Step 5: the conclusions

Mostly printing, but several parts do real work. Everything is built from the Step 3
findings, so the text cannot drift from the numbers. This is also the longest function in
the file (roughly 255 lines).

### 5.1 The verdict

If `findings["h0_rejected"]` is true it prints that H1 is supported and H0 rejected;
otherwise the opposite. It then lists his PPP for each reliable coverage with a verdict
word chosen by comparison:

```python
if league_best_mark is not None and ppp >= league_best_mark - 1e-9:
    verdict = "the best of any peer against any coverage"
elif ppp >= peer_avg_ppp:
    verdict = "above the %.3f peer average" % peer_avg_ppp
else:
    verdict = "below the %.3f peer average" % peer_avg_ppp
```

The `- 1e-9` is a tiny tolerance: two numbers that should be equal can differ in the
17th decimal place, and the check must not be fooled by that. Because the peer group
includes him, "the best of any peer" can be his own mark - 1.160 against "under" is the best
anyone posts against any coverage. It ends with "the 0.484 PPP gap is 3.2 times the
decision threshold".

### 5.2 The mechanism

Six numbered points that read the Step 3C and 3D results: the shot rate falls, the pass
rate jumps, two-point shooting drops, threes become a bigger share, turnovers rise, and
(if tracking was available) his speed ranks 18th of 23. Each uses `fmt_pct()` so a
missing figure prints as `n/a` instead of crashing. The most-used coverage other than the
best and the worst one - here `over` - is treated as his "default", and the other two are
compared with it.

The "nuance" paragraph checks whether the worst coverage really is where his
assist-opportunity rate peaks, and words the sentence to match. It ends with
"(Association, not proof of cause.)" - these are patterns in observational data, and the
text says so.

### 5.3 Scouting report and what it is worth

The primary instruction depends on the worst coverage: for a switch, "switch every
on-ball screen involving Huertas"; for anything else, defend with that coverage. The
"do not" line names the best coverage. A secondary tip appears only when at least two
screen locations have 20+ picks and the busiest one is not also the weakest: he produces
0.950 PPP on middle screens, which are 77.6% of his volume, but only 0.716 on step-up
screens.

```python
cov_picks_per_game = picks_by_coverage[cov] / games_played
ppp_gain = reliable_ppp_by_coverage[cov] - reliable_ppp_by_coverage[worst_coverage]
points_saved = ppp_gain * cov_picks_per_game
```

This turns a statistical finding into a number a coach can act on. He runs 24.6 direct
picks per game (664 divided by 27 games). For every coverage other than the worst one,
the gain from switching those picks instead is *picks per game x the difference in
efficiency*:

- the "under" picks: 4.4 x (1.160 - 0.676) = 2.1 points per game
- the "over" picks: 16.0 x (0.907 - 0.676) = 3.7 points per game

Total: **about 5.8 points per game**. Note that it does not multiply by all 24.6 picks:
there is no gain on picks that are already switched, and the gain differs depending on
what the defence was doing before.

The script then compares this with how close the ten sample games were (the margins come
from `official_scores()`): decided by 8.9 points on average, five of them by 5 points or
fewer. And it lists four caveats printed in full: he will adapt, switching has costs this
offence-only data cannot price, the worst coverage was chosen after looking at the same
data (selection bias), and the shrinkage estimate in `ml_analysis` makes the figure best
read as an **upper bound**.

### 5.4 to 5.7

- **5.4** - the counter-adjustments his own team could make (re-screen after the switch,
  use him as the screener, put better finishers where he creates chances, attack early).
- **5.5** - roster and recruitment relevance, including the idea of "PPP spread across
  coverages" as a scouting metric.
- **5.6** - limitations, stated plainly: offence-only data; 111 picks is enough for
  direction but not a precise number; labels come from a model, not a coach; the effect is
  **not** league-wide; sampling noise is as large as the spread across handlers; ice
  (2 picks) and blitz (1 pick) cannot be judged; and 293 of 327 season games are included.
- **5.7** - next steps for extending the analysis.

---

## 15. How it all gets kicked off

The end of the file:

```python
def main():
    if not os.path.isdir(MATCHES):
        raise SystemExit("data folder not found: %s" % os.path.abspath(MATCHES))
    step1_objective()
    step2_data_audit()
    subject, peer_group, peer_avg_ppp = step3a_context()
    findings = step3b_coverage(subject, peer_group, peer_avg_ppp)
    step3c_mechanism(subject, findings["worst"], findings["best"])
    tracking = step3d_tracking(findings["worst"])
    step4_visuals(subject, findings, peer_avg_ppp)
    step5_conclusions(subject, peer_group, peer_avg_ppp, findings, tracking)


if __name__ == "__main__":
    main()
```

This is the whole program in about a dozen lines. Read top to bottom, it is the same list
as section 1. It first checks the data folder exists and, if not, stops with a readable
message instead of a confusing error.

Notice how results flow between steps. `step3a_context()` hands back three things, caught
in `subject`, `peer_group` and `peer_avg_ppp`. Those are passed into `step3b_coverage()`,
which hands back one dictionary, `findings`. Step 3D hands back a small result
(`tracking`) or `None`. Nothing is stored in a global pile: each function receives
exactly what it needs and returns exactly what it produces. That is what lets you read one
function without holding the others in your head.

The `if __name__ == "__main__":` line means: **"only run `main()` if this file was
launched directly."** If another script imports this file just to borrow a setting or a
helper, that import does not trigger the whole analysis. This is exactly what the chart
script relies on.

---

## 16. The chart script

`docs/make_charts.py` is separate from the analysis, deliberately. The analysis needs no
extra software; only the charts need matplotlib. Keeping them apart means the analysis
still runs on a bare Python install.

```
python docs/make_charts.py                    # writes docs/images/*.png
python docs/make_charts.py --out some/folder  # preview without touching the docs images
```

It writes seven PNG charts: coverage efficiency, usage versus value, league context,
the peer check, the mechanism, the shot map, and league-wide shot value by court zone.
Files with the same names are **overwritten**, so use `--out` to try a change safely.

### It borrows from the analysis script

```python
spec = importlib.util.spec_from_file_location("acb_project", path)
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)
```

The chart script loads `analysis/project.py` by its file path and calls it `P`. Because of
`if __name__ == "__main__"`, loading it only defines the settings and helpers - it does
not run the analysis. So the charts use the **same** peer group, thresholds, subject and
file readers as the report: `P.PEER_MIN_PICKS`, `P.subject_row`, `P.load_events`, and so
on. The two scripts cannot disagree about who is a peer or which coverages are reliable.
`gather()` computes every number the charts quote once, into a single dictionary, and
every title and caption is built from the data when the script runs.

### Drawing without a screen

```python
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
```

`matplotlib.use("Agg")` tells the library "do not try to open a window, just write image
files." Without it, the script would fail on a machine with no display. The order
matters: that line must come before importing `pyplot`. If matplotlib is not installed,
the script stops with the exact install command.

### One colour language

```python
C_GOOD = "#c0392b"     # red    - dangerous for the defence (his best coverage)
C_MID = "#7f8c8d"      # grey   - neutral
C_STOP = "#27ae60"     # green  - the defensive solution (his worst coverage)
```

Those `#` codes are colours in hex. Defining them once means red always means the same
thing: the coverage that is good for him. `role_colour()` picks the colour from the
coverage's role - best, worst or neither - not from its name.

### Drawing a basketball court

`draw_court()` draws one half court from real dimensions in feet: the outer boundary, the
paint, the hoop (5.25 ft from the baseline), a backboard, the free-throw circle, and a
three-point line made of two straight corner segments (21.65 ft from the centre) joined
to an arc of radius 22.15 ft around the hoop. The corner lines are cut off exactly where
the arc starts, so it is one continuous line. Using real dimensions means the shots land
in the right places when plotted on top.

### Converting tracking coordinates onto the court

```python
shots.append({"x": raw_y, "y": raw_x + P.HALF_COURT_FT, ...})
```

The raw data measures from the **centre** of the full court, with the attacked basket on
the negative side. The drawn court measures from one **baseline**, standing upright.
Adding 47 shifts the length into that frame, and the two axes swap (across the court
becomes the horizontal direction). Getting these two lines wrong would put every shot in
the wrong place, so this is exactly the kind of thing to check against a known value
before trusting the picture. The shot map also counts any shot that falls outside the
drawn area in its caption, rather than dropping it.

### Saving

```python
fig.savefig(out_path, dpi=150, bbox_inches="tight", facecolor="white")
plt.close(fig)
```

`dpi=150` sets the resolution - sharp enough to print. `bbox_inches="tight"` trims the
surrounding whitespace. `facecolor="white"` forces a white background, so the images look
right in a PDF. `plt.close(fig)` releases the memory; without it, many charts in one run
gradually eat memory.

---

## 17. Analysing a different player

Change two lines near the top of `analysis/project.py`:

```python
SUBJECT = "Marcelinho Huertas"
SUBJECT_TEAM = "Lenovo Tenerife"
```

Use the exact spelling of the `player_name` column in the picks spreadsheet. Step 3A
prints the 26 handlers with 250+ picks to choose from. `SUBJECT_TEAM` picks the right
row for a player who changed club, and the script stops with a readable message listing
the teams it did find if the pair does not match.

What follows automatically:

- Every number is recomputed. The "why this subject" paragraph, ranks, peer averages, best
  and worst coverage, the savings estimate and the chart axes all come from the data.
- A player needs at least **two coverages with 20+ picks** for the main test; otherwise
  the script stops and says why.
- Steps 3D and 4.3 need event and tracking data, which exists for ten games only. If the
  player is not in those games they skip themselves with a one-line notice.

What does **not** follow automatically: the *wording* of steps 4 and 5 and the chart
titles was written for the default subject, whose best coverage is "under" and worst is
"switch". Phrases such as "falls" or "rises" may not suit another player. So
`narrative_notice()` prints a warning at the start of steps 4 and 5 telling you to
re-read each sentence before using it. The chart script prints the same kind of notice.

---

## 18. Common questions

**Why no pandas? Everyone uses pandas.**

Pandas would make some of this shorter. But it is an extra install, it changes between
versions, and this dataset is small enough not to need it. Using only the standard
library means the script runs on any Python 3 installation, now or in five years. For a
project meant to be read and re-run by other people, that is worth more than brevity.

**Why does the script print so much?**

Because the printed output *is* the deliverable. It is not a program that computes an
answer for something else to use - it produces a report that a human reads. If you want
it saved, redirect it: `python analysis/project.py > my_report.txt`.

**Could this be shorter?**

Yes, considerably. But most of the length is comments, the data-quality checks and the
printed explanations, and those are what make the result believable. A short version
would give the same headline numbers with none of the evidence that they are right.

**What is the single most important line?**

```python
is_detected = bool(player.get("isDetected")) and speed is not None
```

It keeps only the position readings the software genuinely saw. Without it, every speed
figure would be blended with estimates that are about five times less accurate, and the
tracking hint about his speed would be unreliable.

**Why does it keep saying "a hint, not proof"?**

Because the evidence is uneven. The coverage numbers come from a whole season (111
picks against the worst coverage), but the tracking evidence is one game, and the shot
map is one game. The conclusions are written to be read with that in mind.

**What would be worth improving?**

Three things. `step5_conclusions()` is the least readable function because of its length,
and could be split into one function per sub-section. The wording of steps 4 and 5 is tied
to the default subject; a version that wrote its own sentences for any player would need
more logic. And there are no automated tests: the helper functions are verified by the
fact that the score-rebuild check comes out exact and by repeated runs, which is good
evidence but not the same as a test.

---

## Where to go next

| You want to... | Read |
|---|---|
| run the script | `../analysis/GUIDE.md` |
| see the findings with charts | `DOCUMENTATION.md` |
| understand the processing decisions | `../analysis/HOW-IT-WORKS.md` |
| see how every script fits together | `SCRIPTS-OVERVIEW.md` |
| read the machine-learning side | `../ml_analysis/CODE-EXPLAINED.md` |
| read the code itself | `../analysis/project.py` - it has comments throughout |

Having read this document, opening `project.py` should feel like re-reading something
familiar rather than meeting it cold.
