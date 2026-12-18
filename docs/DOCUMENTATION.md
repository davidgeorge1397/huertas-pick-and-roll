# How to Stop the Best Pick-and-Roll Player in Spain

## Project Documentation

**Subject:** Marcelinho Huertas, Lenovo Tenerife
**Competition:** Liga ACB (Spain), 2025-2026 season
**Data source:** SkillCorner Open Data (Basketball), broadcast tracking data
**Analysis code:** `analysis/project.py`, `docs/make_charts.py`

---

## Contents

1. Summary
2. What this project set out to do
3. The data: what it is and where it comes from
4. Checking the data before trusting it
5. How the data was processed
6. The analysis, with charts
7. Conclusions and recommendations
8. Limitations: what this can't tell you
9. Where I got things wrong
10. How to run everything yourself
11. Map of the project folder
12. Glossary

---

<div style="page-break-after: always;"></div>

## 1. Summary

Marcelinho Huertas is the most productive pick-and-roll ball handler in the Spanish
ACB sample. He handled more direct screens than any other player in the data (664 over
the season). Among the 26 handlers with at least 250 of them, he also scores the most
efficiently (0.914 points per screen). Leading both lists at once is unusual.

That headline number hides a weakness. When you split his production by how the
defence chose to guard the screen, he looks like three different players:

| How the defence played it | Screens | Points per screen | Assessment |
|---|---|---|---|
| Went **under** the screen | 119 | 1.160 | Elite. The best mark of any handler-coverage pair in the sample. |
| Went **over** the screen | 431 | 0.907 | Very good. |
| **Switched** defenders | 111 | 0.676 | Below the 0.715 peer average. |

The gap between his best and worst coverage is 0.484 points per screen. That is more
than three times the 0.150 threshold I set before looking at any results. Against a
switch, the most efficient handler in the sample becomes a below-average one.

The recommendation is short: switch every screen he handles and never go under. On his
current volume that is worth up to roughly 5.8 fewer points conceded per game. That is
an upper estimate (see section 7.3). For scale, five of the ten fully tracked games in
this dataset were decided by five points or fewer.

One caveat applies throughout. This is a finding about this player, not a general rule.
Across the 26 busiest handlers in the data, switching costs the average player only
0.024 points per screen, and twelve of them are unaffected or actually better against
it. Huertas is at the extreme end of that group (second most affected of 26), although
part of that is sampling noise (section 6.4). That is what makes the finding useful as
a scouting instruction.

---

<div style="page-break-after: always;"></div>

## 2. What this project set out to do

### The question

I wanted a question with a decision attached to it, not just a description of who is
good at what. So I asked this:

> If you have to play Lenovo Tenerife next week, how do you defend Marcelinho
> Huertas? And if you are Tenerife, which coverage should you be attacking?

### How the subject was chosen

I didn't pick a player and then look for a story. I went the other way round.

The season data includes a file that records, for every screen play, what the defence
decided to do about it. Ordinary statistics can't tell you that. So I searched all 314
player-team rows for someone whose production might depend on that choice, and who
mattered enough to be worth studying.

Huertas came out top of the sample in both volume and efficiency. I then checked
whether that combination happens automatically. It doesn't. Across the 26 busiest
handlers, the link between how often a player runs screens and how well he does on
them is only moderate (correlation +0.38). So leading both lists is unusual, and it
isn't just a side effect of where I drew the sample line.

That changed the question from "is he good?" (obviously yes) to "is his production
robust, or does it depend on how he is defended?"

### The hypotheses, written down before the analysis

- **H1:** His production depends on the scheme. His efficiency changes a lot with the
  coverage, and at least one common coverage pushes him below the average of the peer
  group of busy handlers.
- **H0 (the null):** His efficiency is about the same against every coverage. He is
  coverage-proof and there is no exploitable answer.

### The decision rule, fixed in advance

I committed to this before running anything:

> Reject H0 if the gap between his best and worst coverage (each with at least 20
> screens) is more than **0.150 points per screen**. Nothing else goes into the rule.
> The peer-group check (section 6.4) is reported next to it to show how far the
> finding can be trusted.

I decided first because if you look at the data and then choose the threshold, you can
always find something impressive. Committing in advance means the data can say no. One
caution: the gap between the best and worst of several noisy estimates is biased
upwards, so clearing the threshold is evidence and not proof.

---

<div style="page-break-after: always;"></div>

## 3. The data: what it is and where it comes from

### The source

The data is **SkillCorner Open Data (Basketball)**, a free public dataset covering
Liga ACB 2025-2026.

