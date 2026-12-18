# ACB 2025-2026 Tracking Data: First Pass

**Data:** SkillCorner Open Data (Basketball), Liga ACB 2025-2026
**Scope:** 293 games of season aggregates and 10 fully tracked games
**Script:** `analysis/analyze.py`, **raw output:** `analysis/report.txt`

This is the exploratory pass I ran first, before I had any question. It checks whether
the data can be trusted and looks at how the league plays. It is the most technical
document in the project. The final study of one player is in `REPORT.md`.

---

## Terms used in this document

`GLOSSARY.md` defines every term in the project. These are the ones used here.

**Shot measurement**

| Term | Meaning |
|---|---|
| FG / FGA / FGM | Field goal (any shot from the floor, not a free throw) / attempted / made. |
| FG% | Made divided by attempted. I avoid it as a headline metric, because it can't compare a two-pointer with a three-pointer. |
| PPS (points per shot) | Points scored divided by shots taken. A three counts as three, so twos and threes can be compared directly. This is the main shot metric in this document. |
| eFG% (effective field goal %) | A shooting percentage adjusted so a made three counts as 1.5 made shots. It is another fix for the two-versus-three problem. |
| 3PAr (three-point attempt rate) | The share of a player's shots that are threes. A high value means a player who lives outside. |
| Off-dribble (OD) | A shot taken after dribbling, so the player created it himself. |
| Catch-and-shoot (C&S) | A shot taken straight off a pass, created by someone else. Comparing a player's OD and C&S numbers separates shot creators from shot takers. |
| `od_attempt_rate` | The share of a player's shots that were off-dribble. |

**Court and context**

| Term | Meaning |
|---|---|
| Zone | A standard region of the court used to group shots. |
| Restricted area (RA) | Right under the basket. It is the highest-value shot in basketball. |
| Paint non-RA | Inside the painted area but not right at the rim. |
| Mid-range | The long two. It is the lowest-value court zone in this data, at 0.81 PPS. |
| Corner 3 | A three-pointer from the corner. It is the shortest three, so the most efficient one. |
| Above-break 3 | A three from the top of the arc, further out than the corner. |
| Contest level | How closely a shot was defended, graded by the dataset as open / light / average / plus / blocked. |
| `closestDefDist` | How far away, in feet, the nearest defender was when the shot went up. It is measured from the tracking data. |
| `complexShotType` | The dataset's label for the kind of shot: layup, dribble pull-up, floater, stepback and so on. |
| Floater | A soft one-handed push shot over a taller defender. It is the least efficient shot type in the data (0.535 PPS). |
| Stepback | Stepping backwards away from the defender to create shooting space. |
| Dribble pull-up | Stopping out of a dribble and shooting immediately. |

**Pick-and-roll**

| Term | Meaning |
|---|---|
| Pick / screen | The same thing: a teammate stands in the defender's path so the ball handler gets a moment free. |
| Ball handler (bhr) | The player with the ball, who uses the screen. |
| Screener (scr) | The teammate who sets the screen. |
| Direct pick | The data provider's own flag. The screen ended with a shot, an assist chance or a foul by the handler or the screener right after the screen. That is about half of all pick events (counting all events would roughly double the count). The season tables count only direct picks. |
| Coverage | The defence's choice of how to handle the screen: **over** (chase over the top), **under** (short cut behind), **switch** (the defenders trade assignments), **ice** (refuse the screen and force him sideways), **blitz** (both defenders attack the ball). |
| `bhrDefType` / `scrDefType` | The raw field names recording which coverage the ball handler's defender or the screener's defender played. |
| `locationType` | Where the screen was set: **middle** (centre of the floor), **wing** (out to the side), **step-up** (near the sideline, cutting off one direction). |
| Outcome tags (`bhrOutcomes` / `scrOutcomes`) | Labels for how it ended: `PASS`, `TO` (turnover), `FGM` (field goal made) and so on. |
| Drive | Attacking the basket off the dribble. |

**Statistics and validation**

