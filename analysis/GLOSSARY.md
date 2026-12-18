# Glossary

Every term and abbreviation used in this project is explained here, in simple words.
Terms are grouped by topic. Within each group, earlier entries help explain later ones.

Most entries have a short definition and then an **In this project** line that says
where the term shows up and what it means for the results. Some have a worked example.

If you are new to basketball, read section 0 first. It sets up four labels (A, B, D1,
D2) for the four people involved in every screen, and the rest of the glossary uses
them.

---

## 0. Who is who on the court

Most of the confusion in this project comes from mixing up who is attacking and who is
defending. This section sorts that out once.

**Two teams, two jobs.**

- **Offence (attack)** is the team that has the ball. It is trying to score.
- **Defence** is the team without the ball. It is trying to stop the other team
  scoring.
- **Guarding** and **marking** mean the same thing: a defender staying close to one
  particular attacker. Only defenders guard. An attacker never guards anyone.

**"Guard" has two meanings in basketball.** As a verb it means to defend against
someone. As a noun it is a position. A guard is a smaller, quicker player who usually
brings the ball up and handles it (Huertas is a guard). A big man (or "big") is a tall
player who usually plays near the basket (Shermadini is a big man). So "a big man
guarding a guard" means a tall defender trying to stop a small attacker.

**The four people in every screen.**

| Label | Name used in this project | Team | Has the ball? | Job in the play |
|---|---|---|---|---|
| A | Ball handler (raw data: `bhr`) | Offence | Yes | Uses the screen to get free |
| B | Screener (raw data: `scr`) | Offence | No | Stands still in D1's path to slow D1 down |
| D1 | Ball handler's defender | Defence | No | Guards A |
| D2 | Screener's defender | Defence | No | Guards B |

A and B are teammates, and so are D1 and D2. B blocks D1. B doesn't block A (his own
teammate) and doesn't guard anyone.

**What each person does, moment by moment.**

| Moment | A (ball handler) | B (screener) | D1 (guards A) | D2 (guards B) |
|---|---|---|---|---|
| 1 | Dribbles, with D1 close to him | Walks over toward D1 | Stays close to A | Follows B |
| 2 | Waits a split second | Stops right next to D1 and stands still | About to be blocked | Must decide how to help |
| 3 | Dribbles past B's shoulder | Stays still (a moving screen is a foul) | Runs into B or has to go around him | Does what the coverage says (section 2) |
| 4 | Free for a moment: shoots, drives or passes | Often turns and runs to the basket (the "roll") | Trying to catch up with A | Trying to recover |

**Coverage is the plan D1 and D2 use for moments 2 and 3.** There are five plans, and
section 2 explains them. In short:

| Coverage | What D1 (guarding A) does | What D2 (guarding B) does |
|---|---|---|
| Over | Squeezes between A and B and stays glued to A | Stays with B |
| Under | Goes behind B (the side nearer the basket), a shorter path, but leaves A open for a moment | Stays with B |
| Switch | Stops guarding A and takes B instead | Stops guarding B and takes A instead |
| Ice | Steps across so A can't use the screen at all | Stays near B, ready to help |
| Blitz | Keeps attacking A | Leaves B and also attacks A, so A faces two defenders |

The dataset records D1's choice in `bhrDefType` (the five coverages above). It records
D2's choice separately in `scrDefType`, with its own labels (soft, show, switch).

**Court words used in this glossary.**

- **Basket / hoop / rim:** the target. Everything is described relative to it.
- **Paint:** the painted rectangle in front of the basket. Most close shots come from
  here.
- **Three-point line:** the arc around the basket. A shot from beyond it is worth 3
  points, and a shot from inside it is worth 2.
- **Sideline:** the long edge of the court. Being pushed toward it leaves an attacker
  less room, because he can't go out of bounds.
- **Middle / centre:** the area straight in front of the basket, far from both
  sidelines.
- **Drive:** dribbling hard toward the basket to get a close shot.
- **Roll:** after setting the screen, B turns and runs toward the basket, hoping A
  passes him the ball.
- **One-on-one:** one attacker against one defender, with no help from teammates.

---

## 1. Basketball terms

**Pick (also called a screen).**
A teammate stands still, on purpose, in the path of the defender who is guarding the
player with the ball. The defender runs into that body and loses a step, and the player
with the ball gets a moment of freedom. "Pick" and "screen" mean the same thing, and
this project uses both.

1. Player A has the ball. Defender D1 is glued to A to stop A from shooting or passing.
2. Player B is A's teammate (no ball). B walks over, plants himself next to D1 on the
   side D1 needs to move through, and stands still.
3. A dribbles past B. D1 tries to follow A but has to run into B or around him. That
   takes time, and the lost time is the "lost step".
4. A is now briefly free, with more space than before. A can shoot, drive to the basket
   or pass to a teammate.

B never touches the ball. B is a wall the defender has to deal with, and the point is
the delay it causes.

*In this project:* every "pick" in the data is one such moment. A is the ball handler,
B is the screener, and the plan D1 and D2 use to deal with it is the coverage (over,
under, switch, ice, blitz, see section 2). Everything this project measures is about
what happens after a pick.

**Pick-and-roll.**
The most common play in basketball. One player sets a pick for the player with the
ball, then "rolls": he turns and runs toward the basket, hoping for a pass.

1. The screener sets the pick.
2. The ball handler uses it and drives past.
3. As the defenders get tangled, the screener turns toward the basket (the roll).
4. The ball handler now has choices: shoot, pass to the rolling screener, or pass to
   someone else.