It is broadcast tracking data. A company runs computer-vision software on ordinary TV
footage and works out where every player and the ball were, 25 times per second. There
are no sensors in the arena and no special cameras, only the television feed.

### Three layers of detail

| Layer | What it contains | How much |
|---|---|---|
| Season summaries | Three spreadsheets: shots, drives, screens | 301 to 326 rows each, up to 684 columns |
| Event records | Everything that happened, game by game | 10 games, roughly 72,000 events |
| Raw positions | Player and ball coordinates at 25 frames per second | 10 games, 344 MB compressed |

### Why the screens file made this project possible

The screens spreadsheet has 684 columns. That sounds like too many until you see what
it stores. It doesn't just say "he scored 300 points". It says how many points he
scored on screens when the defence switched, when they went under and when they went
over. It gives the same split for shooting percentage, passing, assists and turnovers.

A traditional box score can't separate those situations. This can, and the whole
project rests on that.

### What the raw records look like

Here is one real screen play, as stored:

```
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

In English: early in the first quarter, player 59214 used a screen set by player
18503. The defender chased him over the top of the screen. The play ended in a pass
that was turned over.

The field `bhrDefType` ("ball handler defender type") is the defence's choice,
recorded automatically on every screen. The project depends on it.

And here is one snapshot of player positions, trimmed to a single player:

```
{
  "frameIdx": 832,
  "period": 1,
  "homePlayers": [
    {"playerId": 59180, "xyz": [-15.03, 2.55, 0.0], "speed": 6.51,
     "predError": 4.55, "isDetected": 0, "jersey": "8"}
  ]
}
```

In English: at snapshot number 832, player 59180 was 15 feet to one side and 2.5 feet
up from the centre of the court, moving at 6.5 feet per second. The software didn't
see him on screen. It estimated his position, and it thinks it could be wrong by about
4.5 feet.

The last two fields, `isDetected` and `predError`, matter a lot. Section 5 explains
why.

---

<div style="page-break-after: always;"></div>

## 4. Checking the data before trusting it

Data that looks tidy isn't necessarily correct. I did all of this before any analysis.

### Check 1: Read the known issues file

The dataset ships a file called `KNOWN_ISSUES.md` in which the publisher lists the
flaws in their own data. Three of the warnings changed how I wrote the code:

1. "Compute team scores from shots and free throws, not from `chances.ptsScored`."
   One points field is unreliable, so I never used it.
2. "A few players carry two ID numbers." Nine people do (18 rows in the alias file).
   Treating them as two different people would be wrong, so I checked whether merging
   them changes the 26-handler peer group. It doesn't.
3. "Picks aggregates count direct picks only." Counting raw screens gives roughly
   double, which breaks any comparison against the summary figures.

If I had skipped this file, the numbers would have been wrong with no sign of it.

### Check 2: Players who were traded

Some players changed clubs mid-season. For those players the data has one row per club
plus a third row labelled `"total"`. If you add up every row, those five players are
counted twice.

I filtered out every `"total"` row before any calculation.

### Check 3: Do the internal numbers agree?

The file says Huertas handled 664 screens. It also breaks the screens down by
coverage. Do the parts add up to the whole, league-wide?

```
22,085  total screens recorded
22,083  sum of the five coverage categories
------
99.99%  accounted for
```

Two screens are unexplained out of 22,085. The breakdown columns agree with the totals.
I also checked that every player-team pair appears exactly once (314 rows, 314 unique
keys), so duplicate rows aren't double-counting anything.

### Check 4: Check against the real scores

The checks above compare the data with itself, which isn't enough. So I also checked
it against reality.

Using only tracking-derived events, I added up every made shot and free throw for both
teams in all ten detailed games. Then I compared the totals with the official results.

| Game ID | Rebuilt from raw events | Official (home-away) | Match |
|---|---|---|---|
| 114086 | Baskonia 97, Gran Canaria 75 | 75-97 | Yes |
| 114099 | Girona 77, Burgos 71 | 77-71 | Yes |
| 114169 | Murcia 80, Joventut 77 | 80-77 | Yes |
| 114234 | Breogan 88, Zaragoza 84 | 84-88 | Yes |
| 114243 | Granada 68, Manresa 83 | 83-68 | Yes |
| 178442 | Andorra 98, Bilbao 102 | 98-102 | Yes |
| 179612 | Valencia 96, Malaga 89 | 89-96 | Yes |
| 184439 | Tenerife 95, Real Madrid 90 | 90-95 | Yes |
| 188630 | Gran Canaria 69, Barcelona 91 | 91-69 | Yes |
| 191313 | Breogan 94, Zaragoza 95 | 94-95 | Yes |

All ten match exactly. For these ten games the event layer reproduces the official
final score.

This is the most important check in the project. It ties the event layer (the shots,
screens and positions used in sections 6.5 and 6.6) to an outside fact. The season
spreadsheets could only be checked against themselves, so they still rest on the
publisher's own quality.

---

<div style="page-break-after: always;"></div>

## 5. How the data was processed

Processing data means making choices. These six shaped the result.

### Decision 1: Measure points per screen, not shooting percentage

Shooting percentage can't compare a two-pointer with a three-pointer. A player shooting
40% on threes scores more per attempt than one shooting 45% on twos, but the
percentages make the second one look better.

So every efficiency figure in this project is points per screen: total points
produced, divided by the number of screens. A three counts as three.

### Decision 2: Set the bar before looking at the answer

This is covered in section 2. I wrote down the threshold of 0.150 points per screen
first. The gap came out at 0.484, well past the bar. It could have come out at 0.05,
and then the report would have said so.

### Decision 3: Discard small samples

Opponents played "ice" coverage against Huertas twice all season, and "blitz" once. A
percentage can be calculated from one event, but it means nothing. A single screen
that produces a basket reads as 100%.

I set a minimum of 20 screens and left out anything below it. The report says we don't
know how he handles those two coverages.

### Decision 4: Only trust positions the software actually saw

This is the processing decision with the biggest effect.

Every position record has a flag called `isDetected`. It is 1 when the software saw
the player in the video frame, and 0 when it estimated the position from the frames
around it. I measured the difference:

| Position type | Average error |
|---|---|
| Actually seen (`isDetected` = 1) | 0.84 feet |
| Estimated (`isDetected` = 0) | 4.36 feet |

The estimated positions are five times worse. 4.36 feet is about the difference
between a defender being in a shooter's face and being nowhere near him, so estimated
positions are no use for speed or distance.

The average over all positions is 1.52 feet, which hides this completely. For the
speed measurements I used only the directly seen positions. Distance uses every
tracked frame but ignores impossible jumps (Decision 5).

### Decision 5: Filter out impossible movement

The raw speed field claims a top speed of 39 feet per second, which is about 27 mph.
That is close to the fastest sprint ever recorded for a human. It comes from the
software briefly losing a player and finding him somewhere else, which reads as
teleporting.

When I measured distance covered, I ignored any jump of 2 feet or more between
consecutive snapshots (equivalent to 50 ft/s or faster). Without this filter the
distance totals are wrong.

### Decision 6: Read the large files one line at a time

A position file is 30 to 44 MB compressed and much larger unpacked. Loading it whole
would be slow and might not fit in memory.

Instead the script reads one line, uses it, drops it and moves on. Memory use stays
small whatever the file size, so the same code would handle a full season and not just
ten games.

### Everything is standard-library Python

The analysis scripts use only what ships with Python, so there is no pandas and no
numpy. Only the chart script (matplotlib) and the optional machine-learning folder
(numpy, scikit-learn) need extra packages. I did this on purpose, so the analysis
still runs on a machine with nothing installed.

---

<div style="page-break-after: always;"></div>

## 6. The analysis, with charts

### 6.1 Why this player, and not another

Before claiming a player is worth studying, you have to show he is unusual.

![Volume against efficiency for the 26 busiest ball handlers](images/03-league-context.png)

Each grey dot is one of the 26 handlers who ran at least 250 screens. The horizontal
axis is how many screens they handled, and the vertical axis is how many points they
produced per screen. Huertas is the red dot, alone in the top-right corner.

Across the group, volume and efficiency are only moderately related (correlation
+0.38), so leading both isn't automatic. Huertas is:

- 1st of 26 in volume, at 664 screens
- 1st of 26 in efficiency, at 0.914 points per screen
- 28% above the peer average of 0.715

An opponent needs a specific plan for a player like that, so "what is the plan?" is a
real question.

### 6.2 The main result

Here are his 664 screens, split by what the defence chose to do:

![Points per screen by defensive coverage](images/01-coverage-efficiency.png)

The dashed line is the average of the 26 busiest handlers. Reading left to right:

- **Go under the screen** and he produces 1.160 points per screen. That is the best
  handler-coverage figure anywhere in the peer sample. It is the worst choice a defence
  can make against him.
- **Go over the screen** and he produces 0.907, which is about his season average.
  Teams do this 65% of the time.
- **Switch** and he drops to 0.676, which is below the peer average line.

The spread is 0.484 points per screen, against a threshold of 0.150 that I set in
advance. H0 is rejected, so his production does depend on the scheme. (The gap is about
3.8 standard errors, although the best-minus-worst gap of noisy estimates is always
biased upwards.)

### 6.3 The strategic gap

Knowing what works is only half of it. The other half is knowing what opponents
actually do.

![Coverage usage against how well it works](images/02-usage-vs-value.png)

This chart holds the whole argument. The horizontal axis is how often opponents used
each coverage, and the vertical axis is how well he did against it.

- **U (under)** is top-left. It is the coverage he punishes hardest, and opponents
  still use it 18% of the time. They give him his best outcome roughly once every five
  or six screens.
- **O (over)** is middle-right. It is the comfortable default, used 65% of the time,
  and it gives a neutral result.
- **S (switch)** is bottom-left. It works, but opponents use it on only 17% of his
  screens, slightly less often than under.

So an answer exists and is available, but it is used on only about one screen in six.
That is the opportunity.

### 6.4 The check that keeps this honest

At this point it is tempting to conclude that switching beats pick-and-roll. I tested
that, and it isn't true.

If switching really suppressed ball handlers, it should suppress all of them. So I ran
the same split for every one of the 26 busiest handlers.

![Effect of switching on all 26 handlers](images/04-peer-check.png)

Each bar is one handler, showing how much their efficiency changed when the defence
switched. Bars to the left mean the switch hurt them, and bars to the right mean they
were better against it.

The result is mixed:

- Only 14 of 26 are hurt by switching at all.
- The group average effect is just -0.024 points per screen.
- Several players are clearly better against a switch. Kendrick Perry gains 0.349 and
  Trent Forrest gains 0.140.

So "switch everything" is not a general answer to ACB pick-and-roll, and this report
doesn't claim it is.

What is left is narrower and more useful. Huertas (the red bar) sits 1.75 standard
deviations below the group average. He is the second most affected of the 26: only
Facundo Campazzo, at -0.244, is lower than his -0.238. This looks like a fact about
him, and that is why it works as a scouting instruction.

**A caution about that z-score.** At these sample sizes, one handler's switch effect has
a standard error of 0.08 to 0.16 points per screen (typically 0.11, and 0.09 for
Huertas). That is about as large as the 0.12 spread between handlers. An
empirical-Bayes shrinkage estimate (`ml_analysis/ml_project.py`, Model 2) finds that
only about 13% of that spread is real and 87% is noise. It pulls his -0.238 to about
-0.07 (between -0.16 and -0.02, depending on the noise assumed). The direction
survives, but the size is probably well below the raw figure, so read -0.238 as an
upper estimate.

### 6.5 Why the switch works

A number with no explanation could be a coincidence. Four separate measurements point
the same way.

![Four measures of what changes when the defence switches](images/05-mechanism.png)

The four panels show:

1. **He stops shooting.** His shot rate falls from 42-45% (over and under) to 28.8%
   against a switch.
2. **He passes instead.** His pass rate climbs to 64.9%. He defers and doesn't
   attack.
3. **He finishes worse.** His two-point shooting falls from 81.0% (against under) to
   31.8% against a switch. That is a very large drop, though it rests on few attempts.
4. **He loses the ball more.** Turnovers rise from 6.7% to 12.6%. This report doesn't
   measure why. Holding the ball longer is one possibility the data can't check.

**A possible physical reason** comes from a different source, the raw position data. A
switch leaves him alone against a bigger defender. The usual counter is to attack that
mismatch off the dribble, and that takes speed.

I streamed the 154,021 position snapshots (frames) of game 184439. Speeds use only
directly seen positions. Distance uses every tracked frame but ignores impossible
jumps.

| Measurement | Value |
|---|---|
| Time tracked on court | 33.5 minutes |
| Distance covered | 11,175 feet |
| Average speed | 5.76 ft/s |
| Top-end speed (95th percentile) | 13.49 ft/s |
| Rank among the 23 players tracked | 18th (about the 22nd percentile) |

In this game he is in the slowest third of the players on the floor. That fits the
idea that a switch asks him to win a footrace he may not win. It is one game, though,
so treat it as a hint and not proof. His game looks built on timing, angles and
passing, and all of those need the screen to work.

### 6.6 Where his shots come from

![Every shot he took in the tracked games, drawn on a half court](images/06-shot-map.png)

This plots every shot he took in the tracked games he appears in, on a half court.
Green circles are scores and red crosses are misses.

He appears in only one of the ten tracked games (game 184439), so all 17 shots come
from that game, and 11 were made. Fourteen of the 17 are from 10 to 20 feet, and 10 of
those 14 are dribble pull-ups (the other four are two post fadeaways and two
floaters). One is a layup at the rim and two are threes (one made).

If that pattern held over a full season, it would help explain why removing the screen
advantage hurts him. He has one main shot, and a switch takes it away. Seventeen shots
can't show that on their own.

### 6.7 League context

The earlier exploratory pass over the whole dataset produced one finding worth
including, because it frames everything above.

![Shot value against how often each shot is taken](images/07-league-shot-value.png)

The left panel shows what each type of shot is worth. The right panel shows how often
teams take it.

The value ranking is what you would expect. Shots at the rim are worth 1.355 points
each, corner threes 1.134 and above-the-break threes 1.054. The mid-range two is the
worst at 0.811, and teams still take 4,017 of them, which is 10.6% of all shots in the
league.

This matters for our subject because the mid-range pull-up is the shot Huertas takes
most (14 of his 17 tracked shots are from 10 to 20 feet). Living in the lowest-value of
the five zones is a skill when it works. It is a dependency when a defence removes the
screen that creates it.

---

<div style="page-break-after: always;"></div>

## 7. Conclusions and recommendations

### 7.1 The verdict

H1 is supported and H0 is rejected.

Huertas leads the 26 busiest pick-and-roll handlers in Liga ACB in both volume and
efficiency, but that headline average blends three very different players. The 0.484
points-per-screen gap between his best and worst coverage is 3.2 times the threshold
set in advance.

### 7.2 If you are defending Lenovo Tenerife

**Main instruction: switch every on-ball screen he handles.** That includes
guard-to-guard screens. Accept the size mismatch. The position data (one game) hints
that he can't punish it with speed.

**Don't go under the screen.** It is the worst option available. At 1.160 points per
screen it is the best handler-coverage figure in the whole peer sample, and it gives up
the pull-up he converts at 81% from two.

**Second instruction: deny the middle.** He produces 0.950 points per screen on screens
set in the middle of the floor, which is 77.6% of his volume. On step-up screens he
produces only 0.716 (67 of them, a small sample). Force the screen off-centre.

### 7.3 What the change is worth

He runs 24.6 screens per game: 16.0 defended over and 4.4 defended under.

| Change | Calculation | Saving |
|---|---|---|
| Switch the over screens | 16.0 x (0.907 - 0.676) | 3.7 points/game |
| Switch the under screens | 4.4 x (1.160 - 0.676) | 2.1 points/game |
| Total | | about 5.8 points/game |

For scale, the ten fully tracked games were decided by 8.9 points on average, and five
of the ten by five points or fewer (margins of 1, 3, 4, 4 and 5). A change worth up to
roughly six points per game is large next to those margins.

There are four caveats. First, this assumes he doesn't adapt. A player of his quality
will counter, so treat it as an upper bound for a first meeting. Second, switching
creates costs elsewhere, such as mismatches for the screener and worse rebounding
position, and this offence-only dataset can't price them. Third, I picked the worst
coverage after looking at the same data, so part of the gap is selection bias. Fourth,
the shrinkage estimate in section 6.4 suggests his true switch effect is smaller than
the raw figure, so read 5.8 as an upper bound.

### 7.4 If you are Lenovo Tenerife, the counter

- **Re-screen immediately** after the switch, to force a second rotation before the
  defence settles.
- **Use him as the screener** now and then, to turn the mismatch around.
- **Upgrade the finishers.** This is the important one. His assist-opportunity rate
  against a switch is the highest of any coverage, at 34.2%, and his assist rate does
  not fall (17.1%, against 17.6% versus under). He is still creating good chances.
  They are converted less often, because the offence is flowing through less reliable
  shooters. The data suggest the switch doesn't break his vision. It hurts his own
  finishing. So the fix is better players in those spots, not asking Huertas to do
  more.
- **Attack early in the shot clock,** before the switched big man is set.

### 7.5 Relevance for recruitment

- **Profile.** He is an elite creator who depends on screens, not a self-sufficient
  one-on-one scorer. His value is highest on a roster with good screeners and real
  floor spacing, and lowest on one that needs a guard to win in isolation.
- **Ageing risk.** If the slow-speed hint from one game holds, this weakness could grow
  with age. On a multi-year contract that is a risk to price in.
- **The metric that carries over.** The idea from this project that applies elsewhere
  is the "spread across coverages": the gap between a handler's best and worst
  coverage. A low-spread handler is scheme-proof and safer to sign. A high-spread
  handler depends on the matchup and can be neutralised in a playoff series, where the
  same opponent gets several games in a row to find the answer. Huertas's own spread is
  0.484 points per screen. This report didn't compute the spread for the other 25
  handlers.

---

<div style="page-break-after: always;"></div>

## 8. Limitations: what this can't tell you

- **Nothing about his defence.** The season data covers offence only.
- **111 screens against a switch is a moderate sample.** It is enough to establish the
  direction, but not enough to rely on the exact figure.
- **Coverage labels come from software, not a coach.** A soft switch and a true switch
  may be recorded the same way, which blurs edge cases.
- **The effect isn't league-wide.** The peer-group average is only -0.024 points per
  screen. This is a player-specific finding, and it must not be turned into "switching
  beats pick-and-roll".
- **Part of his switch effect is probably sampling noise.** One handler's switch effect
  has a standard error of 0.08 to 0.16 points per screen (typically 0.11), about as
  large as the spread between handlers. So the z-score overstates how unusual he is.
  The shrinkage estimate in section 6.4 puts his effect nearer -0.07 than -0.238.
- **The 5.8 points assumes he doesn't adapt.** He will.
- **It ignores the second-order costs of switching,** such as mismatches and
  rebounding. This data can't price them.
- **Two coverages are unmeasured.** Ice has 2 screens and blitz has 1. We don't know
  how he handles them, and a scouting department would fill that gap with video.
- **293 of 327 season games are included,** so a few fixtures are missing.
- **The position findings come from one game.** The dataset documents 76-83% detection
  across games (analyze.py reports 80.7% for its game, 114086). So game 184439 is
  probably representative, but not certain to be.

### What would make this analysis stronger

1. Split by opponent, to see which coaches have already worked this out.
2. Test for a trend across the season. Is his switch efficiency declining?
3. Extend the analysis to the screener, to evaluate the pairing and not just the
   individual.
4. Build the "coverage spread" figure for all 26 handlers as a reusable scouting index.

---

## 9. Where I got things wrong

Most of the errors were overclaiming.

**Error 1: I overstated the points saved.** The first version multiplied the efficiency
gain by all 24.6 screens per game. That is wrong. You gain nothing on screens you are
already switching, and the gain is different for over and under. I corrected it to two
separate calculations. The final figure barely moved (5.7 to 5.8), but the reasoning is
now right.

**Error 2: I said three close games when it was five.** I wrote "three of the ten
decided by 5 points or fewer" from memory. When I checked, it was five of the ten, with
margins of 1, 3, 4, 4 and 5. This made my own argument stronger, so checking isn't only
about catching exaggerations.

**Error 3: I nearly generalised a player-specific finding.** My first draft of the
peer-group check called the switch effect "systematic". The actual numbers (14 of 26
affected, average penalty 0.024) don't support that. I rewrote it to say the effect is
specific to him and that switching is not a general answer.

**Error 4: I trusted a z-score that was partly noise.** An earlier draft called
Huertas's switch effect 1.8 standard deviations from the group and an "extreme
outlier". That score treats each handler's measured effect as exact, but each one has a
standard error about as large as the spread between handlers. After shrinking the
estimates (section 6.4), about 30% of the raw effect is left. The direction holds, and
the headline size doesn't.

---

<div style="page-break-after: always;"></div>

## 10. How to run everything yourself

### What you need

- Python 3. Nothing else is needed for the analysis.
- matplotlib, only if you want to regenerate the charts (`pip install matplotlib`).

### The two commands

Open a terminal (on Windows: Start, type `cmd`, press Enter), then run:

```
cd c:\Integration\data_analyze_b
python analysis\project.py
```

That prints the full analysis. It takes roughly 10 seconds, most of it reading the ten
event files and streaming 154,021 position snapshots from one tracking file.

To save the output instead of watching it scroll past, use a new file name. The `>`
silently replaces an existing file, and `analysis\project_report.txt` is a saved copy
of the current output:

```
python analysis\project.py > my_report.txt
```

To regenerate the seven charts (this overwrites the PNGs this document links to; add
`--out some\folder` to write them somewhere else first):

```
python docs\make_charts.py
```

### When something goes wrong

| Message | What it means |
|---|---|
| `'python' is not recognized` | Python isn't installed or isn't on the path. Try `py` instead of `python`. |
| `FileNotFoundError` | You are in the wrong folder. Run the `cd` command again. |
| `No module named matplotlib` | This only affects the charts. Run `pip install matplotlib`. |
| It seems frozen | Give it half a minute (a normal run takes roughly 10 seconds). The position file is large. |
| The report looks misaligned in the terminal | The text report assumes an 80-character-wide window. Widen it, or read the saved file. |

### Reading the code

`CODE-EXPLAINED.md` in this folder goes through `project.py` piece by piece. It
assumes no Python knowledge. It starts by explaining what a variable and a function
are, then translates each important snippet into plain English, including why I made
each decision and which calculation I got wrong the first time.

### Changing the subject

Near the top of `analysis/project.py`:

```
SUBJECT = "Marcelinho Huertas"
SUBJECT_TEAM = "Lenovo Tenerife"
```

Change the name and the team, then run it again. Use the exact spelling from the data.
Step 3A of the printed report lists the 26 busiest handlers to copy from. The
position-based sections only work for players who appear in the ten fully tracked
games. For anyone else they skip themselves and the rest still works. The conclusions
were written for Huertas, so for anyone else the script prints a notice asking you to
re-read each sentence before relying on it.

### Converting this document to PDF

This file is written to convert cleanly. Any of these work:

- **VS Code:** install the "Markdown PDF" extension, right-click the file and choose
  *Markdown PDF: Export (pdf)*.
- **Pandoc:** `pandoc docs/DOCUMENTATION.md -o documentation.pdf`
- **Browser:** open the rendered preview and print to PDF.

Keep `docs/images/` next to this file, because the image links are relative. The
`page-break-after` markers force section breaks in tools that honour them, and the
other tools ignore them. All text is plain ASCII, so there are no font or encoding
problems.

---

<div style="page-break-after: always;"></div>

## 11. Map of the project folder

There are three work folders next to the read-only data.

```
c:\Integration\data_analyze_b\
|
+-- START-HERE.md               plain-language "how to run it" page
+-- fix_header.py               diagnose-only tool that guards project.py's header
|
+-- opendata-basketball\        THE DATA (published by SkillCorner; only ever read)
|   +-- data\
|   |   +-- aggregates\         3 season spreadsheets (shots, drives, screens)
|   |   +-- matches\            10 game folders, 3 files each
|   |   +-- matches.json        index of those 10 games, with the official scores
|   |   +-- player_id_aliases.csv  links duplicate player IDs
|   +-- docs\                   the dataset's own manual, including KNOWN_ISSUES.md
|
+-- analysis\                   THE ANALYSIS
|   +-- project.py              the main analysis script
|   +-- analyze.py              the earlier exploratory pass
|   +-- scouting.py             scouting cards and role boards for every player
|   +-- shot_quality.py         what makes one shot better than another
|   +-- project_report.txt      saved output of project.py (582 lines)
|   +-- report.txt              saved output of analyze.py (216 lines)
|   +-- REPORT.md               the written report
|   +-- PITCH.md                90-second presentation script
|   +-- GUIDE.md                how to run it, for non-technical readers
|   +-- WHERE-THINGS-ARE.md     folder map, plain language
|   +-- HOW-IT-WORKS.md         processing explained, plain language
|   +-- ANALYSIS.md             league-wide findings from the first pass
|   +-- GLOSSARY.md, RUN_FLOW.txt, README.md   terms, execution flow, index
|   +-- SCOUTING.md, SHOT-QUALITY.md, ANALYSIS-SYSTEM.md   guides to the new scripts and the system
|
+-- docs\                       THIS DOCUMENTATION
|   +-- DOCUMENTATION.md        this file, everything in one place
|   +-- CODE-EXPLAINED.md       project.py explained for non-programmers
|   +-- SCRIPTS-OVERVIEW.md     every script and function on one page
|   +-- BEST-RESULTS.md         the best result of each analysis and script
|   +-- CHANGES.md              what was revised in this version, and why
|   +-- PRESENTATION.md         slide-by-slide script for presenting the analysis
|   +-- make_charts.py          generates the charts (needs matplotlib)
|   +-- make_work_report.py     builds WORK-REPORT.docx, a Word summary of the later work
|   +-- WORK-REPORT.docx        the Word report written by make_work_report.py
|   +-- check_doc.py            checks this file is safe to convert to PDF
|   +-- images\                 the 7 chart PNGs (and work-report\ with 5 more)
|
+-- ml_analysis\                optional machine-learning second opinion
    +-- ml_common.py            shared library for the scripts below
    +-- ml_project.py, pick_outcome_model.py, model_comparison.py,
        metrics_report.py, neural_network_test.py, improved_models.py, and their guides