| Term | Meaning |
|---|---|
| Exploratory pass | A first look at unfamiliar data to find out what is in it, before forming any hypothesis. That is what this document is. |
| Ground truth | An outside fact you can check the data against, instead of checking the data against itself. Here it is the official final scores. |
| Calibration | Testing whether a model's predictions match reality. A well-calibrated "shot quality" score of 80 should mean the shot really goes in about 80% of the time. |
| `shotQuality` | The dataset's own model-based rating of how good a shot was, before knowing whether it went in. |
| Decile | One of ten equal groups of a sorted list. I use deciles to test `shotQuality`. Sorted into deciles, conversion rose from 19.6% to 82.6% (with one small dip, at decile 6), so the rating works. |
| Expected-value baseline | A reference number for how many points a shot should have produced. It is used to judge whether a player did better or worse than expected. |
| Model input | A number fed into a predictive model. Part of this document's job is deciding which fields are reliable enough to use that way. |
| Minimum-sample gate | Discarding figures built on too few events (here, 150 FGA for scorer rankings), because small samples give wild numbers. |
| Small-sample noise | Random variation that makes a tiny sample look meaningful when it isn't. |
| Grain | What one row of a table represents. Here it is one player, one team, one season. |
| `team_name = "total"` rows | Players who changed clubs mid-season get one row per club plus a third "total" row. Summing naively counts them twice, so these 5 rows are always excluded. This is the most common mistake with this file. |

**Data layers and formats**

| Term | Meaning |
|---|---|
| Broadcast tracking | Player and ball positions extracted from ordinary TV footage by computer vision, with no sensors in the arena. |
| Season aggregates | Season totals already summed, as CSV spreadsheets, one row per player per team. |
| Dynamic Events | The per-game event layer: 20 lists (shots, picks, drives, free throws, possessions, chances and others) describing everything that happened. |
| Event family | One of those 20 lists. "Shots" is a family and "picks" is a family. |
| Possession vs chance | A possession is one team's turn with the ball. A chance is a part of it (one possession can hold several chances after offensive rebounds). The difference decides the denominator of every efficiency stat. |
| Frame | One snapshot of where everyone was standing at one instant. |
| fps (frames per second) | How many snapshots per second. This data is 25 fps, roughly 120,000 to 175,000 frames per game (124,796 in game 114086, the one this pass reads). |
| `isDetected` | 1 when the software saw the player, 0 when it guessed from the frames around it. Seen positions average 0.84 ft of error and guessed ones 4.36 ft, which is five times worse. |
| `predError` | The software's own estimate of how far off a position might be, in feet. |
| Extrapolated position | A guessed position (`isDetected` = 0). |
| `xyz` | A position on court in feet: left-right, up-down the floor, and height. |
| ft/s | Feet per second, the unit of speed in the tracking data. |
| Streaming | Reading a huge file one line at a time and dropping each line after use, so memory stays small whatever the file size. |
| Physical load | How much running a player did: distance covered and minutes on court, taken from the frames. |
| Teleport artefact | When the software briefly loses a player and finds him somewhere else, his position appears to jump, which implies impossible speeds. These jumps are filtered out before totalling distance. |
| `KNOWN_ISSUES.md` | A file the dataset's publisher ships that lists the flaws in their own data. |

---

## 1. Purpose

This is an exploratory and validation pass over a broadcast-tracking dataset. I wrote
it as an analyst who has just received the feed and has to answer three questions
before doing any modelling:

1. **Can I trust it?** Does the data reproduce a known fact (the final scores), and how
   accurate are the raw positions?
2. **What does it say about how this league plays?** Shot selection, spacing and
   defensive scheme.
3. **Which derived metrics can I use as model inputs?** In particular, is SkillCorner's
   `shotQuality` calibrated well enough to serve as an expected-value baseline?

The script answers all three. It has three sections that match the three layers of the
dataset: season aggregates, per-game events and raw tracking frames.

---

## 2. What the script computes

### Section 1: Season shot aggregates (293 games)

