# How to Stop the Best Pick-and-Roll Player in Spain

A sports analytics study built on SkillCorner open data.

**Subject:** Marcelinho Huertas, Lenovo Tenerife, Liga ACB 2025-2026
**Data:** SkillCorner Open Data (Basketball), broadcast tracking, 293 games
**Files:** this report, `project.py` (the code), `project_report.txt` (full output), `PITCH.md` (90-second script)

---

## Terms used in this report

Every term in the project is defined in `GLOSSARY.md`. This section covers the ones you
need to read this report, in the order they come up.

**Basketball**

| Term | Meaning |
|---|---|
| **Pick** / **screen** | The same thing. A teammate stands in the path of the defender guarding the ball, and the defender runs into him and loses a step. The most common play in basketball. |
| **Pick-and-roll** | The play built on that: one player screens, then "rolls" toward the basket for a possible pass. |
| **Ball handler** / **handler** | The player with the ball, the one who uses the screen. Here: Huertas. |
| **Screener** | The teammate who sets the screen. For Tenerife, usually Shermadini. |
| **Direct pick** | The data provider's own flag: the screen ended with a shot, an assist chance or a foul by the handler or the screener right after it. That is about half of all pick events (counting every event roughly doubles the figure). The season tables count only direct picks, so this report does too. |
| **Mismatch** | What a switch can cause: a small guard guarded by a big man, or the other way round. It normally favours the attacker. The working explanation here is that Huertas has little speed to exploit it (one tracked game, so a hint and not proof). |

**The five coverages.** A coverage is the defence's choice of how to handle the screen.
The dataset labels every screen with which one was played, and that one field is what makes
this project possible. A normal box score can't tell you.

| Coverage | What the defence does |
|---|---|
| **Over** | The defender chases the handler over the top of the screen and stays attached. The neutral default. |
| **Under** | The defender takes the short cut behind the screener. Faster, but it gives up an open jump shot. |
| **Switch** | The two defenders trade assignments, so nobody has to run around the screen. The screen does nothing, but it creates a mismatch. |
| **Ice** | The defender refuses the screen and forces the handler sideways toward the sideline. |
| **Blitz** | Both defenders attack the ball at once, hoping to force a rushed pass. |

**Where the screen is set.** **Middle** is the centre of the floor, where the attacker can
go either way. **Wing** is out to the side. **Step-up** is near the sideline, angled to cut
off one direction, so it restricts the attacker more.

**Measurements**

| Term | Meaning |
|---|---|
| **PPP, points per pick** | The central number. Each time he uses a screen, how many points does his team score on average? It counts his own shot, a pass that leads to someone else scoring, and turnovers that produce nothing. For scale: **0.715** is the average busy handler, **0.914** is his season figure (best in the league), **0.676** is against a switch. |
| **PPS, points per shot** | Points scored divided by shots taken. A three counts as three. |
| **FG / FGA / FGM** | Field goal (any shot from the floor, not a free throw) / attempted / made. |
| **FG2% / FG3%** | Shooting percentage on two-pointers / three-pointers only. |
| **Why not plain FG%** | A percentage can't compare a two with a three. 40% on threes (1.20 points a shot) beats 45% on twos (0.90), but the percentages say the opposite. So everything here is in points. |
| **Shot rate (2pt / 3pt)** | Of the shots he took, the share that were twos and the share that were threes. It shows that a switch pushes him out of his preferred range. |
| **Shoot% / Pass% / Turnover% / Score%** | Out of the screens defended a given way, how often he shot, passed, lost the ball, or the possession produced points. These are rates per screen. |
| **Assist** | A pass that directly leads to a teammate scoring. |
| **Assist opportunity** | A pass that should have scored: the teammate got a good look but missed. It matters here because his assist opportunities go up against a switch, which suggests the switch hurts his finishing and not his vision. |
| **Turnover (TO)** | Losing the ball without a shot. |

**Method and statistics**