*In this project:* the data records the pick part of the play and what the ball handler
did right after it. I don't measure the roll itself. I measure the result of the screen
for the ball handler.

**Ball handler (also "handler", or "bhr" in the raw data).**
The player holding the ball, the one who uses the screen. He is the one the screen is
meant to help.

*In this project:* "bhr" stands for ball handler in raw field names such as
`bhrDefType`. The report is about how one ball handler (Marcelinho Huertas) performs
against different defences.

**Screener.**
The player who sets the pick. For Tenerife this is usually Giorgi Shermadini.

The screener (B in section 0) is an attacker and a teammate of the ball handler. He
doesn't have the ball, and he doesn't guard anyone, because only defenders guard. His
only job is to stand still in the path of the defender who is guarding the ball handler
(D1), so that D1 is slowed down.

A common mix-up is "the screener's defender" (D2). He plays for the other team, and his
job is to guard the screener.

*In this project:* "scr" in raw field names means screener, so `scrDefType` records what
D2 did. D2 matters because in a switch he is the one who ends up guarding the ball
handler.

**Direct pick.**
The data provider's own flag for a screen that mattered. It ended with a shot, an
assist chance or a foul by the ball handler or the screener right after the screen. The
raw data also records screens that led to none of those. Direct picks are about half of
all pick events (counting every event roughly doubles the number).

1. A screen happens.
2. Look at what follows right after it.
3. If it ended in a shot, an assist chance or a foul by the ball handler or screener,
   it is a direct pick. If nothing like that followed, it isn't.

*In this project:* every count, every PPP figure and every percentage uses direct picks
only, which is also what the dataset's own documentation tells you to do. If you counted
every screen you would get roughly double the events, and the numbers wouldn't match the
documentation.

**On-ball screen.**
A screen set for the player who currently has the ball, as opposed to a screen set to
free up someone else. The screen is for the person dribbling, not for a teammate running
around without the ball.

*In this project:* all the screens in this analysis are on-ball, so you can read
"screen" as "on-ball screen" everywhere.

---

## 2. The five defensive coverages

"Coverage" means the choice the defence makes about how to handle the screen. There are
five standard choices, and the dataset labels every screen with the one that happened.
That labelling is what makes the project possible. An ordinary box score can't tell you
this.

When a screen comes, the defenders must decide what to do, and that decision is the
coverage. Reports also call it the defensive scheme, so "scheme-dependent" means "his
results depend on which coverage he faces". The table in section 0 shows all five side
by side.

*In this project:* the raw field is `bhrDefType`. The central question is whether the
ball handler's results change depending on which of the five the defence picks.

**Over.**
The defender chases the ball handler over the top of the screen. He squeezes between
the screener and his own man and stays attached. It is the default, neutral choice.
Opponents played this against Huertas 64.9% of the time.

1. A dribbles toward B, with D1 close behind him.
2. B stops in D1's path.
3. D1 doesn't go around B. He squeezes through the narrow gap between B and A.
4. D1 stays right on A's hip the whole time. D2 stays with B.

Defences like it because D1 never loses touch with A. It is hard because D1 has to
fight through a body, so he can still lose half a step.

