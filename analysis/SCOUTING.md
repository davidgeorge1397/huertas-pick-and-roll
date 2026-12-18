# Player Scouting: `scouting.py`

`project.py` studies one player (Marcelinho Huertas) in depth. `scouting.py` applies
the same method to every player the data can judge, and writes the result in scouting
language: what a player is good at, how he is usually defended, which defence slows him
down and which one helps him.

I built it in two steps. First a scouting card for each of the 26 busiest
pick-and-roll handlers, then league-wide boards for four roles.

If a term is unfamiliar (pick, coverage, PPP, direct pick and so on), look it up in
`GLOSSARY.md`.

---

## 1. Running it

```
python analysis\scouting.py                     cards, sheet and boards (about 1,330 lines)
python analysis\scouting.py --section cards     the 26 handler cards and the one-page sheet
python analysis\scouting.py --section boards    the four role boards only
python analysis\scouting.py --player "Perry"    one player: his rank in every role (and his card)
python analysis\scouting.py --top 0             boards list every qualifying player
python analysis\scouting.py > my_scouting.txt   save it (use a NEW file name)
```

It needs Python 3 and nothing else. It reads the three season tables (293 of 327 games)
and writes nothing. Everything goes to the screen. The thresholds, loaders and the
points-per-pick error formula are imported from `project.py`, so the two scripts always
agree. Huertas's card shows exactly the numbers of `project_report.txt`: 664 picks,
0.914 PPP, under 1.160, switch 0.676.

---

## 2. What it prints

| Part | What | Who is in it |
|---|---|---|
| Data notes | Rows per table, traded players, players merged from two ids | Everyone |
| 1. Handler cards | One card per handler: volume, points per pick, how his picks end, how opponents defend him and what each coverage costs him, screen location, shooting, drives, and a scouting call | The 26 handlers with 250+ direct picks (the `project.py` peer group) |
| 2. Scouting sheet | The 26 on one page, sorted by how much the coverage matters for them | The same 26 |
| 3. Role boards | League rankings for shooters, pick-and-roll handlers, screeners (roll and pop men) and drivers | Everyone above a minimum volume (below) |
| Player lookup | `--player TEXT` gives his rank on every board, or why he isn't ranked, plus his card if he has one | Any name containing TEXT (accents ignored, both ids of a merged player match) |

### 2.1 Reading a handler card

```
HOW OPPONENTS DEFEND HIM, AND WHAT EACH COVERAGE DOES (points per pick)
  coverage  picks  share    PPP  vs own  shrunk  rough 95% range   reading
  over        431  64.9%  0.907  -0.007  -0.007  -0.018 to +0.004  neutral *
  under       119  17.9%  1.160  +0.246  +0.135  +0.027 to +0.244  helps him (clear)
  switch      111  16.7%  0.676  -0.238  -0.070  -0.156 to +0.016  slows him (lean)
```

| Column | Meaning |
|---|---|
| `share` | How often opponents chose this coverage against him, so his usual defence. |
| `PPP` | Points his team scores per pick against this coverage. |
| `vs own` | That PPP minus his own season PPP (the raw effect, as in `project.py` step 3B.4). |
| `shrunk` | The same effect after noise adjustment (section 3). This is the number to trust. |
| `rough 95% range` | Where the true effect probably lies. |
| `reading` | Seen from the defence's side. "Clear" means the range excludes zero. "Lean" means it points one way but the range includes zero. "Neutral" means within +/-0.02 PPP. |
| `*` | For this coverage the data show no real differences between handlers, so every handler gets the league-wide effect. |

The scouting call at the end of each card turns this into advice. "Defend with" is the
coverage with the most negative shrunk effect, with its confidence and a rough
points-per-game value that is an upper bound. "Avoid" is the coverage that helps him
most. "Screen location" appears only when the best and worst location differ by more
than the 0.15 PPP rule of `project.py`.

### 2.2 The role boards

| Board | Minimum volume | Ranked by | Also shown |
|---|---|---|---|
| Shooters | 150 field-goal attempts (as in `analyze.py`) | Field-goal points per attempt (2 x eFG%) | Vendor `points_per_shot` (with free throws), 3PA share, 3P%, off-dribble share, contested share |
| Pick-and-roll handlers | 100 direct picks | Points per pick | Picks per game, score / shot-creating pass / turnover shares, raw coverage spread and worst coverage |
| Screeners | 150 direct picks as screener | Points per pick as screener | Score share, 2-point make rate, "pop" share (threes) |
| Drivers | 100 drives | Points per drive | Success, blow-by, kick-out, turnover and foul-drawn shares |

Every board shows the raw value, its `+/-` standard error, and the noise-adjusted value
`adj` that sets the order.

---

## 3. The method

1. **Same metrics as the report.** Points per pick and per drive count twos, threes,
   assists and turnovers. "Total" rows of traded players are dropped, and a traded
   player is scouted once per club.