| Term | Meaning |
|---|---|
| **H1** | The claim being tested: his production is scheme-dependent. |
| **H0** (null hypothesis) | The boring default: his efficiency is flat across coverages, so he is coverage-proof. "H0 is rejected" means the data fits that explanation badly enough that we stop believing it. |
| **Pre-registered** | The decision rule was written down before seeing the result. Without that you can always pick the threshold that makes your finding look best afterwards. |
| **Threshold / decision rule** | The line agreed in advance: 0.150 PPP. The result was 0.484, which is 3.2 times the line. |
| **Spread** | Best value minus worst. 1.160 - 0.676 = 0.484 PPP. I suggest it as a reusable scouting number. |
| **Baseline** | His own season figure (0.914 PPP), which each coverage is compared against. |
| **Peer group** | The 26 handlers with 250 or more direct picks, so his numbers are judged against similar players. Their 0.715 average is the "peer average" used throughout. |
| **n** (for example "n = 111") | Sample size: how many events a figure rests on. Bigger is more trustworthy. |
| **Minimum-volume gate** | A rule that drops figures built on too few events: 250+ picks for the peer group, 20+ for any coverage split. It is why ice (2 picks) and blitz (1) are reported as unknown and not given a made-up number. |
| **Standard deviation (std dev, "sigma")** | How spread out a set of numbers is. Small means clustered near the average, large means widely spread. |
| **"1.75 standard deviations below the mean"** | A way of saying how unusual one value is. Beyond about 2 is rare. Huertas sits 1.75 below the peer average (second lowest of 26), so he is an **outlier**, although part of that distance is sampling noise (see section 3.3). |
| **Outlier** | A value far from the rest of the group. The argument leans on this: switching is not a general cure for pick-and-roll, but it hurts him far more than most. |
| **Percentile / p95** | Position in a ranked group out of 100. "22nd percentile for speed" means 78% of players were faster. **p95** is the 95th-percentile value, used as "typical top speed" because the single highest reading is usually a tracking glitch. |
| **Correlation (r)** | How strongly two things move together, from -1 to +1. 0 means unrelated. Volume and efficiency correlate at only r = 0.38 here (weak), which is why leading both lists is unusual. |
| **Ground-truth validation** | Checking data against an outside fact and not against itself. Here: rebuilding all ten final scores and comparing them with the official results. |
| **Grain** | What one row of a table stands for. Here: one player, one team, one season. |
| **Expected value** | The average payoff of a decision, worked out in advance. Here: about 5.8 fewer points conceded per game. |

**Data**

| Term | Meaning |
|---|---|
| **Broadcast tracking** | Player and ball positions taken from ordinary TV footage by computer vision, with no sensors in the arena. Cheap and widely available, but less accurate, which is why the quality checks matter. |
| **Aggregates** | Season totals already added up, as CSV spreadsheets with one row per player. The picks file has about 700 columns because it splits everything by coverage, location and outcome. |
| **Dynamic Events** | The per-game event layer: 20 lists (shots, picks, drives, free throws, possessions...) describing everything that happened. |
| **Frame / fps** | One snapshot of where everyone was standing. This data is **25 fps**: 25 snapshots a second, roughly 120,000 to 175,000 per game. |
| **`isDetected`** | A flag that is 1 when the software actually saw the player and 0 when it guessed from surrounding frames. Seen positions average 0.84 ft of error and guessed ones 4.36 ft, five times worse. All physical measurements here use seen positions only. |
| **`bhrDefType`** | The raw field name for "ball handler defender type", meaning which coverage was played. The most important field in the project. |
| **`KNOWN_ISSUES.md`** | A file the dataset's publisher ships listing the flaws in their own data. Reading it changed three decisions here. |
| **ft/s** | Feet per second, the unit for speed in the tracking data. For scale: his mean was 5.76 and his p95 was 13.49. |

---

## Summary

Marcelinho Huertas is the most productive pick-and-roll ball handler in the Spanish ACB.
He runs more of them than anyone (664 direct picks, first in the league) and scores more
on them than anyone (0.914 points per pick, first of 26 high-volume handlers, 28% above
the peer average).

That single number hides a weakness. Split by how the defence guards the screen, he is
three different players:

| Coverage | Picks | Points per pick | Verdict |
|---|---|---|---|
| **Under** the screen | 119 | **1.160** | Elite. The best handler-coverage mark in the 26-handler sample |
| **Over** the screen | 431 | 0.907 | Very good |
| **Switch** | 111 | **0.676** | **Below** the 0.715 peer average |

The gap between his best and worst coverage is **0.484 points per pick**, more than three
times the 0.150 threshold I set before looking at the data. Against a switch, the best
pick-and-roll handler in the sample becomes a below-average one.