It reads `acb_shotsaggregates_20252026.csv` (321 player-team rows) and does the
following:

- It separates the 5 traded-player `team_name = "total"` rows from the 321 player-team
  rows, so the league sums aren't inflated. This is the most common mistake with this
  file.
- It adds up league-wide attempts, makes and points by court zone and by contest level,
  and converts everything to points per shot (PPS). PPS is the only shot metric that
  makes twos and threes directly comparable.
- It ranks scorers by PPS with a 150-FGA minimum, to remove small-sample noise.
- It ranks ball handlers by off-dribble attempt share (`od_attempt_rate`), to separate
  shot creators from shot takers. It also compares their off-dribble PPS with their
  catch-and-shoot PPS.

### Section 2: Event level (10 games, about 1,460 shots)

It loads all 10 `dynamic_events.json` files (20 event families, about 72,000 records)
and does the following:

- It rebuilds each final score from `shots` and `free_throws`. This is an integrity
  check, and it is the method the data's own `KNOWN_ISSUES.md` prescribes instead of
  trusting `chances.ptsScored`.
- It reports `chances` against `possessions` per game, the difference that decides the
  denominator of every efficiency stat.
- It bins shots by closest defender distance (`closestDefDist`), to measure contest
  effects at event level. A hand-scored play-by-play can't give you that.
- It tests `shotQuality` for calibration by sorting all shots into deciles and
  measuring the real FG% and PPS in each. This is a standard reliability check for a
  model output you plan to use as a baseline.
- It breaks shots down by `complexShotType` (layup, dribblePullUp, floater, stepback
  and so on) with the average distance.
- It analyses pick-and-roll by defensive coverage for both defenders (`bhrDefType`,
  `scrDefType`), by screen location (`locationType`) and by outcome tags
  (`bhrOutcomes` / `scrOutcomes`). It uses `direct = true` picks only, as the docs
  require.
- It classifies drive endings (`endType`).

### Section 3: Tracking data (1 game, 124,796 frames)

It streams the 39.8 MB gzipped JSONL file of game 114086 line by line (never loading it
into memory) and does the following:

- It measures coverage: the share of frames with tracked players, and the share of
  positions directly detected against extrapolated.
- It splits the mean `predError` by detection source. This is the key quality number.
- It profiles the `speed` and ball height `z` distributions, to show where smoothing
  is needed.
- It computes distance covered per player with a per-frame displacement filter. The
  filter rejects jumps of more than 2 ft between frames (more than 50 ft/s) as
  tracking glitches.

---

## 3. Findings

### 3.1 The feed reconciles

Scores rebuilt purely from tracking-derived shot and free-throw events match the
official results for all 10 games. Four are shown here, and all ten are in
`report.txt`. Scores are written as team id : points.

| gameId | Rebuilt from events | Official (home - away) |
|---|---|---|
| 114086 | 1326:97 / 1328:75 | 1328:75 - 1326:97 |
| 114243 | 1319:68 / 1330:83 | 1330:83 - 1319:68 |
| 178442 | 1332:98 / 1335:102 | 1332:98 - 1335:102 |
| 191313 | 1322:94 / 1331:95 | 1322:94 - 1331:95 |

The agreement is exact in every game. In these 10 games the scoring events (made shots
and made free throws) are complete, and this is not an approximate box-score
reconstruction. That result is what makes the rest of the analysis worth doing. It
doesn't prove that every other event family (picks, drives and so on) is complete. Over
the whole season, `KNOWN_ISSUES.md` reports an exact match in about 95% of team-games,
not all of them.

### 3.2 League shot economics: the mid-range problem

There are 38,029 FGA, 46.6% FG, and 42.4% of attempts are threes.

| Zone | FGA | FG% | PPS | Share |
|---|---|---|---|---|
| Restricted area | 8,645 | 67.8% | 1.355 | 22.7% |
| Corner 3 | 3,419 | 37.8% | 1.134 | 9.0% |
| Above-break 3 | 11,879 | 35.1% | 1.054 | 31.2% |
| Paint non-RA | 8,894 | 49.3% | 0.987 | 23.4% |
| Mid-range | 4,017 | 40.6% | 0.811 | 10.6% |