2. **Every number carries an error bar.** `+/-` uses the approximation from
   `project.py` for points per pick and drive. For field-goal points per attempt it
   uses the exact formula (each attempt scores 0, 2 or 3).
3. **Noise-adjusted rankings (empirical-Bayes shrinkage).** This is the method of
   `ml_analysis\ml_project.py` Model 2, written in plain Python. The spread of raw
   values is split into sampling noise and real differences between players. Each raw
   value is then pulled toward the group average by the amount its sample size
   deserves. A hot streak over 150 picks can't outrank a steady 600-pick season.
4. **Coverage effects are shrunk the same way.** For each coverage, the effect of every
   card holder with 30+ picks against it is shrunk toward the league-wide effect. The
   rough 95% range also counts the uncertainty of that league-wide mean.
5. **Minimum samples follow `project.py`:** 250 picks for a card, 20 picks before a
   coverage or location split is read, and 30 picks for a coverage to be shrunk.
6. **Two ids, one person.** The 8 people in `player_id_aliases.csv` who appear in these
   tables under two ids are merged into one row per club. Counts are summed and every
   rate is recomputed from the counts. I checked that each formula reproduces the
   vendor's own column exactly on every unmerged row (0 mismatches).
7. **The vendor's `points_per_shot` includes free throws.** It is points divided by
   (FGA + 0.44 x FTA), checked exactly. So the shooter board ranks by field-goal points
   per attempt, whose error bar is exact, and prints the vendor value next to it.

---

## 4. What it finds

**The 26 handler cards**

- **Huertas** is still the clearest case, but smaller than the raw numbers say. The raw
  spread is 0.484 PPP. After noise adjustment it is 0.205, still the largest of the 26.
  Going under clearly helps him (+0.135, and the range excludes zero). Switching slows
  him, but only as a lean (-0.070, range -0.156 to +0.016, the same shrunk value as
  `ml_project.py` Model 2). That is worth about 1.7 points per game at most, instead of
  the report's raw 5.8. Screen location matters: 0.950 PPP in the middle against 0.716
  at step-up (1.9 standard errors).
- **No handler has a "clear" best coverage.** 19 of 26 have only a lean and 7 have none
  at all. Switch is the recommended coverage for 18 of them, and under for one.
- **Going under is the coverage to avoid** for 21 of the 26.
- After Huertas, the most coverage-dependent are Mavra, Dejulius, Spissu and Campazzo.
  The most scheme-proof are Punter, Batemon and Neto, so play your base defence against
  them.
- Some raw spreads look big but collapse after adjustment (Perry 0.430 to 0.033,
  Montero 0.488 to 0.033, T. Forrest 0.439 to 0.026). Those are small splits and mostly
  noise.

**The role boards (top of each)**

| Board | Qualifying | Noise share of the spread | Top 3 (noise-adjusted) |
|---|---|---|---|
| Shooters | 108 | 41% | Shermadini 1.306, Cacok 1.267, Brankovic 1.258 (all bigs, close-range shots) |
| Handlers | 81 | 41% | Huertas 0.874, Brizuela 0.857, Punter 0.818 |
| Screeners | 55 | 29% | Pradilla 0.372, Vesely 0.369, Kurucs 0.366 (Kurucs is a "pop" threat: 56% threes) |
| Drivers | 69 | 49% | Huertas 0.750, D. Robinson 0.682, Samuels 0.679 |

"Noise share" is how much of the spread between players sampling luck alone would
produce. On the drivers board it is about half, so ranks a few places apart aren't
meaningfully different. On the screeners board most of the spread is real.

---

## 5. Limits: read these before using a card

- **Offence only.** The season tables describe what attackers do. Nothing here rates a
  defender.
- **Coverage labels come from the vendor's model,** not from a coach watching video.
- **Leans are hypotheses, not instructions.** Check them on video before a game plan.
- **The points-per-game value is an upper bound.** It assumes he never adapts and the
  coverage is used on all his picks.
- **Small coverages are thin.** Ice and blitz rarely reach 20 picks for anyone, so the
  cards mostly compare over, under and switch.
- **Merged players:** `games_played` is the sum over both ids and may count a game
  twice, so their per-game figures can run low (Needham, Vildoza, Perez and five
  others; the data notes list them).
- **Not context-adjusted.** Teammates, opponents and game state are not controlled for.

---

## 6. How it fits the rest of the project

| | `project.py` | `scouting.py` |
|---|---|---|
| Players | One (Huertas), in depth | Everyone above a minimum volume |
| Data | Season tables, events and tracking of one game | Season tables only |
| Output | The hypothesis test and the report numbers | Scouting cards, a sheet and role boards |
| Noise handling | Raw effect plus a noise warning | Every effect and ranking noise-adjusted |
| Needs | Python 3 | Python 3 (imports `project.py`) |

Neither script changes the other's output. `report.txt` and `project_report.txt` still
match fresh runs line for line.