The recommendation is cheap to carry out: switch every screen he handles, and never go
under. On his current volume that is worth up to about **5.8 fewer points conceded per
game**, and five of the ten fully tracked games in this data were decided by five points
or fewer.

---

## 1. Objective and hypothesis

### The question

I wanted a question with a decision attached to it, not just a description. So:

> **If you have to play Lenovo Tenerife next week, how do you defend Marcelinho
> Huertas? And if you are Tenerife, which coverage should you be attacking?**

### Why this subject

I did not pick the player first. I went through all 314 player-team rows in the season
pick-and-roll table looking for someone unusual. Huertas stood out because he leads the
league in both usage and efficiency, which is rare: across the 26 high-volume handlers, the
correlation between volume and efficiency is only **r = 0.38**. Being top of both lists is
a real outlier and not an effect of where I drew the sample line.

That changed the question from "is he good?" (he plainly is) to "is his production
robust, or does it depend on how he is defended?"

### Hypotheses, written before the analysis

- **H1**: his production is **scheme-dependent**. His efficiency varies a lot by coverage,
  and at least one common coverage pushes him below the peer average (the 26 high-volume
  handlers).
- **H0**: his efficiency is flat across coverages. He is coverage-proof and there is
  nothing to exploit.

### Decision rule, fixed in advance

Reject H0 if the spread between his best and worst trusted coverage is more than **0.150
points per pick** (about 21% of the 0.715 peer average). The code applies that one rule.
The peer-group check (3.3) and the confidence intervals are reported next to it to show
how far the result can be trusted, because the best-minus-worst gap of noisy estimates is
biased upwards. Fixing the threshold first stops the analysis from turning into a search
for whatever number looks most dramatic.

---

## 2. Data: sources, quality, preparation

### 2.1 Source

**SkillCorner Open Data (Basketball)**, Liga ACB 2025-2026. This is broadcast tracking
data: player and ball positions taken from TV footage by computer vision, with no hardware
in the arena. Three layers are used:

| Layer | Content | Scale |
|---|---|---|
| Season aggregates | 3 CSVs: shots, drives, picks | 301-326 rows each (314 usable pick rows), up to about 700 columns |
| Dynamic Events | 20 event families per game | 10 games, about 72,000 records |
| Raw tracking | player/ball positions at 25 fps | 10 games, 344 MB compressed (30-44 MB each) |

The pick-and-roll table is the key asset. It splits every handler's production by the five
coded defensive coverages (over, under, switch, ice, blitz), which is exactly what my
question needs and what a normal box score can't give.

### 2.2 Quality checks

I treated the data as untrusted until the checks passed.

| Check | Result | Action |
|---|---|---|
| Duplicate player IDs | 9 people carry two ids (18 rows in the alias file) | Checked: merging them leaves the 26-handler peer group unchanged |
| Traded-player double counting | 5 `team_name = "total"` rows | **Excluded** from all sums |
| Grain uniqueness | 314 rows, 314 unique player-team keys | 0 duplicates |
| Coverage split integrity | 22,085 total vs 22,083 summed | **99.99%** accounted for |
| Ground-truth validation | see below | Passed 10/10 |

### 2.3 The check that matters most

Before trusting any derived number, I rebuilt every final score from scratch using only
tracking-derived shot and free-throw events. That is the method the dataset's own
`KNOWN_ISSUES.md` recommends.

| gameId | Score rebuilt from events | Official (home-away) | Match |
|---|---|---|---|
| 114086 | Baskonia 97 - Gran Canaria 75 | 75-97 | Yes |
| 114243 | Granada 68 - Manresa 83 | 83-68 | Yes |
| 178442 | Andorra 98 - Bilbao 102 | 98-102 | Yes |
| 184439 | Tenerife 95 - Real Madrid 90 | 90-95 | Yes |
| 191313 | Breogán 94 - Zaragoza 95 | 94-95 | Yes |
| *(and 5 more)* | | | Yes |

**10 of 10 exact.** The event detection is not an approximation of the box score. It
reproduces it exactly, and every conclusion below rests on that.

### 2.4 Preparation rules

