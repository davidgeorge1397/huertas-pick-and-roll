# What Makes One Shot Better Than Another

For anyone who wants the result of the shot quality analysis, or who wants to run it. You
don't need to know how to code.

---

## What it does

It takes every shot in the 10 games that have full tracking data and looks at how the
shot was taken: where, how closely it was guarded, how the shooter was moving, how the
other nine players were spread out, and what the clock and score were. Then it checks
which of those things go with a made shot, once the location of the shot is taken out of
the picture.

You run one command and wait about 7 to 20 seconds.

---

## Running it

From the project folder:

```
python analysis/shot_quality.py > my_shot_quality.txt
```

Only Python is needed, no extra packages. The `>` sends the report to a file instead of the
screen. Use a new file name, because `>` replaces a file that already exists. Open the file
in VS Code or Notepad. The script itself never writes anything.

Add `--progress` if you want to see one line per game while it runs.

---

## What went in

| | |
|---|---|
| Shot events in the 10 games | 1,459 |
| Left out: missed shots where the shooter was fouled | 111 |
| Left out: no shooter location in the event | 26 |
| Shots used | 1,322 (597 made, 45.2%) |
| Points per shot (PPS) | 1.034 |
| Threes | 513 (38.8%) |

Fouled misses are left out because the box score does not count them as attempts (the
dataset's `KNOWN_ISSUES.md` says so). Made shots on which the shooter was fouled are kept.

Checks that were run on the way (section 1 of the report):

- The shooter's tracked position matches the event location (median difference 0.000 ft,
  largest 2.9 ft).
- The closest defender distance, recomputed from the tracking, matches the event field on
  99.5% of shots.
- 88.6% of shots have both the shooter and the closest defender directly detected. The rest
  use at least one estimated position, which can be 4 to 5 ft off.

---

## How the comparison is done

Distance is the main thing that changes a shot's value, so everything is compared against
other shots from the same spot.

1. **Location baseline.** Each shot is compared with the average points of all shots in the
   same bin (three or not, 3 ft of distance). "vs location" below means points per shot
   above or below that average.
2. **Stratified AUC.** For each feature, the script asks how well it separates makes from
   misses inside three groups (rim, two-point jumper, three) and combines the answers. 0.50
   means no information beyond location.

Each "vs location" number in the report has a 95% margin next to it. If the gap is smaller
than the margin, treat it as noise.

---

## What it found

### Location

| Zone | Shots | FG% | PPS |
|---|---|---|---|
| Rim (8 ft or less) | 554 | 59.4% | 1.188 |
| Two-point jumper | 255 | 37.3% | 0.745 |
| Corner three | 99 | 34.3% | 1.030 |
| Three above the break | 414 | 33.6% | 1.007 |

The two-point jumper is the weakest zone. Corner and above-the-break threes can't be told
apart in this sample. Dunks are the best shot type (1.89 PPS, 37 shots) and floaters the
worst with a decent sample (0.60 PPS, 63 shots). The angle to the hoop shows nothing clear.

### Defensive pressure

This is the clearest effect, but it only shows once location is taken out. Raw FG% by
defender distance is flat (46%, 47%, 43%, 43%, 47%). The reason is that close defenders go
with rim shots and open shooters go with threes: 79% of shots with a defender inside 2 ft
are rim shots, and 76% to 77% of shots with a defender 6 ft or more away are threes.

| Closest defender | Shots | vs location (PPS) | 95% margin |
|---|---|---|---|
| under 2 ft | 199 | -0.168 | 0.142 |
| 2 to 4 ft | 510 | -0.051 | 0.094 |
| 4 to 6 ft | 331 | +0.045 | 0.130 |
| 6 to 10 ft | 212 | +0.127 | 0.178 |
| 10 ft or more | 70 | +0.251 | 0.294 |

Only the under-2-ft group is clearly below zero by itself, and the 10+ ft group is small.
Put together, shots with the closest defender 6 ft or more away score +0.158 PPS (282
shots) against -0.168 inside 2 ft. Closest defender distance is also the top feature in the
AUC ranking (0.572). The result is the same on the 1,171 shots where both players were
directly detected.

A defender in the shot lane goes with a lower FG% (39.8% against 53.3% for a clear lane),
but the gap to the location baseline is modest. Closing speed and help defenders near the
hoop add little. Help defenders change which shots are taken, not how much they are worth:
with 3 or more near the hoop, 75% of shots are rim shots, with 0 or 1 only 14%, and PPS is
about the same (1.05 against 1.02).

