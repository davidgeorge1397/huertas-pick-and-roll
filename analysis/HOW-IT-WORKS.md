# How the Data Was Processed

This page describes what the raw data looked like, what I did to it, what I decided
and why, and where I got it wrong. You don't need to know how to code.

If a word is unfamiliar, `GLOSSARY.md` explains every term in the project. The short
list below covers the ones used on this page.

---

## Terms used on this page

**About the game**

| Term | Meaning |
|---|---|
| Screen (also called a pick) | A teammate stands in the path of the defender guarding the ball. The defender runs into him and loses a step. |
| Ball handler | The player with the ball, who uses the screen. |
| Screener | The teammate who sets the screen. |
| Direct pick | The data provider's own flag. The screen ended with a shot, an assist chance or a foul by the handler or the screener right after the screen. That is about half of all pick events (counting every event roughly doubles the number). The season tables count only direct picks, so this project does too. |
| Coverage | How the defence chose to handle the screen: **over** (chase over the top), **under** (cut behind), **switch** (the two defenders trade who they guard), **ice** (refuse the screen and force him sideways), **blitz** (both defenders attack the ball at once). |
| Mismatch | What a switch can leave behind: a small guard marked by a big man, or the other way round. |

**About the measurements**

| Term | Meaning |
|---|---|
| Points per screen (PPP, "points per pick" in the report) | Each time he uses a screen, how many points his team scores on average. It counts his own shot, a pass that leads to a teammate scoring, and turnovers that produce nothing. |
| Shooting percentage (FG%) | Made shots divided by attempted shots. It is not the main metric here, because a percentage can't compare a two-pointer with a three-pointer. |
| Assist | A pass that directly leads to a teammate scoring. |
| Assist opportunity | A pass that should have scored: the teammate got a good open look and missed. The difference between these two matters in Stage 6. |
| Turnover | Losing the ball without getting a shot off. |

**About the method**

| Term | Meaning |
|---|---|
| Hypothesis | A specific claim written down before looking at the answer. |
| Threshold | The line, agreed in advance, that separates a real effect from noise. Here it is 0.150 points per screen, fixed before any numbers were computed. |
| Sample size | How many events a figure rests on. Small samples give unstable numbers. One screen that happens to go in reads as 100%. |
| Correlation | How strongly two things move together, from -1 to +1. 0 means unrelated. Volume and efficiency correlate at only 0.38 here, which is weak. |
| Standard deviation | How scattered a set of numbers is. "1.75 standard deviations below the group average" means unusually far below everyone else. Part of that distance can be luck (see Part 6). |
| Outlier | A value far from the rest of the group. The whole finding depends on Huertas being one. |
| Percentile / ranking | Position within a group. "18th of 23 for speed" means 17 players were faster. |
| Ground truth | An outside fact you can check the data against, instead of checking the data against itself. Here it is the official final scores. |

**About the data and the code**

| Term | Meaning |
|---|---|
| CSV | A plain-text spreadsheet file, the kind Excel opens. |
| JSON | A plain-text format for structured, labelled data. |
| Compressed / gzip (`.gz`) | The file is squashed to save space and has to be unpacked as it is read. One game is 30-44 MB compressed and about 150 to 215 MB unpacked. |
| Frame / snapshot | One record of where every player was standing at one instant. This data has 25 per second, roughly 120,000 to 175,000 per game. |
| `isDetected` | 1 when the software saw the player in that frame, 0 when it guessed his position. This matters a lot (see Decision 4). |
| Extrapolated | A guessed position, as opposed to an observed one. |
| `predError` | The software's own estimate of how wrong a position might be, in feet. |
| `bhrDefType` | The raw field name for "ball handler defender type", which means the coverage the defence played. It is the most important field in the project. |
| Feet per second (ft/s) | The speed unit in the tracking data. |
| Streaming | Reading a huge file one line at a time and dropping each line after use, instead of loading the whole file into memory. |
| Script | A file of code you run. Here that is `analyze.py` (the first look around) and `project.py` (the final analysis). |

---

## Part 1: What the raw data looks like

### The season spreadsheets

These are ordinary CSV files, one row per player per season. What's unusual is the
width. The screens file has roughly 700 columns. A single row contains things like:

```
handler_total_picks              664
handler_ppp                      0.914
handler_picks_vs_switch          111
handler_points_per_pick_vs_switch  0.676
handler_fg2_pct_vs_under         0.810
...and ~695 more
```

This is why the project was possible. A normal box score tells you "Huertas scored 14
points". This file tells you how he did when the defence switched and how he did when
they went under the screen. Ordinary statistics can't separate those.

### The event files

There is one big file per game. Inside are 20 lists: one for shots, one for passes,
one for screens, and so on. Here is one real screen, as it is stored:

```json
{
  "id": "pick-114243-1-0",
  "period": 1,
  "gameClock": 572.4,
  "ballhandlerId": 59214,
  "screenerId": 18503,
  "bhrDefType": "over",
  "locationType": "stepUp",
  "bhrOutcomes": ["PASS", "TO"],
  "direct": true
}
```

In English: early in the first quarter, player 59214 used a screen from player 18503.
The defender chased him over the top, and the play ended in a pass that was turned
over.

`bhrDefType` ("ball handler defender type") is the field the whole project rests on.
It is the defence's choice, recorded automatically on every screen.

### The position files

These are compressed. There is one line per snapshot, 25 snapshots per second, and
120,000-175,000 lines per game. One line, trimmed:

```json
{
  "frameIdx": 832,
  "period": 1,
  "homePlayers": [
    {"playerId": 59180, "xyz": [-15.03, 2.55, 0.0], "speed": 6.51,
     "predError": 4.55, "isDetected": 0, "jersey": "8"}
  ]
}
```

In English: at snapshot 832, player 59180 was 15 feet to one side and 2.5 feet up from
the centre of the court, moving at 6.5 feet per second. The software didn't actually
see him in that frame. It guessed, and it thinks it could be off by 4.5 feet.

The last two fields (`predError` and `isDetected`) matter a lot. More on that below.

---

## Part 2: Checking the data before trusting it

I did this before any analysis. Data that looks tidy isn't necessarily correct.

### Check 1: Read the known issues file

The dataset ships a file called `KNOWN_ISSUES.md` where the publisher lists the flaws
in their own data. Three of the warnings changed how I wrote the code:

1. "Compute team scores from shots and free throws, not from `chances.ptsScored`." One
   points field is unreliable, so I never used it.
2. "A few players carry two ID numbers." This affects 9 people (18 rows). Counting them
   as two people would be wrong.
3. "Picks aggregates count direct picks only." If you count raw screens you get roughly
   double, and any comparison breaks.

If I had skipped this file, the numbers would have been wrong with no sign of it.

### Check 2: Players who were traded

Some players changed clubs mid-season. The data gives them one row per club plus a
third row labelled `"total"`. If you add up all the rows, those five players are
counted twice. I filtered out every `"total"` row before any sum.

### Check 3: Do the parts add up?

The screens file gives each player a total number of screens, and it also breaks the
total down by coverage. I added both up over every player in the file:

```
22,085 total picks league-wide
22,083 when summed across the five coverages
= 99.99% accounted for
```

That leaves two picks unaccounted for out of 22,085. The breakdown columns agree with
the totals.

### Check 4: Check against the real scores

The first three checks compare the data with itself. That isn't enough, so I also
checked it against the real world.

Using only the tracking-derived events, I added up every made shot and free throw for
both teams in all ten detailed games. Then I compared the result with the official
final scores.

All ten matched exactly. For example, game 184439 came out Tenerife 95, Real Madrid 90,
which is the real result.

This is the most important check in the project. It shows the event data reproduces
the official scores exactly in these ten games. Without it, every number after this
would just be a claim.

---

## Part 3: The decisions I made, and why

Processing data means making choices. These are mine.

### Decision 1: Measure points per screen, not shooting percentage

Shooting percentage can't compare a two-pointer with a three-pointer. Someone shooting
40% on threes scores more than someone shooting 45% on twos, but the percentages make
the second player look better.

So everything is points per screen: total points scored divided by the number of
screens. A three counts as three.

### Decision 2: Set the bar before looking at the answer

Before running anything I wrote down this rule: I would only call it a real effect if
the gap between his best and worst coverage was more than 0.150 points per screen.