- **Points per pick (PPP), never FG%.** A percentage can't compare a two with a three.
- **Direct picks only**, as the data dictionary says (raw pick counts roughly double).
- **Minimum-volume gates:** 250+ picks for the peer group, 20+ for any coverage split.
- **Tracking filtered on `isDetected`.** Directly detected positions average 0.84 ft of
  error against 4.36 ft for extrapolated ones, a 5x difference that matters for any speed
  or distance measure.

---

## 3. Analysis

### 3.1 Is the subject worth studying?

Among the 26 handlers with 250+ direct picks:

```
handler                  team                    picks     PPP  volume
Marcelinho Huertas       Lenovo Tenerife           664   0.914  ########################## <<<
Dominik Mavra            Leche Rio Breogan         602   0.757  ########################
DeWayne Russell          Leche Rio Breogan         573   0.794  ######################
Shannon Evans            BC MoraBanc Andorra       572   0.715  ######################
Otis Livingston II       Basquet Girona            567   0.794  ######################
David Dejulius           CB UCAM Murcia            563   0.794  ######################
Melwin Jan Pantzar       Bilbao Basket             531   0.597  #####################
...
Kevin Punter             BC Barcelona              255   0.890  ##########
```

- Peer average: **0.715 PPP**. Range: 0.543 to 0.914.
- Huertas: **0.914 PPP, rank 1 of 26**, +0.199 (+27.9%) above the average.

He is both the most used and the most efficient. An opponent has to have a plan for a
player like that.

### 3.2 The hypothesis test

**How opponents actually defended him** (664 direct picks):

```
coverage   picks   share  frequency
over         431   64.9%  ##############################
under        119   17.9%  ########
switch       111   16.7%  ########
ice            2    0.3%
blitz          1    0.2%
```

**His efficiency against each** (ice and blitz left out: 2 and 1 picks are too few):

```
coverage   picks      PPP   vs base  efficiency
under        119    1.160    +0.246  ##############################
over         431    0.907    -0.007  #######################
switch       111    0.676    -0.238  #################
```

| Test | Value |
|---|---|
| Best coverage for him | under, 1.160 PPP |
| Worst coverage for him | switch, 0.676 PPP |
| **Spread** | **0.484 PPP** |
| Threshold set in advance | 0.150 PPP |
| Peer group average | 0.715 PPP |

**H0 is rejected.** The spread is 3.2 times the threshold, and against a switch he falls
below the peer average: the best handler in the sample is reduced to a below-average one.

### 3.3 Is this real, or small-sample noise?

If switching really suppresses handlers, the whole peer group should show it. Mostly it
doesn't:

- Only **14 of 26** handlers do worse against a switch than their own baseline.
- The peer-group mean effect is just **-0.024 PPP** (std dev 0.122).
- Some handlers do better against it: Kendrick Perry **+0.349**, Trent Forrest **+0.140**.

So "switch everything" is not a general answer to ACB pick-and-roll, and I'm not claiming
it is. What makes the finding useful is that Huertas is a strong outlier: at -0.238 he is
**1.75 standard deviations** below the peer mean, the second most affected handler of 26.
It is an instruction about one player, not a rule for the league.

**A caution on that z-score.** At these sample sizes, one handler's switch delta has a
standard error of 0.08 to 0.16 PPP (typically 0.11, his own is 0.09). That is about the
size of the 0.12 spread across handlers, so part of the spread is sampling noise and 1.75
overstates how unusual he is. An empirical-Bayes shrinkage estimate (`ml_analysis/ml_project.py`,
Model 2) finds that only about 13% of the variance between handlers is real and 87% is
noise. It pulls his -0.238 to about -0.07 (between -0.16 and -0.02, depending on the noise
assumed). The direction survives and the size is probably well below the raw figure, so
read -0.238 as an upper estimate.

### 3.4 Why it may work

The data lets me go past what happens toward why it might happen. These are associations
in observational data, not proof of cause.

**He shoots less and passes more:**

| Coverage | Shoot% | Pass% | Turnover% | Score% |
|---|---|---|---|---|
| over | 42.0% | 50.8% | 10.4% | 27.1% |
| under | 45.4% | 47.1% | 6.7% | 34.5% |
| **switch** | **28.8%** | **64.9%** | **12.6%** | **10.8%** |

**And when he does shoot, he finishes worse:**