The order is what you would expect: rim first, then corner three, then above-break
three, with the mid-range worst by a wide margin. ACB still gives 10.6% of its shots
(4,017 attempts) to the least efficient zone on the floor. Turning even a third of
those into corner threes would be worth roughly 430 points league-wide per season. The
corner three also beats the above-break three by 0.08 PPS on a third of the volume, so
corner spacing looks underused.

### 3.3 Defence can now be measured

| Contest level | FGA | FG% | PPS | Share |
|---|---|---|---|---|
| Open | 8,430 | 60.4% | 1.373 | 22.2% |
| Light | 2,672 | 51.4% | 1.180 | 7.0% |
| Average | 10,515 | 45.9% | 1.129 | 27.6% |
| Plus (heavy) | 14,023 | 43.3% | 0.970 | 36.9% |
| Blocked | 1,479 | 0.0% | 0.000 | 3.9% |

An open shot is worth 0.40 PPS more than a heavily contested one, and 36.9% of all
attempts fall in the contested bucket. The event level points the same way. Points per
shot rise at every step of defender distance (FG% dips slightly between 2-4 ft and
4-6 ft):

| Closest defender | FGA | FG% | PPS |
|---|---|---|---|
| < 2 ft | 238 | 38.7% | 0.790 |
| 2-4 ft | 569 | 41.8% | 0.896 |
| 4-6 ft | 342 | 41.5% | 1.003 |
| 6-10 ft | 214 | 43.0% | 1.131 |
| 10+ ft | 70 | 47.1% | 1.200 |

Shot quality can now be separated from shot making. A player shooting 35% on heavily
contested threes and one shooting 35% on open threes are not the same, and this data
lets you show it with numbers. That is the basis for judging offensive design (are we
creating open shots?) and for giving defenders credit.

### 3.4 `shotQuality` is well calibrated

Here are deciles of `shotQuality` against the real results (1,433 shots):

| Decile | SQ range | FGA | FG% | PPS |
|---|---|---|---|---|
| 1 | 2-25 | 143 | 19.6% | 0.455 |
| 2 | 25-30 | 143 | 21.7% | 0.545 |
| 3 | 30-34 | 143 | 28.0% | 0.741 |
| 4 | 34-36 | 144 | 29.2% | 0.743 |
| 5 | 36-39 | 143 | 37.1% | 0.993 |
| 6 | 39-42 | 143 | 32.9% | 0.860 |
| 7 | 42-46 | 144 | 48.6% | 1.153 |
| 8 | 46-54 | 143 | 55.2% | 1.161 |
| 9 | 54-72 | 143 | 61.5% | 1.231 |
| 10 | 73-100 | 144 | 82.6% | 1.653 |

FG% climbs from 19.6% to 82.6% and PPS from 0.455 to 1.653. It rises at every step
except one dip at decile 6, which is well within sampling noise at n=143.

So this is a calibrated model and not a cosmetic score. It can be used as an expected
value, and `actual PPS - expected PPS` gives a reasonable measure of shot-making over
expectation. It also means shot quality and shot making can be credited to different
people: the offence for creating the look and the shooter for converting it.

### 3.5 Shot type: the floater is the trap shot

| Shot type | FGA | FG% | PPS | Avg dist |
|---|---|---|---|---|
| Dunk | 42 | 83.3% | 1.667 | 3.7 ft |
| Stepback | 30 | 50.0% | 1.367 | 21.9 ft |
| Off-move (3) | 141 | 38.3% | 1.085 | 22.7 ft |
| Tip | 38 | 52.6% | 1.053 | 2.7 ft |
| Layup | 486 | 50.2% | 1.004 | 3.6 ft |
| Catch-and-shoot | 230 | 32.2% | 0.943 | 23.3 ft |
| Dribble pull-up | 277 | 33.6% | 0.838 | 19.9 ft |
| Hook | 69 | 39.1% | 0.783 | 6.8 ft |
| Floater | 71 | 26.8% | 0.535 | 10.5 ft |

