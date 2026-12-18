# Shot Quality: 1-Minute Spoken Script (method + results)

**Question:** What makes one shot better than another?
**Length:** about 140 spoken words, roughly 55 to 60 seconds at 150 words a minute.
**Source of every number:** `analysis/SHOT-QUALITY.md` (10 tracked games, 1,322 shots).

---

## The script (read this, one minute, whole)

> *(0:00, the question and the method)*
>
> What makes one shot better than another? I analyzed 1,322 shots from ten ACB games,
> using event data joined to tracking of all ten players at the moment of release. For
> each shot I built thirty features, then compared it only with shots from the same
> spot, so distance doesn't hide everything else.
>
> *(0:22, the findings)*
>
> Location comes first: rim shots are worth 1.19 points, two-point jumpers just 0.75.
> Next is pressure: a defender six feet or more away adds 0.16 points, and inside two
> feet costs 0.17. It is the strongest single factor. Movement helps: catch-and-shoot
> and few dribbles. A shot with no pass before it costs 0.22. Spacing and game context
> mostly change which shots are taken, not how good they are.
>
> *(0:50, the answer and caveat)*
>
> So a good shot is close, open, and created by ball movement. Caveat: ten games,
> associations, not causes.

---

## Method cheat sheet (for questions)

1. Data: SkillCorner open data, Liga ACB 2025-26, 10 games with events plus tracking
   (all ten players, 25 frames a second).
2. Join: shot event + tracking at release, and 0.5 s and 1 s earlier.
3. 30 features: pressure, movement, spacing, game context, location.
4. Cleaning: 1,459 shots, minus 111 fouled misses and 26 with no location = 1,322.
5. Checks: defender distance matches the event record on 99.5% of shots.
6. Control: each shot is compared with the average points of shots in the same location
   bin; features are ranked by AUC inside rim, two-point jumper and three, with 95%
   ranges (8 of 30 pass; about 1.5 would by luck).
7. Reproducible: `python analysis/shot_quality.py`, only Python, about 7 s, no randomness.

## Results cheat sheet

1. Location: rim 1.19 vs two-point jumper 0.75 points per shot.
2. Pressure: defender 6+ ft away +0.16, inside 2 ft -0.17 (vs the same location).
3. Movement: catch-and-shoot and few dribbles are good; no pass before the shot -0.22.
4. Spacing and context: change shot mix (more threes when spread out, late shot clock),
   not shot value.
5. Caveat: 10 games, associations only.

## Delivery notes

- Pause before the key numbers: 1.19 vs 0.75, +0.16 vs -0.17, and -0.22.
- If you show one visual, use the defender-distance table (section "Defensive pressure").
- Likely question: "Why is raw FG% flat by defender distance?" Close defenders go with
  rim shots and open shooters with threes, so the effect only shows once location is
  taken out.
- Likely question: "Is this causal?" No. Better players get better looks, and only
  location is controlled for.