| Coverage | 2pt rate | 3pt rate | **FG2%** | FG3% |
|---|---|---|---|---|
| over | 92.8% | 7.2% | 66.7% | 38.5% |
| under | 77.8% | 22.2% | **81.0%** | 58.3% |
| **switch** | 68.8% | **31.2%** | **31.8%** | 50.0% |

A drop from 81% to **31.8%** on two-pointers is large, though it rests on few attempts. His
shot mix also moves outward: the three-point rate goes from 7.2% (over) to 31.2% (switch),
a higher-variance mix.

**A possible physical reason, from the raw 25 fps tracking.** A switch isolates him against
a bigger defender, and the usual counter is to attack that mismatch off the dribble, which
takes burst speed. I streamed the 154,021 frames of game 184439 and filtered the speed
readings to directly detected positions:

| Metric | Value |
|---|---|
| Frames tracked | 50,192 (33.5 min of video presence) |
| Distance covered | 11,175 ft |
| Mean speed | 5.76 ft/s |
| p95 speed | **13.49 ft/s** |
| **Rank among 23 tracked players** | **18th, 22nd percentile** |

In this game he is in the slowest third of the players on the floor. That fits a switch
asking him to win with speed he may not have, but it is one game, so it is a hint and not
proof. His game looks built on timing, angles and passing, which all need the screen to
work.

### 3.5 What changes the interpretation

His assist rate does **not** fall against a switch (17.1%, against 17.6% versus under), and
his **assist-opportunity rate rises to 34.2%, his highest against any coverage.**

So the switch doesn't seem to break his vision. He keeps creating good looks, and they get
converted less often because the offence is going through less reliable finishers. That
matters because it tells Tenerife the fix is personnel in those spots, not asking Huertas
to do more.

---

## 4. Charts

### 4.1 The headline chart

```
points per pick, by coverage (each block = 0.026 PPP)

  under    |############################################   1.160  (n=119)
  over     |###################################            0.907  (n=431)
  switch   |##########################                     0.676  (n=111)
  season   |...................................            0.914
  peer avg |...........................                    0.715
           +----------------------------------------------
            0.00      0.25     0.50      0.75     1.00
```

### 4.2 Usage against vulnerability

| Coverage | Usage | His PPP | Assessment |
|---|---|---|---|
| under | 17.9% | 1.160 | **A gift to him** |
| over | 64.9% | 0.907 | Neutral default |
| switch | 16.7% | 0.676 | **The solution, and the least used** |

```
Scatter: coverage usage (x) vs his efficiency (y); one row = 0.05 PPP, one column = 2%
  PPP 1.20 |
  PPP 1.15 |         U
  PPP 1.10 |
  PPP 1.05 |
  PPP 1.00 |
  PPP 0.95 |
  PPP 0.90 |                                O
  PPP 0.85 |
  PPP 0.80 |
  PPP 0.75 |
  PPP 0.70 |        S
  PPP 0.65 |
  PPP 0.60 |
           +------------------------------------
            0%   10%  20%  30%  40%  50%  60%  70%
  U = under   O = over   S = switch
```

This chart is the core of the argument. The answer (S) sits at the bottom left: it works,
but opponents use it on only 16.7% of his picks. Meanwhile they give him his best coverage
(U) 17.9% of the time.

### 4.3 Shot chart: where his shots come from

```
  O = made, x = missed, * = both at that spot. Hoop marked H.
  +----------------------------------------------------+
  |                                                    |
  |                    O                               |
  |                                                    |
  |                O                                   |
  |                                                    |
  |       x  O    O                                    |
  |                   O                                |
  |                       *                            |
  |                                                    |
  |      H  O            xO                            |
  |                                                    |
  |                     x O                            |
  |                                                    |
  |       O              x                             |
  |                                                    |
  |                        x                           |
  |                                                    |
  |                                                    |
  |                                                    |
  +----------------------------------------------------+
   baseline                                    midcourt
```

This is a small sample. He appears in only one of the ten tracked games (game 184439), so
all 17 of his shots come from that game, and 11 of them went in (64.7%). Fourteen of the 17
are from 10 to 20 ft, one is at the rim (1.7 ft) and two are threes (one made). So his
shots are mostly mid-range jumpers, with little at the rim and little from three. If that
held over a full season it would help explain why taking the screen away hurts him, but 17
shots can't show that on their own.

---

## 5. Conclusions and recommendations

### 5.1 The scouting report