What I take from this:
- The floater is the lowest-value shot type in these 10 games, at 0.535 PPS on 71
  attempts. That is barely a third of a dunk. When a drive stalls at about 10 ft, the
  floater is what you get, and it is a failure state. The coaching point is to keep
  driving to the rim or kick out, and not to settle at 10 feet.
- Dribble pull-ups (0.838) trail catch-and-shoot (0.943) even though they are closer to
  the basket. On 277 and 230 attempts, a gap of 0.11 PPS suggests something but doesn't
  prove it. The script doesn't break pull-ups down further, so the cause isn't
  established here.
- Layups convert 50.2%, which is worse than most people assume. That is why rim
  pressure and rim finishing have to be judged separately.

### 3.6 Pick-and-roll: defenders mostly go over the screen and rarely switch

There are 1,520 pick events, 823 of them direct (54.1%, close to the season-wide rate
of about 52% that `KNOWN_ISSUES.md` documents).

Ball-handler defender coverage:

| Coverage | Count | Share | Handler TO% | Screener tagged (`scr tag`) |
|---|---|---|---|---|
| Over | 567 | 68.9% | 4.9% | 28.7% |
| Under | 125 | 15.2% | 5.6% | 17.6% |
| Switch | 119 | 14.5% | 8.4% | 28.6% |
| Ice | 10 | 1.2% | 0.0% | 70.0% |
| Blitz | 2 | 0.2% | 0.0% | 0.0% |

Screener defender: soft 44.1%, show 39.7%, switch 14.5%. Screen location: middle 67.3%,
wing 21.4%, step-up 11.3%. Handler outcomes: PASS 53.0%, FGX 22.8%, FGM 17.3%, AST
13.9%, TO 5.5%.

What I take from this:
- In these 10 games the ball handler's defender goes over the screen 68.9% of the time
  and switches only 14.5%. The project has no data from other leagues, so it can't say
  how unusual this mix is. A pick-and-roll model built on another league should be
  checked against this mix before it is used here.
- Switching has the highest handler turnover rate (8.4%, about 10 of 119, against 4.9%,
  about 28 of 567, on over). With only about 10 turnovers behind it, a gap this size
  can easily be chance in 10 games. Treat it as a lead to recheck on more data, not as
  a finding.
- Ice is nearly absent (10 of 823). The screener got an outcome tag on 7 of those 10
  picks (70%), but ten picks are far too few to read anything into, and a tag means
  involvement, not success.
- Picks are mainly a passing action. The handler passes on 53% of direct picks and
  shoots on about 40%. Judging pick-and-roll only on handler scoring misses half of it.

### 3.7 Drives are a passing engine as well as a scoring action

There are 660 drives (66 per game): shot near basket 37.3%, kickout 27.9%, pull-up
14.5%, interior pass 9.7%, stoppage 4.4%, turnover 4.2%, pullout 2.0%.

37.6% of drives end in a pass (kickout plus interior), against 37.3% ending in a rim
attempt. A driver who never scores can still be the engine of the offence. This script
doesn't measure how much a kickout is worth, because it doesn't link a kickout to the
shot that follows (that is next step 4 in section 6). Turnovers on drives are only
4.2%, so driving is low-risk.

### 3.8 Tracking quality: the number that changes how you filter

Game 114086 has 124,796 frames (83.2 min of video) and 921,880 player-position rows.

| Metric | Value |
|---|---|
| Frames with players tracked | 73.9% |
| Positions directly detected | 80.7% |
| Mean `predError` (all) | 1.52 ft |
| Detected positions | 0.84 ft |
| Extrapolated positions | 4.36 ft |
| Speed | mean 4.92 ft/s, p95 13.43, max 39.24 |
| Ball height `z` | mean 3.83 ft, max 16.99 ft |