### Movement

- Catch-and-shoot (event flag): +0.089 vs location, against -0.070 for the rest. AUC 0.552.
  This is the event flag. The shot type `catchAndShoot` (228 shots) is narrower and sits
  below its baseline (-0.063), so don't mix the two up.
- Fewer dribbles is better: AUC 0.453. No single bucket is clear on its own (0 dribbles is
  +0.082 with a margin of 0.096).
- Time from touch to release: 1 to 1.5 s is the best bucket (+0.202, margin 0.168, 175
  shots). 2.5 s or more is -0.080 (504 shots).
- Shooter speed, distance moved and driving toward the hoop show nothing significant.

### Spacing

Weak. Only the mean distance to the four teammates is significant (AUC 0.544): more room
around the shooter goes with more makes. Team spread, defence spread and open teammates are
within noise. The bigger effect of spacing is on which shots are taken: the share of threes
goes from 28% to 40% to 48% as the offence spreads out.

### Game context

It changes the shot mix far more than the value of a shot.

- Shot clock: the best bucket is 12 to 16 s left (+0.131, margin 0.127). The last 4 s has
  the lowest PPS (0.889) but the gap to baseline is within noise. What does change is the
  mix: 50% threes and 28% rim shots in the last 4 s.
- Transition (1.213 PPS) and chances that start with a turnover (1.22 PPS) score well, but
  both gaps to baseline include zero. Part of it is mix: 56% of transition shots are at the
  rim, against 40% in the half court.
- No pass before the shot: -0.219 (margin 0.161, 153 shots), the one clear negative here.
  74% of these are rim shots, and the script doesn't split them by shot type, so the cause
  is open.
- Score margin, quarter, late-and-close and minutes played show nothing reliable.

### Ranking

8 of the 30 features have a 95% range that excludes 0.50. About 1.5 would pass by luck.

| Rank | Feature | AUC |
|---|---|---|
| 1 | Closest defender distance | 0.572 |
| 2 | Catch-and-shoot | 0.552 |
| 3 | Dribbles before the shot | 0.453 |
| 4 | Mean distance to teammates | 0.544 |
| 5 | Defender in the shot lane | 0.456 |
| 6 | Distance to the hoop (inside a zone) | 0.457 |
| 7 | Defenders within 6 ft | 0.458 |
| 8 | Seconds from catch to release | 0.458 |

By group, pressure is furthest from 0.50 (0.038 on average), then movement (0.032),
spacing (0.021), location (0.016) and context (0.013). All of these are small. The best
single AUC is 0.572.

The vendor `shotQuality` score points the same way inside the same zones: it correlates
with defender distance (+0.51), defenders within 6 ft (-0.40) and catch-and-shoot (+0.29).
That is a consistency check, not independent proof. The vendor model probably uses similar
inputs.

---

## The short answer

A better shot is taken from a better place, with the closest defender further away, off
the catch or after few dribbles, and with some room around the shooter. The clock and the
score mostly change which shots a team takes, not how good a given shot is.

---

## What it won't tell you

- It is 10 games and 1,322 shots. A single AUC is uncertain by about 0.03, and many of the
  bucket gaps are inside their margins. Buckets with fewer than 25 shots are marked "thin"
  in the report.
- These are associations. Better players get better looks, and only location is controlled
  for.
- Positions come from broadcast video. The average error is about 1.5 ft, and 4 to 5 ft when
  a position is estimated.
- The features come from the frame at release and two earlier frames (0.5 s and 1 s), not the
  whole possession. A screen or a cut earlier in the possession isn't seen.
- 30 features were tested, so a few "significant" results may be luck.
- No model was fitted to see how much each group adds. The numbers here are tables and
  rankings only.

---

## When something goes wrong

**`'python' is not recognized`.** Python isn't installed, or it isn't on the PATH. Try `py`
instead of `python`.

**`FileNotFoundError`.** You're in the wrong folder. Run `cd c:\Integration\data_analyze_b`
first.

**It seems stuck.** The tracking files are large, and each one is read once. The whole run
takes about 7 to 20 seconds on the machines it was checked on (7.0 s in the latest check). Slower disks take longer.

**The numbers differ from this page.** Check that `analysis/project.py` and the data folder
are unchanged. Nothing in the script is random.