I did this because if you look first and choose the threshold afterwards, you can
always find something. Deciding first means the data is able to say no. The gap came
out at 0.484, well past the bar. It could have come out at 0.05, and then I would have
had to report that.

### Decision 3: Throw away small samples

Opponents played "ice" coverage against Huertas twice all season, and "blitz" once. I
could compute a number for those, but it would mean nothing. One screen that happens
to go in reads as 100%.

I set a minimum of 20 screens and left out anything below it. The report says clearly
that we don't know how he handles those two coverages.

### Decision 4: Only trust positions the software actually saw

Remember `isDetected` from the position data. It is 1 when the software saw the player
and 0 when it guessed from the frames around it.

I measured the difference:

| | Average error |
|---|---|
| Actually seen (`isDetected` = 1) | 0.84 feet |
| Guessed | 4.36 feet |

The guessed positions are five times worse. 4.36 feet is about the difference between
a defender being in someone's face and being nowhere near them, so guessed positions
are no use for speed or distance.

The average over all positions is 1.52 feet, which hides this completely. For every
physical measurement I used only the seen positions.

### Decision 5: Filter out impossible movement

The raw speed data claims a top speed of 39 feet per second. That is 27 mph, close to
the fastest sprint ever recorded for a human. It comes from the software briefly
losing a player and finding him somewhere else, which looks like teleporting.

When I measured distance covered, I ignored any jump of 2 feet or more between
consecutive snapshots (that would be 50 ft/s or faster). Without this filter the
distance totals are wrong.

### Decision 6: Read the file a line at a time

A position file is 30-44 MB compressed and about 150 to 215 MB unpacked. Loading it all
into memory would be slow and might not fit.

Instead the script reads one line, uses it, drops it and reads the next. Memory use
stays small however big the file is. The same code would handle a full season.

---

## Part 4: What I did, in order

### Stage 1: Look around (script: `analyze.py`)

I knew nothing about the data, so I started by exploring it. How many games are there?
How accurate is it? Which shots are worth the most? Does anything check out?

A few things came out of this:
- The lowest-value court zone is the mid-range two, at 0.81 points per shot. Teams
  still take about 4,000 of them.
- An open shot is worth 0.40 more points than a heavily contested one.
- The floater was the lowest-value shot type in the ten tracked games, at 0.535 points
  per shot on only 71 attempts.
- The dataset's own "shot quality" rating works. If you sort shots into ten groups by
  that rating, the scoring rises steadily from 19.6% to 82.6%.

The most useful thing I noticed was that the screens file records how the defence
played each screen. Most data doesn't, and it suggested a real question.

### Stage 2: Find a subject worth studying

I didn't start from a famous player. I searched all 314 player-team rows of the screens
table for someone whose results might depend on the defensive scheme, and checked that
the player had enough screens to matter.

Huertas came out top in both volume (664 screens) and efficiency (0.914 points per
screen). I checked whether that combination is normal, and it isn't. Across the 26
busiest handlers, volume and efficiency are only weakly related (correlation 0.38). So
leading both lists is unusual.

That made the question clearer: is he unstoppable, or does it depend on how he is
defended?

### Stage 3: Test it (script: `project.py`)

I split his 664 screens by what the defence did:

| Defence's choice | Screens | Points per screen |
|---|---|---|
| Went under | 119 | 1.160 |
| Went over | 431 | 0.907 |
| Switched | 111 | 0.676 |

The gap is 0.484, more than three times my threshold. Against a switch he drops below
the 0.715 average for a busy handler.

### Stage 4: Try to disprove it

This stage is easy to skip, and it is one of the most important.

If switching really stops ball handlers, it should stop all of them. So I ran the same
split for all 26 busy handlers.

Mostly it doesn't. Only 14 of 26 are worse against a switch. The average penalty across
the group is just 0.024 points. Two players are clearly better against it (Kendrick
Perry gains 0.349).

So "switch everything" is not a general rule, and the report says so. What is left is
narrower. Huertas is an outlier, 1.75 standard deviations below the group average and
the second most affected of the 26. That is a fact about him, and that is why it works
as a scouting instruction. Part of that distance is luck, because each handler's switch
figure rests on only about a hundred screens. See Part 6.