*In this project:* it is the most common coverage (64.9% of Huertas's screens) and acts
as the normal reference. Huertas scores 0.907 points per pick against it, almost exactly
his overall 0.914.

**Under.**
The defender goes behind the screener instead, which is the shorter path. It is faster
and keeps him between his man and the basket, but it gives up an open jump shot,
because for a moment nobody is near the ball handler. Against Huertas this is a
disaster for the defence. He scores 1.160 points per pick against it, the best mark of
any handler-coverage pair among the 26 busy handlers.

1. A dribbles toward B, with D1 close behind him.
2. B stops in D1's path.
3. D1 doesn't squeeze through. He goes behind B instead, on the side nearer the basket.
   That path is shorter, so D1 doesn't get stuck on B.
4. But while D1 is behind B, nobody is right in front of A. A has a clear look at the
   basket for a moment.

Defences use it because D1 stays between A and the basket, so A can't easily drive in.
It is risky because A gets a free jump shot, and against a good shooter that is a bad
trade.

*In this project:* this is the coverage you should never use against Huertas. It is his
best result at 1.160 PPP. The project instruction is "never go under".

**Switch.**
The two defenders trade assignments. The screener's defender now guards the ball
handler, and the other way round. Nobody has to run around the screen, so the screen
achieves nothing. But it can leave a small guard being guarded by a big man, or a big
man guarded by a small guard (a "mismatch"). This is the coverage that stops Huertas:
0.676 points per pick, below the average busy handler.

1. A dribbles toward B. D1 is guarding A, and D2 is guarding B.
2. B stops in D1's path.
3. Instead of fighting the screen, D1 and D2 swap. D2 now guards A, and D1 now guards
   B.
4. Nobody had to get past B, so nobody lost a step. The screen gained the offence
   nothing.
5. The price is that D2 was guarding a screener, who is often a big man. Now that big
   man has to guard A, who is often a small, quick guard. That size difference is a
   mismatch (see below).

*In this project:* this is the key finding. Switching drops Huertas to 0.676 PPP, below
the 0.715 peer average, and the project instruction is "switch every screen".

**Ice (also called "down" or "blue").**
The defender positions himself to refuse the screen entirely, forcing the ball handler
away from it and toward the sideline.

1. A dribbles toward B, planning to use the screen.
2. Before A gets there, D1 steps to the side of A that faces the screen.
3. Now A can't reach B without running through D1, so the screen is useless.
4. A has to go the other way, toward the sideline, where there is less room.

*In this project:* opponents used it against Huertas only twice all season. That is
below the 20-pick minimum, so the report shows "unknown" and says plainly that we don't
know how he handles it. I didn't make up a number from two events.

**Blitz (also called "trap" or "double").**
Both defenders attack the ball handler at once, trying to force a hurried pass or a
turnover.

1. A dribbles toward B.
2. D2 leaves B and jumps at A. D1 stays on A too.
3. A now has two defenders on him. The aim is to make him pass in a hurry or lose the
   ball.
4. The risk is that B is now unguarded. If A gets a pass to B, the defence is in
   trouble.

*In this project:* used against Huertas once all season, so nothing can be said about
how he handles it. It gets the same treatment as ice.

**Mismatch.**
The result of a switch: a defender guarding someone of very different size or speed.
A mismatch is normally an advantage for the attacker, which is why switching is usually
considered risky.

1. A switch happens, so D1 and D2 swap players.
2. D2, often a tall and slower big man, is now guarding A, a small and quick guard.
3. D1, a smaller defender, is guarding B, a big man.
4. In theory the offence wins both duels. A can run past the slow big man, and B can use
   his height near the basket against the small defender.

*In this project:* the theory doesn't hold for Huertas. He doesn't turn the mismatch
into points, which is why the switch works against him. Beating a bigger defender
one-on-one takes burst speed, and the tracking data hints that he has little (one game
only, so a hint and not proof). I only look at A's side of the switch. The cost of the
small defender guarding B isn't measured (see "Caveat").

---

## 3. Where the screen happens

The data also records where on the floor the screen was set, because it matters. A
screen in the middle of the floor is different from one near the sideline, because the
sideline takes away space and options.

*In this project:* the raw field is `locationType`, with three values: middle, wing and
step-up.

**Middle.**
A screen set near the centre of the floor, in front of the basket. The ball handler
has space on both sides, so the defence can't know which way he will go. It is
Huertas's best and most-used location (77.6% of his volume, 0.950 points per pick).

**Wing.**
A screen set out toward the side of the floor, closer to the sideline than the middle.
The sideline limits where the ball handler can go.

*In this project:* a less common location.

**Step-up.**
A screen set near the sideline, with the screener angled to push the handler toward the
middle. It cuts off one direction, so it is more restrictive for the attacker.

1. The screener stands near the sideline, angled toward the middle.
2. The ball handler is pushed toward the middle.
3. One direction is cut off, so he has fewer choices.

*In this project:* Huertas produces only 0.716 points per pick here, against 0.950 in
the middle. That gap is why the report's secondary instruction is "deny the middle".

"Middle" is used in two ways, so be careful. In "deny the middle", it is the screen
location (the Middle entry above). The advice is to stop him getting screens set in the
centre of the floor, where he is at his best, and to keep his screens out on the sides.

---

## 4. Scoring and efficiency measures

**FG (field goal).**
Any shot from the floor, not a free throw. **FGA** is field goals attempted and **FGM**
is field goals made.

*In this project:* `FGM` also appears as a tag in `bhrOutcomes` when the ball handler
made a shot after a screen.

**FG% (field goal percentage).**
Made shots divided by attempted shots. **FG2%** is that figure for two-point shots
only, and **FG3%** is for three-pointers only. Five made out of 10 tried is 50%.

*In this project:* it is reported, but it isn't the main measure (see the next entry).

**Why FG% is not the main metric.**
A percentage can't compare a two-pointer with a three-pointer. A player making 40% of
his threes scores 1.20 points per shot. A player making 45% of his twos scores only
0.90. The percentages say the second player is better, and he isn't. A made three is
worth 3 points and a made two is worth 2, but both count as one made shot in FG%, so
FG% hides how many points the shots are worth. A lower percentage on threes can still
bring in more points. So this project uses points-based measures instead.

**PPS (points per shot).**
Total points scored divided by the number of shots taken. It treats a three as worth
three, so it can be compared across shot types, unlike FG%. Example: 18 points from 20
shots is 0.90 points per shot.

*In this project:* used to compare shot types fairly, for example the mid-range figure
of 0.81 points per shot.

**PPP (points per pick), the central metric of this project.**
Every time this player uses a screen, how many points does his team end up scoring on
that possession, on average? It is total points produced divided by the number of
direct picks. It counts everything: his own shot, a pass that leads to someone else's
basket, and a turnover that produces nothing. It is one number for how much the play is
worth when he runs it.

1. Take every direct pick the player used.
2. Add up all the points his team scored from those picks (his shots, assists to
   teammates, anything). A turnover adds zero.
3. Divide by the number of picks. Example: 100 picks that produced 91 points is 0.91
   PPP.

Typical values here: 0.715 is average for a high-volume handler, 0.914 was Huertas's
season figure (the best of the 26 busy handlers), and 0.676 is what he drops to against
a switch.

In general basketball writing, "PPP" usually means "points per possession". In this
project it always means "points per pick". It is the same idea with a narrower scope.

*In this project:* the headline number. Every comparison (by coverage, by location, by
player) is a PPP comparison. Higher is better for the offence.

**eFG% (effective field goal percentage).**
A shooting percentage adjusted so a made three counts as 1.5 made shots. It is an
attempt to fix the two-versus-three problem while still looking like a percentage.

1. Start with the normal count of made shots.
2. Give each made three an extra half shot (so it counts as 1.5).
3. Divide by shots attempted, like a normal percentage.

*In this project:* used only in the exploratory pass (`ANALYSIS.md`), not in the main
hypothesis test.

**3PAr (three-point attempt rate).**
The share of a player's shots that are three-pointers: threes divided by all shots.
High means a shooter who lives outside, and low means someone who attacks the basket.

*In this project:* a quick way to describe a player's style. Huertas takes mostly twos
after a normal screen (see "Shot rate").

**Shot rate (2pt rate / 3pt rate).**
Of the shots this player took in a given situation, what percentage were twos and what
percentage were threes.

*In this project:* a switch pushes Huertas out of his preferred two-point range. His
three-point share rises from 7.2% against over to 31.2% against a switch, away from the
basket and toward shots he is less comfortable with.

**Shoot% / Pass% / Turnover% / Score% / Assist%.**
Out of all the screens defended a particular way, how often did the handler shoot, how
often did he pass, how often did he lose the ball, how often did the possession end in
points, and how often did he get an assist. These are rates per screen. To get one, take
all the screens defended one way, count how many times he did the thing, and divide by
the number of screens.

*In this project:* against a switch his shoot rate falls to 28.8% and his pass rate
rises to 64.9%. He stops attacking and starts passing.

**Assist.**
A pass that directly leads to a teammate scoring. A passes, B shoots right away and the
shot goes in. That pass is an assist.

*In this project:* counted as part of the handler's value, because the team's points
after his pass are included in PPP.

**Assist opportunity.**
A pass that should have led to a score: the teammate got a good, open look but missed.
If the shot goes in, it is an assist. If it misses, it is an assist opportunity, which
means the pass was good and the finish wasn't.

*In this project:* this is the key to reading the switch result. Against a switch,
Huertas's assist opportunities rise to 34.2%, his highest. He keeps creating good
chances, and his teammates convert them less often. So the loss of points isn't down to
his passing. The project says the switch hurts his finishing and not his vision.

**Turnover (TO).**
Losing the ball to the other team without a shot: a bad pass, a steal, stepping out of
bounds.

*In this project:* it counts as zero points in PPP, and `TO` is a tag in the outcome
fields.

**Possession / chance.**
A possession is one team's turn with the ball. A chance is a part of it (a possession
can contain several chances if there is an offensive rebound).