```

### Sizes

| Item | Size |
|---|---|
| The three season spreadsheets | 1.5 MB |
| Event files, 10 games | 32 MB |
| Position files, 10 games | 344 MB |
| The charts | about 750 KB |
| Everything written (documents, scripts, saved reports; not the charts) | under 1 MB |

The position data is roughly 90% of the total. That is normal. The data is the heavy
part, and the analysis is a thin layer on top.

### Why there are two analysis scripts

`analyze.py` came first. I knew nothing about the data, so I wrote something that just
looked around: how many games, how accurate, which shots are worth what, does anything
check out. It answered "what do I have here?"

`project.py` came second. The exploration showed that the screens file records the
defence's choice, which suggested a real question. I then searched all 314 player-team
rows for a suitable subject and wrote a focused script to test it.

I kept both, because the first one is the record of how the subject was found.
Choosing a player and then justifying him would be the wrong order, and this shows it
was done the right way round.

### Which files change when you run things

| | Changes? |
|---|---|
| `opendata-basketball\` | Never. It is read-only throughout. |
| The `.md` documents | No. They are ordinary documents, not script output. |
| The `.py` scripts | No, only if you edit them. |
| `analysis\project_report.txt` | Yes, if you redirect output to it. |
| `docs\images\*.png` | Yes, if you run `make_charts.py` again. |

Nothing here is fragile. The only files a script overwrites are its own outputs, and
those can be regenerated.

---

<div style="page-break-after: always;"></div>

## 12. Glossary

Basketball and data terms used in this document.

| Term | Meaning |
|---|---|
| **Pick / screen** | A teammate stands in a defender's path so the ball carrier can get free. Most basketball offence is built on it. |
| **Ball handler** | The player with the ball who uses the screen. Huertas, in this project. |
| **Screener** | The player setting the screen. |
| **Going over** | The defender follows the ball handler over the top of the screen and stays attached. This is the most common choice against Huertas (65% of his screens). |
| **Going under** | The defender cuts behind the screen. This gives up a shot but keeps him between the handler and the basket. |
| **Switching** | The two defenders swap assignments. This removes the screen's advantage but creates a size mismatch. |
| **Ice** | Forcing the ball handler away from the screen, towards the sideline. Rare in this sample. |
| **Blitz** | Two defenders attack the ball handler at once. Very rare in this sample. |
| **Direct pick** | A screen that the data provider flags as "direct": right after it, the ball handler or the screener shot, was assisted or was fouled. About half of all screen events are direct, and the season summaries count only these. |
| **Points per screen (PPP)** | Points produced, divided by screens. It is the main metric here because, unlike shooting percentage, it counts a three as worth three. |
| **Mid-range** | A two-point shot from well outside the paint. It is the lowest-value of the five shot zones measured here. |
| **Restricted area** | The small semicircle under the basket. It is the most efficient place to shoot from. |
| **Tracking data** | Player and ball positions recorded many times per second. Here it is derived from broadcast video by computer vision. |
| **isDetected** | A flag on each position record: 1 if the software saw the player, 0 if it estimated. It is critical for data quality. |
| **predError** | The software's own estimate of how wrong a position might be, in feet. |
| **Frame** | One snapshot of positions. There are 25 per second here, so roughly 120,000 to 175,000 per game. |
| **Null hypothesis (H0)** | The boring explanation you try to disprove. Here it is "coverage makes no difference". |
| **Standard deviation** | A measure of spread. "1.75 standard deviations below average" means unusually far below, not just below. |
| **Standard error** | How much a figure estimated from a sample would typically change if the sample were drawn again. Small samples give a large standard error. |
| **Shrinkage (empirical Bayes)** | Pulling an extreme estimate part of the way back towards the group average, because part of its extremeness is luck. |
| **Correlation (r)** | How strongly two things move together, from -1 to +1. The +0.38 between volume and efficiency is only moderate, which is why leading both lists stands out. |

---

## Sources and credits

**Data:** SkillCorner Open Data (Basketball), Liga ACB 2025-2026. It is published for
research and analytics use.

**Analysis and documentation:** produced with Python. The analysis uses only the
standard library, and matplotlib is used for the charts.

The figures in this document come from running the scripts described in section 10
(the shrinkage figures in section 6.4 come from `ml_analysis/ml_project.py`). The
exceptions are a few simple counts, such as the number of event records.