### Stage 5: Work out why

A number with no explanation could be a coincidence. Three pieces of evidence point the
same way. They all come from the same player's screens and one tracked game, so they
support each other but don't prove it three separate times.

- **He stops attacking.** His shot rate falls from 42-45% to 28.8%, and his pass rate
  rises to 64.9%.
- **He can't finish.** His two-point shooting falls from 81% against under to 31.8%
  against a switch. That is a collapse, not a wobble.
- **He may not have the speed to beat the mismatch.** In the raw position data, using
  seen positions only, his top-end speed ranks 18th of the 23 players tracked in that
  game. A switch asks him to beat a bigger defender one-on-one, and this suggests he
  has little speed to do it with. It is a single game, so it is a hint and not proof.

### Stage 6: The detail that complicates the story

His assist rate does not drop against a switch. It is 17.1%, against 17.6% versus
under. His assist-opportunity rate actually rises to 34.2%, which is his highest
against any coverage.

So the switch doesn't stop him seeing the pass. He still creates good chances, but they
get converted less often, because the offence is running through less reliable
finishers.

I could have left this out, because it muddies a clean headline. But it is true, and it
changes the advice. Tenerife's fix is better shooters in those spots, not asking
Huertas to do more.

### Stage 7: Put a number on it

A finding nobody can act on isn't much use. He runs 24.6 screens a game, 16.0 of them
defended over and 4.4 defended under. If those were switched instead:

| | Calculation | Saving |
|---|---|---|
| On the over screens | 16.0 x (0.907 - 0.676) | 3.7 points/game |
| On the under screens | 4.4 x (1.160 - 0.676) | 2.1 points/game |
| Total | | about 5.8 points/game |

Five of the ten detailed games were decided by five points or fewer. So the saving is
bigger than the margin in half the games in the sample.

---

## Part 5: Where I got it wrong

I made three mistakes. Two of them were overclaiming, and the third went the other way.

**Mistake 1: I overstated the points saved.** My first version multiplied the gain by
all 24.6 screens per game. That is wrong, because you can't gain anything on screens
that are already switched, and the gain is different for over and under. I corrected it
to two separate calculations. The figure barely moved (5.7 to 5.8), but the reasoning
is now right.

**Mistake 2: I said three close games when it was five.** I wrote "three of them
decided by 5 or fewer" from memory. When I checked, it was five of the ten (1, 3, 4, 4
and 5 points). That made my argument stronger, so checking isn't only about catching
exaggerations.

**Mistake 3: I nearly generalised.** My first draft of the peer-group check called the
switch effect "systematic". The actual numbers (14 of 26, average penalty 0.024) don't
support that. I rewrote it to say the effect is specific to him and that switching is
not a general answer.

---

## Part 6: What this can't tell you

- **Nothing about his defence.** The data covers offence only.
- **111 screens is a moderate sample.** It is enough to trust the direction, but not
  enough to rely on the exact figure. A shrinkage check in `ml_analysis` pulls each
  handler's number toward the group average by as much as its noise deserves (the
  method is called empirical Bayes). It turns his raw -0.238 into about -0.07, or
  roughly -0.02 to -0.16 depending on how much noise is assumed. The direction
  survives, and the full size is an upper estimate.
- **Coverage labels come from software, not a coach.** A soft switch and a true switch
  might be recorded the same way.
- **The 5.8 points assumes he doesn't adapt.** He will, so treat it as a best case for a
  first meeting.
- **It ignores the costs of switching,** such as mismatches elsewhere and worse
  rebounding position. This data can't price those.
- **Two coverages are unmeasured** (ice and blitz).

---

## Summary

1. Read the manual first, especially the file that lists the data's own flaws.
2. Check the data is real before analysing it. Rebuilding all ten scores exactly is
   what made the rest credible.
3. Decide what would change your mind before you look.
4. Try to disprove your own finding. Doing this turned a false general claim into a
   true specific one.
5. Explain the mechanism using several measurements, and say which ones are only hints.
6. Keep the detail that doesn't fit, such as the assist rate that didn't drop.
7. Put a number on the recommendation, then say what could make it wrong.