1. A team gets the ball. That is one possession.
2. They shoot and miss, but get the rebound. The possession goes on.
3. Each new attempt inside that same possession is another chance.

*In this project:* the dataset records both. I mostly use chances, to rebuild the final
score of each game (see "Ground-truth validation").

**Contest level.**
How closely a shot was defended, graded by the dataset as open / light / average / plus
/ blocked. "Open" means no one nearby, and "blocked" means the shot was stopped.

*In this project:* used in the exploratory pass to show that an open shot is worth about
0.40 more points than a heavily contested one.

**Zones (restricted area, paint non-RA, mid-range, corner 3, above-break 3).**
Standard regions of the court used to group shots by location. The restricted area is
right under the basket. The other groups are the rest of the painted area, the long two
(mid-range), the corner three and the other threes.

*In this project:* the exploratory pass confirmed that the mid-range two is the worst
shot in basketball, at 0.81 points per shot.

---

## 5. Statistics and method terms

**Hypothesis.**
A specific, checkable claim written down before looking at the answer. State a claim
that could be shown false (for example "he plays worse against a switch"), write it down
before looking at the data, and then check the data.

*In this project:* two hypotheses are set up, H1 and H0 (next two entries).

**H1 (the alternative hypothesis, the claim being tested).**
Here: "Huertas's production depends on the scheme. How well he plays depends on which
coverage the defence uses." H1 is the interesting claim, and it says something real is
going on.

*In this project:* H1 says his points per pick change a lot with the coverage.

**H0 (the null hypothesis, the boring default).**
Here: "His efficiency is flat across coverages. He is coverage-proof and there is no
exploitable answer." H0 is the "nothing is happening" explanation. You assume it is true
until the data says otherwise. If the data is too far from what H0 would produce, you
drop it, and that is what "H0 is rejected" means.

*In this project:* H0 says all coverages give the same PPP. The measured gap (0.484) is
far above the decision threshold (0.150), so H0 is rejected.

**Fixed in advance (pre-registered).**
Writing down the decision rule before seeing the result. This project committed in
advance to "only call it real if the gap exceeds 0.150 points per pick". Without that,
you can always find some threshold that makes the result look impressive, because you
simply choose it after the fact. Deciding first is what lets the data say no.

*In this project:* the rule was "gap above 0.150 PPP". It was set first, and the result
(0.484) was then compared with it.

**Threshold / decision rule.**
The cut-off, agreed in advance, that separates interesting from noise. Above it, the
result counts. Below it, it is treated as noise.

*In this project:* 0.150 PPP is the line. The actual result was 0.484 PPP, which is 3.2
times the line (0.484 / 0.150).

**Spread.**
The difference between the best and the worst value. For Huertas that is the best
coverage (under, 1.160) minus the worst (switch, 0.676), which gives 0.484 PPP.