What I take from this:
- Detected positions are about 5 times more accurate than extrapolated ones (0.84 against
  4.36 ft). The blended 1.52 ft average hides this completely. Any metric that is
  sensitive to a few feet (defender distance, spacing, convex hull area, closeouts)
  must filter or weight on `isDetected`. 4.36 ft is roughly the difference between
  "open" and "contested".
- Raw speed can't be used as it is. The max of 39.24 ft/s is about 27 mph, close to the
  fastest human sprint ever recorded. These are artefacts of how the speed is derived.
  Smooth the data before computing any speed or acceleration metric. My distance
  calculation needed an explicit 2-ft-per-frame rejection filter for exactly this
  reason.
- Frame presence is not playing time. Kur Kuath shows 47.9 minutes of tracked frames in
  a 40-minute game, because tracking continues through dead time. Minutes have to come
  from `chance_players`, never from frame counts. Distances are therefore useful for
  comparing players but are not true per-minute workload figures.
- Only 73.9% of frames carry players. Replays, timeouts and crowd shots are not
  tracked, so gaps in the clock are expected and don't mean missing play.

---

## 4. Method notes

These are choices I made on purpose, and they are worth keeping in any follow-up work:

- **PPS over FG%** throughout, because FG% can't compare a two with a three.
- **Scores from `shots` and `free_throws`**, not `chances.ptsScored`, as
  `KNOWN_ISSUES.md` says.
- **`direct = true` filter on picks** before any rate comparison. Raw pick counts are
  roughly double the aggregate definition.
- **`team_name != "total"` filter** on aggregates, to avoid double-counting 5 traded
  players.
- **Minimum-volume thresholds** (150/200 FGA, 20 attempts) on every leaderboard.
- **Streaming the tracking file** instead of loading it. This scales to a full season
  without more memory.
- **Displacement filter** (2 ft per frame) on distance, to reject teleport artefacts.

## 5. Known limitations

- The aggregates are offence-only. No defensive production is available in this
  release.
- The event-level findings rest on 10 games (about 1,460 shots). Shot-type and coverage
  splits with n < 50 (stepback, ice, blitz) are indicative and not conclusive.
- **Two shot counting conventions are used side by side.** The season tables (Section 1,
  38,029 FGA) follow the box-score (FIBA) rule and leave out misses on which the shooter
  was fouled. The event-level tables (Section 2: 1,459 shots, 1,433 with a quality
  score) count every row of `shots`, including 111 fouled misses (143 fouled shots in
  all, 32 of them made), which `KNOWN_ISSUES.md` says box scores don't count as
  attempts. So event-level FG% and PPS can't be compared directly with the season
  tables. Over the 10 games, FG% is 41.5% and PPS 0.953 with all shots, and 45.0% and
  1.031 without the fouled misses. Scores are unaffected, because they are rebuilt from
  made shots and free throws.
- The aggregates cover 293 of 327 games, so they can't be reproduced from the 10 sample
  games.
- The tracking quality figures come from one game. The README indicates 76-83%
  detection across games, so 114086 (80.7%) is representative but not certain to be.
- Distance-covered figures are inflated because a substituted player stays in the
  tracking. Treat them as relative and not absolute.

## 6. Suggested next steps

1. **Shot-making over expectation.** With `shotQuality` calibrated, compute actual
   minus expected PPS per player, to separate shot creation from shot conversion.
2. **Team pick-and-roll scouting.** The coverage tables currently pool every team in
   the 10 games. Split them by `defTeamId` to get per-opponent tendency reports (who
   switches, who ices).
3. **Spacing and gravity.** Use tracking frames (filtered on `isDetected`) to compute
   offensive convex-hull area and defender displacement, then compare against the
   contest levels measured here.
4. **Drive-and-kick value chains.** Join drives with `endType = kickout` to the
   resulting shot through `chanceId`, to measure the true PPS of a drive and not just
   its own attempt.
5. **Convert to Parquet.** A one-time conversion of the tracking layer would turn
   repeated queries from minutes into seconds.
