# Elevator Pitch Script: 90 seconds

**Project:** How to Stop the Best Pick-and-Roll Player in Spain
**Format:** video or audio recording, 1:30 at most
**Length:** about 220 spoken words, roughly 88 seconds at 150 words a minute, which leaves a little room

---

## Terms used in the pitch

So you know what you are saying. Full definitions are in `GLOSSARY.md`.

- **Pick-and-roll**: the most common play in basketball. A teammate blocks the path of the
  defender guarding the ball (the block is the **pick**, also called a **screen**), then
  turns and runs to the basket (the **roll**).
- **Ball handler**: the player with the ball, who uses the screen. Here: Huertas.
- **Coverage**: the defence's choice of how to deal with the screen. You mention three:
  - **Over**: the defender chases over the top of the screen and stays attached. The neutral
    default.
  - **Under**: the defender takes the short cut behind the screen. Faster, but it leaves the
    handler briefly open for a jump shot.
  - **Switch**: the two defenders trade who they guard, so nobody has to run around the
    screen. It leaves a **mismatch**, a small guard marked by a big man or the other way
    round.
- **Points per pick**: the number you quote ("nought point nine-one"). Each time he uses a
  screen, how many points does his team score on average? It counts his own shot, a pass
  that leads to a teammate scoring, and turnovers that produce nothing. For scale: **0.71**
  is average for a busy handler and **0.91** was his season figure.
- **Off the dribble**: beating your defender one-on-one, with speed and ball handling and no
  screen to help. A switch forces him to do exactly this, and the tracking data hints he is
  slow at it (in the one game where he was tracked).
- **Tracking data**: where all ten players were standing, recorded 25 times a second and
  taken from TV footage by computer vision. It lets you say "his top speed ranks eighteenth
  of twenty-three in the one game we have for him."
- **Two-point shooting**: how often his shots from inside the three-point line go in. His
  falls from 81% to 32% against a switch.
- **Outlier**: a value far from the rest of the group. The caveat that matters: switching is
  not a general cure for pick-and-roll across the league. Huertas in particular is unusually
  vulnerable to it, and that is what makes it a scouting edge.

---

## The script

> *(0:00, the hook)*
>
> Marcelinho Huertas is the best pick-and-roll player in Spain. He runs more of them
> than anybody in the ACB, six hundred and sixty-four, and he scores more efficiently
> on them than anybody. Nought point nine-one points per pick. Number one in both.
>
> *(0:18, the turn)*
>
> But I split that number by how the defence guarded the screen, and it falls apart.
> When teams go *under* the screen, he's at one-point-one-six per pick, the best mark
> of any busy handler against any coverage. When they *switch*, he drops to nought point
> six-eight. That's *below* the average for a busy handler.
>
> *(0:38, the why)*
>
> The tracking data hints at why. A switch leaves him one-on-one against a bigger
> defender, and in the one game we can measure, his top speed ranks eighteenth out of
> twenty-three players on the floor. That's a hint, not proof. His two-point shooting
> falls from eighty-one percent to thirty-two.
>
> *(0:58, the recommendation)*
>
> So the recommendation is one line: **switch every screen he touches, and never go
> under.** On his volume that's about six points a game, and half the games in this
> dataset were decided by five or fewer.
>
> *(1:12, the caveat)*
>
> One thing I want to be clear about: this doesn't work on everyone. League-wide,
> switching barely matters. Huertas is the outlier, and that's what makes it a
> scouting edge.

---

## Delivery notes

**Pacing.** About 150 words a minute. Don't rush the three numbers: 1.16, 0.68 and "18th of
23" (one game, so say it as a hint). They carry the argument. Pause briefly before each.

**Numbers to say aloud.** Only four matter: **664** picks, **1.16** against under, **0.68**
against a switch, and **6 points** a game. The rest is detail for the report, not the pitch.

**Tone.** Confident, not salesy. The final caveat is deliberate. It shows you understand the
limits of the finding, and it answers the obvious "so should everyone switch?" before
anyone asks.

**If you record video,** show one visual: the three-bar coverage chart from section 4.1 of
the report. Bring it up at the 0:18 mark, when you say "it falls apart."

---

## The 15-second version

If you only get one sentence:

> Huertas leads the ACB in pick-and-roll volume and efficiency, but switch the screen
> instead of going under it and he goes from the best handler in the league to a
> below-average one, which is worth about six points a game.

---

## Likely questions

**"Isn't 111 picks a small sample?"**
It's enough to show the direction, not a precise size. His switch penalty is 1.75 standard
deviations below the peer mean (second worst of 26), and the shooting splits and the speed
hint point the same way. But those signals come from the same few hundred screens and one
tracked game, so they aren't independent proof. I also checked how much of the gap could be
luck: a shrinkage estimate cuts the -0.24 to roughly -0.07. The direction survives. Treat the
full size as an upper estimate.

**"Why doesn't every team already do this?"**
Sixty-five percent of the time they default to going over the screen. Switching is a
scheme-wide commitment that most teams don't make for one player. Going under, which
opponents choose on 18% of his screens, is the one thing you must not do.

**"Would this survive him adapting?"**
Probably not fully. I present it as an upper bound for a first meeting. That's why the report
also includes Tenerife's counters: re-screening, and using him as the screener.