*In this project:* a big spread means the player depends on how the defence plays him,
and a small spread means he is hard to scheme against. The project suggests "PPP spread
across coverages" as a scouting metric that can be reused. A low-spread handler is
scheme-proof and safe to sign, and a high-spread handler can be neutralised by a
prepared opponent.

**Baseline.**
The player's own overall season figure, used as the reference that each
coverage-specific figure is compared against. It is the normal level for that player.

*In this project:* 0.914 PPP. Under (1.160) is above it, and switch (0.676) is below it.

**Peer group.**
A comparison set of similar players, so a number can be judged as relative and not
absolute. Choose players who do a similar job, compute the same number for each, and
compare the subject to the group.

*In this project:* the 26 ball handlers with at least 250 direct picks in the season.
Their average PPP, 0.715, is the "peer average" used throughout the report.

**Minimum-volume gate.**
A rule that throws out any figure built on too few events. If a figure is based on fewer
events than the minimum, it isn't reported, and "unknown" is shown instead.

*In this project:* 250 picks to be in the peer group and 20 picks for any coverage
figure. Ice (2 picks) and blitz (1 pick) fail that gate, so they are shown as unknown
and not given a number.

**Sample / sample size (n).**
How many events a figure is based on. "n = 111" means the switch figure rests on 111
screens. A result built on 5 cases can be luck, and a result built on 500 is much
steadier.

*In this project:* the switch result has n = 111. That is enough to trust the direction
of the effect, but not the exact number.

**Mean.**
The plain average: add everything up and divide by how many there are. For example,
0.6, 0.8 and 1.0 add up to 2.4, and 2.4 / 3 = 0.8.

*In this project:* the peer average PPP of 0.715 is a mean.

**Standard deviation (std dev, written sigma).**
A measure of how spread out a set of numbers is. A small standard deviation means
everyone is clustered near the average, and a large one means they are widely
scattered. To get it, find the mean of the group, see how far each value is from that
mean, and take a typical size of those distances.

*Worked example:* three handlers have PPP 0.6, 0.8 and 1.0. The mean is 0.8. They sit
0.2 below, 0 away and 0.2 above it, so the typical distance from the mean is about
0.16. If all three had scored about 0.8, the standard deviation would be close to 0.

*In this project:* the peer group's switch effect has a standard deviation of 0.122 PPP.
It is the ruler used to judge how unusual Huertas is (see z-score).

**z-score ("1.75 sigma", "1.75 standard deviations below the mean").**
How unusual one value is, measured in standard deviations from the group average. A
z-score near 0 is typical, and beyond about 2 is rare. To get it, take the value you
want to judge, subtract the group mean, and divide by the group's standard deviation.

*Worked example with the real numbers:*

1. Huertas's switch effect: -0.238.
2. Peer mean switch effect: -0.024.
3. Difference: -0.238 - (-0.024) = -0.214.
4. Divide by the peer standard deviation, 0.122: -0.214 / 0.122 = -1.75.

*In this project:* Huertas sits 1.75 standard deviations below the peer average on the
switch effect (second lowest of the 26). That is unusual, but not beyond 2. The minus
sign just means "below". Part of that distance is sampling noise (each handler's switch
figure rests on only about a hundred screens), so read it as "probably unusual" and not
as proof.

**Switch effect (also "delta" or "switch penalty").**
How much a handler's PPP changes when the defence switches, compared with his own
overall PPP. "Delta" is just a word for difference.

1. Take his PPP against a switch: 0.676.
2. Take his overall PPP: 0.914.
3. Subtract: 0.676 - 0.914 = -0.238.
4. A negative number means the switch hurts him, and a positive number means it helps
   him.

*In this project:* Huertas's switch effect is -0.238. The average across the 26 peers is
-0.024, almost zero, which means switching doesn't normally hurt a handler. That is why
his number stands out.

**Sampling noise / standard error.**
Sampling noise is the random wobble in a number that comes from having only a limited
number of events. The standard error measures the size of that wobble.

1. Toss a fair coin 10 times. You may get 7 heads and not 5. That gap is pure luck.
2. Toss it 1,000 times and you will land much closer to 50%.
3. PPP works the same way. Built from about a hundred picks, it can drift by luck.
4. The standard error says roughly how far it can drift by luck alone.