**Switch every on-ball screen Huertas handles**, including guard-to-guard screens. Accept
the size mismatch: the tracking evidence (one game) hints that he can't punish it with
speed (22nd percentile).

**Don't go under the screen.** It is the worst option available: 1.160 PPP, the best
handler-coverage mark in the whole peer sample. Going under gives up the pull-up he
converts at **81%** from two.

**Second, deny the middle.** He produces 0.950 PPP on middle picks (77.6% of his volume)
but only 0.716 on step-ups. Force the screen off-centre.

### 5.2 What it is worth

He runs 24.6 direct picks per game: 16.0 defended over and 4.4 under.

| Change | Calculation | Saving |
|---|---|---|
| Switch the 'over' picks | 16.0 x (0.907 - 0.676) | **3.7 pts/game** |
| Switch the 'under' picks | 4.4 x (1.160 - 0.676) | **2.1 pts/game** |
| **Total** | | **about 5.8 pts/game** |

For context, the ten fully tracked games were decided by 8.9 points on average, and **five
of the ten by five points or fewer** (1, 3, 4, 4, 5). About 6 points a game would be a
large effect against those margins.

Four caveats. First, this assumes he doesn't adapt. A player of his quality will, so treat
it as an upper bound for a first meeting. Second, switching has costs elsewhere (screener
mismatches, worse rebounding position) that this offence-only dataset can't price. Third,
I picked the worst coverage after looking at the same data, so part of the gap is selection
bias. Fourth, the shrinkage estimate in section 3.3 cuts his raw switch effect a lot
(-0.238 to about -0.07), so 5.8 points is an upper bound and not a forecast.

### 5.3 If you are Lenovo Tenerife

- **Re-screen right after the switch** to force a second rotation before the defence
  settles.
- **Use him as the screener** now and then, which turns the mismatch around.
- **Upgrade the finishers.** His assist-opportunity rate against a switch is his highest
  (34.2%), so the looks are being created. Put better shooters in those spots instead of
  asking him to score.
- **Attack early in the clock**, before the switched big man is set.

### 5.4 For recruitment

- **Profile:** an elite screen-dependent creator, not a self-sufficient isolation scorer.
  He is worth most on a roster with good screeners and real floor spacing, and least on one
  that needs a guard to win one-on-one.
- **Physical risk:** his speed is measured in one game only, so there is no trend. If he
  slows with age, the switch weakness could widen. That is a risk to price into a
  multi-year contract.
- **A reusable number:** the **PPP spread across coverages**. A low-spread handler is
  scheme-proof and safer to sign. A high-spread handler depends on the matchup and can be
  neutralised in a playoff series, where the same opponent gets several games in a row to
  find the answer. Huertas's spread is 0.484 PPP. How wide that is compared with the other
  25 handlers has not been worked out here (see next steps).

### 5.5 Limitations

- The aggregates are **offence only**, so this says nothing about his defence.
- **n = 111** picks against a switch is enough to show the direction, not a precise size.
- Coverage labels come from a **model, not a coach**, so soft switches and true switches
  may be mixed together in the edge cases.
- The switch effect is **not league-wide** (peer mean -0.024 PPP). It is specific to him and
  shouldn't be generalised. Even for him, the sampling noise on one handler's delta is about
  as large as the spread across handlers (section 3.3).
- **Ice and blitz can't be measured** here (2 and 1 picks). We don't know how he handles
  them. That is a gap a scouting department could fill with video.
- 293 of 327 season games are included, so 34 fixtures are not covered.

### 5.6 Next steps

1. Split by opponent to see which coaches have already found this.
2. Test for a time trend: is his switch efficiency falling over the season?
3. Extend to his main screener, Giorgi Shermadini (21 of his 38 direct picks in the tracked
   game), to look at the pairing and not just the individual.
4. Work out the coverage-spread number for all 26 handlers as a reusable scouting tool.

---

## Reproducing this

```
python analysis/project.py
```

Pure Python standard library, no pandas or numpy. It runs in roughly 7 to 10 seconds, most
of it reading the ten event files and one compressed tracking file (154,021 frames). A saved
copy of the full output is in `project_report.txt`. To make your own, redirect to a new
file name (`python analysis/project.py > my_report.txt`).

**Data credit:** SkillCorner Open Data (Basketball), Liga ACB 2025-2026.