*In this project:* a handler's switch effect has a standard error of about 0.08 to 0.16
PPP (typically 0.11, and Huertas's own is 0.09). That is about the same size as the 0.122
spread between handlers, so part of that spread is just luck. This is why the 1.75
z-score is read as "probably unusual" and not as proof.

**Shrinkage (empirical Bayes).**
A method that pulls each player's number part of the way toward the group average, by an
amount that depends on how noisy that number is. A number built from few events is
likely to be exaggerated by luck, up or down. So instead of trusting it fully, you blend
it with the group average. The noisier the number, the more you pull it toward the
average, and the result is a more cautious estimate.

*In this project:* `ml_analysis/ml_project.py` (Model 2) estimates that only about 13%
of the differences between handlers is real and 87% is noise. Shrinkage pulls Huertas's
-0.238 to about -0.07 (between -0.16 and -0.02 depending on the noise assumed). The
direction survives, because the switch still hurts him. The size is probably much smaller
than -0.238.

**Outlier.**
A value far from the rest of the group. Look at the whole group. Most values sit close
together, and a value far from that cluster is an outlier.

*In this project:* the argument leans on Huertas being an outlier. Switching isn't a
general cure for pick-and-roll. The league-wide effect is a trivial -0.024 PPP, and 12
of 26 handlers are unharmed or better against it. But it hurts Huertas a lot, and that
is what makes it a scouting edge.

**Percentile.**
Your position in a ranked group, out of 100. "22nd percentile for speed" means 78% of
the tracked players were faster. **p95** is the 95th percentile value, and **p99.9** is
an even stricter version of the same idea.

*Worked example:* take 100 speed readings and sort them from slowest to fastest. The
95th reading is the p95. Only 5 readings are faster, and one of those could be a
glitch.

*In this project:* p95 is used as a player's typical top speed, because the single
highest reading could be a tracking glitch.

**Correlation (r, Pearson correlation).**
A number from -1 to +1 saying how strongly two things move together. +1 means perfectly
in step, 0 means unrelated and -1 means perfectly opposed. To get one, take two measures
for the same group of players (for example number of picks and PPP) and check whether
players high on one tend to be high on the other.

How to read it: around 0.8 or more is strong, around 0.5 is moderate and around 0.3 is
weak. A weak value means you can't guess one measure well from the other.

*In this project:* volume and efficiency across the peer group correlate at only r =
0.38, which is weak. Doing a lot of picks doesn't automatically mean doing them well, so
leading both lists is unusual and not automatic.

**Wilson confidence interval.**
A way of putting honest error bars on a percentage built from a small sample. "3 made
out of 5" and "300 made out of 500" are both 60%, but the first is far shakier. The
formula gives a range that is wide when the sample is small and narrow when it is large.

*Worked example (95% range):*

| Result | Percentage | Wilson range |
|---|---|---|
| 3 made out of 5 | 60% | about 23% to 88% |
| 300 made out of 500 | 60% | about 56% to 64% |

It is the same 60%, but the first range is so wide it tells you almost nothing.

*In this project:* used so that percentages built from few events are shown with an
honest range.

**Decile.**
One of ten equal groups of a sorted list. Sort all items from lowest to highest, cut the
list into ten groups of equal size, and compare the groups.

*In this project:* I used it to check the dataset's own "shot quality" rating. Shots
were sorted by the rating and split into ten groups. Scoring rose from 19.6% in the
lowest group to 82.6% in the highest, so the rating works.

**Ground-truth validation.**
Checking data against an outside fact and not against itself.

1. Take the shots and free throws found in the data.
2. Add up the points for each game.
3. Compare with the real final score.
4. If they match, the data can be trusted.

*In this project:* I rebuilt all ten final scores purely from detected shots and free
throws and compared them with the official results. All ten matched exactly. This is the
most important check in the project, and it is what makes every later number worth
using.

**Grain.**
What one row of a table represents. It answers the question "what does one line of this
table stand for?" Knowing the grain is what lets you check for duplicates.

*In this project:* one line is one player for one team in one season.

**Grain uniqueness check.**
Confirming that no two rows describe the same thing. Build a key for each row (player
and team), count how many different keys there are, and if that equals the number of
rows, no row repeats.

*In this project:* 314 rows gave 314 unique keys, so nothing is double-counted when
summing.

**Expected value.**
The average payoff of a decision, worked out in advance. Take the choice you want to
evaluate (for example "always switch"), work out what it changes per event using the
measured numbers, and multiply by how often the event happens per game.

*In this project:* switching every Huertas screen is worth about 5.8 fewer points
conceded per game, which is more than the winning margin in five of the ten tracked
games.

**Caveat / limitation.**
A stated reason the conclusion might be wrong or narrower than it looks.

*In this project:* five are listed. The data is offence-only, which means it only
measures what attackers did, so it can't say how well the defenders played or what a
switch costs them. The sample is moderate (111 screens). The coverage labels come from a
model and not from a coach. The 5.8 points assume Huertas never adapts. And the costs of
switching elsewhere on the floor aren't priced.

**Selection bias (picking the worst after looking).**
A result looks bigger than it really is because you chose it after seeing the data.
Roll five dice and point at the lowest one, and it will usually look unlucky simply
because you chose the lowest. In the same way, if you look at five coverages and pick
the worst one, part of how bad it looks is luck.

*In this project:* the switch was picked as his worst coverage after looking at the
data, so part of its gap is selection bias. This is one more reason the -0.238 is read
as an upper estimate.

**Upper bound / upper estimate.**
The largest the true value is likely to be. The real value is probably the same or
smaller. It means "at most about this much".

*In this project:* the -0.238 switch effect and the 5.8 points per game are both upper
bounds. Noise, selection bias and the chance that Huertas adapts all push the real
figures down.

---

## 6. Data and tracking terms

**SkillCorner Open Data.**
The public dataset this project uses: Liga ACB (the top Spanish basketball league),
2025-2026 season. It is a free, public set of basketball data released by a tracking
company.

*In this project:* the only data source. It sits in the `opendata-basketball` folder.

**Liga ACB.**
Spain's top professional basketball league.

*In this project:* the 2025-2026 season. Ten games have tracking data.

**Broadcast tracking.**
Player and ball positions extracted from ordinary TV footage by computer vision, with no
sensors and no special cameras in the arena. It is cheaper and far more widely available
than in-arena systems, but less accurate, which is why the quality checks in this
project matter so much.

1. A normal TV feed of the game is recorded.
2. Software finds the players and the ball in every image.
3. It turns that into positions on the court.

*In this project:* the source of all position and speed data. Because it is less
accurate than in-arena sensors, I check its quality (see `isDetected`).

**Computer vision.**
Software that identifies objects in video. Here it finds each player in each frame of
the broadcast and works out where on the court they are standing.

*In this project:* the method that produces the tracking data. The project doesn't run
it and only uses the output.

**Aggregates.**
Season totals that the data provider has already added up, one row per player, supplied
as CSV spreadsheets. The picks aggregate file has around 700 columns because it splits
everything by coverage, location and outcome.

*In this project:* the picks aggregate file is the source of the PPP figures.

**CSV.**
"Comma-separated values". A plain-text spreadsheet file, the kind Excel opens. A table
is saved as text, one row per line, with the columns separated by commas.

*In this project:* the season aggregates come as CSV files.

**JSON.**
A plain-text format for structured data. It is written as labelled items such as
"name: value", which can be nested inside each other.

*In this project:* the per-game event files use this format.

**JSONL (`.jsonl`).**
"JSON Lines": one complete JSON record per line of the file. It is good for huge files,
because a program can read a line, use it and move to the next, without ever needing the
whole file in memory.

*In this project:* the tracking files are JSONL, one line per frame.

**`.gz` / gzip.**
A compression format that shrinks a file so it takes less disk space. It has to be
expanded when read.

*In this project:* the tracking files are JSONL compressed with gzip. One game is 30-44
MB on disk and about 150 to 215 MB when expanded. The scripts expand it as they read.

**Streaming (reading a file line at a time).**
Reading one record, using it, throwing it away and then reading the next, instead of
loading the whole file into memory. Memory use stays small whatever the file size.

*In this project:* this is how 120,000 to 175,000 frames per game are handled with very
little memory, and why the same code would scale to a whole season.

**Dynamic Events.**
The per-game event layer: 20 separate lists (shots, passes, picks, drives, free throws,
possessions, chances and so on) describing everything that happened. It is a log of the
game, split into types.

*In this project:* the picks list and the shots list are the ones used most.

**Event family.**
One of those 20 lists. "Shots" is a family and "picks" is a family. It is one category
of event in the log.

**Frame.**
One snapshot of where everybody was standing at one instant: one still picture of the
court with every player and the ball placed in it.

*In this project:* the tracking data is a long series of frames, 120,000 to 175,000 per
game.

**fps (frames per second).**
How many snapshots per second. This data is 25 fps, so there are 25 position readings
per player per second, one every 0.04 seconds. That is roughly 120,000 to 175,000 frames
in a full game.

*In this project:* 25 fps. It is also used to turn a jump between frames into a speed
(see "Teleport artefact").

**`xyz`.**
A player's position on court, in feet, as three numbers: across the court, along the
court, and how high.

*In this project:* the position field in each frame, in feet.

**`speed`.**
How fast that player was moving in that frame, in feet per second (ft/s).

*In this project:* Huertas's mean was 5.76 ft/s and his p95 (typical top speed) was
13.49 ft/s. The "little burst speed" hint comes from this field.

**`isDetected`.**
A flag that is 1 when the software saw the player in that frame, and 0 when it guessed
his position from the surrounding frames. This matters a lot. Seen positions average
0.84 ft of error and guessed ones 4.36 ft, which is five times worse. 4.36 ft is roughly
the difference between a defender being in your face and nowhere near you.

1. For every player in every frame, the software says "saw him" (1) or "guessed" (0).
2. Seen positions are accurate to about 0.84 ft.
3. Guessed positions are off by about 4.36 ft on average.
4. So only the seen ones can be trusted for measuring.

*In this project:* every physical measurement uses only frames where `isDetected` = 1.

**`predError` (prediction error).**
The software's own estimate of how far off a position might be, in feet.

*In this project:* a quality indicator. A large value means the position is less
reliable.

**Extrapolated position.**
A guessed position (`isDetected` = 0), worked out from the frames before and after and
not observed. The software loses sight of a player for a few frames, takes the positions
before and after the gap, and fills the gap by estimating where he must have been.

*In this project:* these positions are left out of the physical measurements.

**`bhrDefType`.**
The raw field name for "ball handler defender type", which means which of the five
coverages the defence used. It is the label on each screen that says how the ball
handler's defender dealt with it (over, under, switch, ice or blitz). It is the most
important field in the project.

*In this project:* the field that makes the project possible. Grouping by it gives the
PPP for each coverage.

**`scrDefType`.**
The same idea for the screener's defender.

*In this project:* a companion to `bhrDefType`. It matters for understanding switches.

**`locationType`.**
Where the screen was set: middle, wing or step-up.

*In this project:* used to split results by location (see section 3).

**`bhrOutcomes` / `scrOutcomes`.**
Tags describing what the ball handler or the screener ended up doing: `PASS`, `TO`
(turnover), `FGM` (field goal made) and so on. They are short labels for what happened
after the screen, one set for the ball handler and one for the screener.

*In this project:* the source of the shoot, pass, turnover and score rates.

**`playerId`.**
A number identifying a player in the event and tracking files. The season CSVs use names
instead, so the script builds a table that links each number to a name, and both can be
used together.

*In this project:* used to link the per-game files to the season tables.

**Alias pair.**
Two different `playerId` numbers that refer to the same person. It is a known flaw in
the dataset: 9 people carry two ids (18 rows in the alias file). Treating them as two
people would be wrong, so the project checks for them.

*In this project:* 9 people have two ids (18 rows in `player_id_aliases.csv`), and they
must be treated as one person.

**`"total"` row (the traded-player trap).**
A player who changed clubs mid-season gets one row per club plus a third row labelled
`total` that is just the sum of the other two. If you add up all rows, he is counted
twice.

*In this project:* five players are affected, and every `total` row is left out before
any sum.

**Closest defender distance (`closestDefDist`).**
How far away, in feet, the nearest defender was when a shot went up. It is how much
room the shooter had. It is measured from the tracking data and strongly predicts
whether the shot goes in.

*In this project:* more room means a higher chance the shot goes in.

**Shot quality (`shotQuality`).**
The dataset's own model-based rating of how good a shot was, before knowing whether it
went in.

*In this project:* I checked it with deciles and found it works. Sorted into ten groups,
conversion rose steadily from 19.6% to 82.6%.

**`KNOWN_ISSUES.md`.**
A file the dataset's publisher ships that lists the flaws in their own data. It is the
data provider's own list of things to watch out for.

*In this project:* I read it first, and it changed three decisions. (1) Final scores are
rebuilt from shots and free throws, not taken from the unreliable `chances.ptsScored`
field. (2) Players who carry two ids are treated as one person. (3) Only direct picks
are counted, because raw screens roughly double the count and break comparisons.
Skipping it would have produced wrong numbers with no sign of it.

**Teleport artefact.**
When the software briefly loses a player and finds him somewhere else, his position
appears to jump instantly. That implies speeds of 27 mph, close to the fastest sprint
ever recorded for a human.

1. The software loses a player, then finds him again in a different spot.
2. In the data he seems to have moved a long way in one frame.
3. A jump of 2 feet in one frame at 25 fps is 50 ft/s, which no player can do.
4. So such jumps are treated as errors and thrown out.

*In this project:* the script discards any single-frame jump of 2 feet or more (50 ft/s
or faster) when adding up distance covered. Without that filter the totals are wrong.

---

## 7. Running the code

**Script.**
A file of code you run to make something happen. It is a text file of instructions for
the computer.

*In this project:* `project.py` does the main analysis and `analyze.py` does the
exploratory pass.

**Python.**
The programming language both scripts are written in.

*In this project:* you need Python installed to run the scripts.

**Standard library.**
The tools that come with Python with no extra downloads.

*In this project:* both scripts use only this, with no pandas, no numpy and nothing to
install. I did that on purpose, so the project still runs years from now on a machine
with nothing installed.

**pandas / numpy.**
Popular Python add-ons for working with data tables and numbers.

*In this project:* deliberately not used in the main scripts, for the reason above.

**Terminal (command line, `cmd`).**
The text window where you type commands. On Windows, open the Start menu, type `cmd` and
press Enter, and a text window opens.

*In this project:* this is where you run the scripts.

**`cd`.**
"Change directory", the command that moves you into a folder.

*In this project:* you `cd` to the project folder first, then run the script.

**stdout / stderr.**
"Standard output" is the normal text a program prints, and "standard error" is where it
prints error messages. They are two channels, one for results and one for problems. Both
can be captured to a file.

*In this project:* the scripts print their results as normal text, and any problems go
to the error channel.

**Redirect (`>`), and `2>&1`.**
`>` means "write the output into a file instead of showing it on screen". `2>&1` adds
"and put the error messages in the same file too". For example,
`python analysis\project.py > analysis\run_output.txt 2>&1` runs the script, sends the
output to that file, and sends the error messages to the same file.

*In this project:* this is how files like `run_output.txt` are produced.

**Exit code.**
A number a program hands back when it finishes. 0 means success, and anything else means
something went wrong.

*In this project:* a quick way to check whether a script run finished correctly.

**ASCII.**
The basic English character set: plain letters, digits and punctuation, with no accents
or symbols.

*In this project:* the text charts use only `#`, `x`, `O` and `.`, so they look the same
in any text window on any computer, and so the documents convert to PDF without errors.

**Read-only.**
The scripts only read the dataset. They never modify or delete any of it, and all output
is text printed to the screen.

*In this project:* running them is safe. The dataset is never altered.

**Helper function.**
A small reusable piece of code that does one job (convert text to a number, compute an
average, draw a bar).

*In this project:* about fifteen of them sit at the top of `project.py`, before the
analysis starts.

**`main()`.**
The function that runs all the analysis steps in order. The top of the file defines the
helper functions, and nothing runs until `main()` is called. Then the steps run one
after another.

*In this project:* this is where the analysis actually starts.

**`SUBJECT` / `SUBJECT_TEAM`.**
Two lines near the top of `project.py` that decide which player the whole report is
about. Change them to another player and team, run the script again, and the whole
report is about that other player.

*In this project:* currently set to Marcelinho Huertas.

---

## 8. The short version

If you only remember five terms:

| Term | Meaning |
|---|---|
| Pick / screen | A teammate blocks the defender to free up the ball handler. |
| Coverage | The defence's choice of how to handle that screen: over, under, switch, ice or blitz. |
| PPP (points per pick) | How many points the team scores, on average, each time this player uses a screen. |
| H0 rejected | The data was inconsistent with the boring "nothing is happening" explanation. |
| Outlier | A value far from the rest of the group. It is the reason this finding is about Huertas and not about basketball in general. |

The whole project in one sentence: Huertas averages 0.914 PPP, the best of the 26 busy
handlers, but that average hides three different players: 1.160 against "under", 0.907
against "over", and only 0.676 against a "switch", which is below average. So switch
every screen and never go under.
