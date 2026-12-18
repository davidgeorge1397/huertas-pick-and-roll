# Scripts Overview

This page lists every script in the repository: what it does, how to run it, what it
needs and which functions it contains (one line each). Use it as a map before you open
the source code.

For a plain-English walk through the code of `project.py`, see `docs/CODE-EXPLAINED.md`.
For the machine-learning folder, see `ml_analysis/CODE-EXPLAINED.md`.

| Script | Needs | Run time | Writes anything? |
|---|---|---|---|
| `analysis/project.py` | Python 3 only | about 3-12 s | No (prints to the screen) |
| `analysis/analyze.py` | Python 3 only | about 4-20 s | No (prints to the screen) |
| `analysis/scouting.py` | Python 3 only | under 1 s | No (prints to the screen) |
| `analysis/shot_quality.py` | Python 3 only | about 7-20 s | No (prints to the screen) |
| `docs/make_charts.py` | `matplotlib` | a few seconds | Yes: 7 PNG files (default `docs/images/`) |
| `docs/make_work_report.py` | `matplotlib`, `python-docx` (and `numpy`, `scikit-learn` for the script it runs) | about 20-60 s | Yes: `docs/WORK-REPORT.docx` and 5 PNG files in `docs/images/work-report/` |
| `docs/check_doc.py` | Python 3 only | under 1 s | No |
| `fix_header.py` | Python 3 only | under 1 s | Only with `--apply` on a damaged file |
| `ml_analysis/*.py` | `numpy`, `scikit-learn` | about 3-20 s each | No |

Run times depend on the machine. The latest check measured 3.3 s (`project.py`), 4.0 s
(`analyze.py`), 0.1 s (`scouting.py`), 7.0 s (`shot_quality.py`) and 18 s
(`ml_analysis/improved_models.py`). Earlier measurements on a busier machine went up to
12 s for `project.py` and 21 s for `analyze.py`. The times of the other ML scripts are in
`ml_analysis/README.md`.

The analysis scripts find the dataset relative to their own location, so you can start
each one from any working directory. None of them writes to the dataset in
`opendata-basketball/`. They only read it.

Three things to know before you redirect output with `>` or run a script that writes files:

* `>` silently replaces an existing file. The saved copies are
  `analysis/project_report.txt`, `run_output.txt`, `run_demo_output.txt`,
  `project_report_check.txt`, `report.txt` and `analyze_output_check.txt`. They are the
  saved output of the current scripts (a fresh run of `project.py` and `analyze.py`
  reproduces all six byte for byte), so write new output to a new file name, for example
  `my_report.txt`. `scouting.py`, `shot_quality.py` and `improved_models.py` have no saved
  copy in the repository.
* `docs/make_charts.py` overwrites the PNGs it writes. Use `--out` to preview into
  another folder first.
* `docs/make_work_report.py` overwrites `docs/WORK-REPORT.docx` and the five PNGs in
  `docs/images/work-report/`. Use `--out` to write the Word file somewhere else.

---

## 1. `analysis/project.py`

**Purpose:** The main deliverable. It answers one question with a full workflow
(objective, data audit, analysis, mechanism, raw-data check, charts, conclusions) and
prints a report of about 580 lines to the console.

**Subject and question:** Is Marcelinho Huertas's Liga ACB pick-and-roll production
scheme-dependent? Can a defence neutralise him by changing how it defends the screen
(over / under / switch / ice / blitz)?

**Run it:** `python analysis/project.py`. It takes about 3 to 12 seconds depending on the
machine (3.3 s in the latest check), most of it reading the ten event files and streaming
the 154,021 frames of one tracking file. It prints 582 lines. To save the report:
`python analysis/project.py > my_report.txt`.

**Changing the subject:** change `SUBJECT` and `SUBJECT_TEAM` near the top. The numbers
are recomputed for the new player. The wording of steps 4 and 5 was written for the
default subject (`DEFAULT_SUBJECT`), so for anyone else the script prints a notice asking
you to re-read each sentence. Steps 3D and 4.3 need event and tracking data, which exists
for 10 games only, and they skip themselves when the player isn't in those games.

### Constants (top of file)
| Constant | Meaning |
|---|---|
| `SUBJECT`, `SUBJECT_TEAM`, `DEFAULT_SUBJECT`, `SUBJECT_SHORT` | Who is studied, their team, who the narrative text was written for, and the surname used in sentences. |
| `COVERAGES` | The five coded coverages: over, under, switch, ice, blitz. |
| `PEER_MIN_PICKS = 250` | Direct picks a handler needs to be in the peer group (26 handlers). |
| `MIN_COVERAGE_PICKS = 20` | Picks a coverage needs before its PPP is trusted. |
| `PEER_COVERAGE_MIN_PICKS = 30` | Picks against the worst coverage that a peer needs to enter the 3B.4 cross-check. |
| `SPREAD_THRESHOLD = 0.15` | Best-minus-worst PPP above which H0 is rejected. |
| `TRACKING_FPS`, `MAX_STEP_FT`, `MIN_SPEED_SAMPLES` | 25 frames per second, the one-frame jump (2 ft) treated as a tracking glitch, and the readings needed to rank a player's speed. |
| `SEASON_GAMES_INCLUDED`, `SEASON_GAMES_TOTAL` | 293 of 327 games (documentation only, not computed). |
| `HALF_COURT_FT`, `HALF_WIDTH_FT`, `HOOP_X_FT` | Court geometry for the ASCII shot chart (also imported by `make_charts.py`). |

### Helper functions
| Function | Purpose |
|---|---|
| `to_float(text_value)` | Convert a CSV string to a float, or `None` if it is blank or not a number. |
| `num(row, column)` | `to_float(row[column])`, with `None` turned into `0.0`. |
| `load_csv(file_name)` | Load one aggregates CSV from `opendata-basketball/data/aggregates/` into a list of dicts. |
| `real_rows(all_rows)` | Drop the season "total" rows of traded players so they aren't double-counted. |
| `print_section_banner(title)` / `print_subsection_heading(title)` | Print section and sub-section headers. |
| `ascii_bar(value, max_value, width, fill_char)` | Draw a simple ASCII bar for a value relative to a maximum. |
| `mean(numbers)` | Average of a list, ignoring `None` values (`None` for an empty list). |
| `percentile(numbers, fraction)` | Nearest-rank percentile (for example 0.95 or 0.999), used for speed statistics. |
| `pearson_correlation(xs, ys)` | Pearson correlation coefficient between two lists. |
| `wilson_confidence_interval(successes, trials, z_score)` | Wilson 95% interval for a proportion, returned as fractions. It keeps small-sample rates honest. |
| `points_per_pick_se(ppp, n_picks, n_total)` | Rough standard error of a PPP estimate (variance of one pick taken as p*(2-p)). With `n_total` it is the standard error of a subset-minus-overall difference. |
| `ordinal(n)`, `possessive(name)`, `fmt_pct(value, decimals)` | Small text formatters ("2nd", "Perry's", "12.3%" or "n/a"). |
| `coverage_rate(row, field, coverage)` | Percent of the handler's picks against a coverage that carry an event such as `shot_taken`. |
| `game_ids()` | List the ids of the 10 tracked game folders under `data/matches/`. |
| `load_events(game_id)` / `load_game_data(game_id)` | Load a game's `dynamic_events.json` / `game_data.json`. |
| `official_scores()` | `{gameId: {teamId: official score}}` from `data/matches.json` (used by step 2.3 and the margins in 5.3). |
| `alias_map()` | `{player_id: canonical_player_id}` from `player_id_aliases.csv` (9 people carry two ids, 18 rows). |
| `subject_ids_by_game()` | `{gameId: playerId}` for every tracked game whose roster contains the subject. A person's id can differ from game to game, so it is looked up per game. |
| `pick_deep_dive_game(ids_by_game)` | Choose the game for step 3D: the tracked game where the subject handled the most direct picks. |
| `main_screener(ids_by_game)` | The teammate who set most of the subject's direct picks in the tracked games, named from the rosters (step 5.7 quotes it). |
| `league_mean_defender_distance()` | Mean closest-defender distance over every shot in the 10 tracked games. |
| `subject_row(rows)` | Find the subject's row in a season table (it honours `SUBJECT_TEAM` and stops with a readable message if the row is missing). |
| `best_peer_mark(peer_group)` | The highest PPP any peer posts against any one coverage (minimum 20 picks). |
| `narrative_notice()` | Print the "wording was written for another subject" notice when `SUBJECT` was changed. |
| `ascii_axis_ticks(...)` / `ascii_scatter(...)` | Build the tick line of an ASCII axis, and print a data-driven ASCII scatter plot. |

### Pipeline functions (`main()` runs them in this order)
| Function | Purpose |
|---|---|
| `step1_objective()` | Prints the subject, the question, the H1/H0 hypotheses and the decision rule (0.15 PPP spread threshold). It reads the picks table once so the "why this subject" numbers are real. |
| `step2_data_audit()` | Lists the data sources and runs 4 data-quality checks: (a) duplicate player ids, (b) traded-player "total" rows, (c) grain uniqueness, (d) coverage-count completeness. Then it rebuilds every final score from raw shot and free-throw events and compares it with the official score in `matches.json` (10 of 10 exact). |
| `step3a_context()` | Ranks him by volume and efficiency against the 250+-pick peer group and checks the volume/efficiency correlation. Returns `(subject, peer_group, peer_avg_ppp)`. |
| `step3b_coverage(subject, peer_group, peer_avg_ppp)` | The core hypothesis test. PPP across the 5 coverages, best and worst coverage, and the spread against the 0.15 threshold with an approximate standard error. Then the peer cross-check (mean effect, z-score, rank) and a noise warning. Returns a findings dict that later steps reuse. |
| `step3c_mechanism(subject, worst_coverage, best_coverage)` | Explains why the worst coverage works: shot, pass, assist and turnover rates, shot-type and FG% splits, passing quality, screen location and Wilson intervals, all by coverage. |
| `step3d_tracking(worst_coverage)` | Checks the finding against raw events and 25 fps tracking for one real game: every pick he handled, his shots with defender distance, and a speed and distance analysis streamed frame by frame from the gzipped tracking file. Returns his speed ranking, or `None` if skipped. One game is a hint and not proof. |
| `step4_visuals(subject, findings, peer_avg_ppp)` | Draws ASCII charts: coverage-efficiency bars, a usage-against-vulnerability table and scatter, and a shot chart on a drawn half court. |
| `step5_conclusions(subject, peer_group, peer_avg_ppp, findings, tracking)` | The final text: verdict, mechanism, scouting report with a points-per-game estimate, counter-strategy, recruitment relevance, limitations and next steps. |
| `main()` | Checks the data folder exists, then calls the steps above in order. |

---

## 2. `analysis/analyze.py`

**Purpose:** A broader, exploratory script that I wrote first. It surveys the whole
dataset and not just one player. It prints three sections: league-wide shot aggregates,
event-level analysis across the 10 tracked games, and a tracking-data quality and
physical-load report for one game. It has no hypothesis test and no narrative.

**Run it:** `python analysis/analyze.py`. It takes about 4 to 20 seconds, depending on the
machine (4.0 s in the latest check), because it reads one full tracking file. It prints
216 lines.

### Functions
| Function | Purpose |
|---|---|
| `to_float(text_value)` | Convert a CSV cell to a float (`None` if blank). |
| `safe_div(numerator, denominator)` | Division that returns NaN instead of raising an error when the denominator is zero. |
| `load_csv(path)` | Load a CSV file into a list of dicts. |
| `aliases()` | Build a `{player_id: canonical_player_id}` map from `player_id_aliases.csv`, if present. |
| `section_shots()` | League-wide shot aggregates: totals, shot value by court zone, effect of defensive pressure, top scorers by points per shot, and the most "created" (off-the-dribble) shot diets. |
| `game_ids()`, `load_events(game_id)`, `load_game_data(game_id)` | The same per-game helpers as in `project.py`. |
| `official_scores()` | Official final scores from `data/matches.json`, used for score reconciliation. |
| `section_events()` | Event-level analysis across all 10 games: event-type volume, per-game chances and possessions, score reconciliation, shot quality against defender distance, calibration of the vendor shot-quality score, shot-type effectiveness, pick-and-roll coverage frequency and outcomes, and drive outcomes. |
| `section_tracking(game_id, max_frames)` | Streams one game's gzipped tracking file to report data quality (detection rate, prediction error, speeds, ball height) and physical load (top 10 players by distance covered). `max_frames` optionally stops after exactly that many frames. |
| `main()` | Runs `section_shots()`, `section_events()` and `section_tracking()` for the first tracked game, in order. |

---

## 3. `analysis/scouting.py`

**Purpose:** `project.py` studies one player. `scouting.py` applies the same method to
every player the season tables can judge, and prints the result as scouting cards and
role boards. Every effect and ranking is noise-adjusted with empirical-Bayes shrinkage.
It imports `project.py` for its thresholds and loaders, so the two scripts always agree.
The full guide is `analysis/SCOUTING.md`.

**Run it:**

```
python analysis/scouting.py                     cards, sheet and boards (about 1,330 lines)
python analysis/scouting.py --section cards     the 26 handler cards and the one-page sheet
python analysis/scouting.py --section boards    the four role boards only
python analysis/scouting.py --player "Perry"    one player: his rank in every role (and his card)
python analysis/scouting.py --top 0             boards list every qualifying player
```

### Functions
| Function | Purpose |
|---|---|
| `load_project_module()` | Import `analysis/project.py` by file path. Nothing in it runs on import. |
| `_role_rates(role)` | The count formulas (numerator terms, denominator terms) of one pick role, used when two ids of one person are merged. |
| `clean(text)`, `row_key(row)`, `is_number(x)`, `value(row, column)`, `per_game(row, column)` | Small helpers: plain-ASCII names, the (player, team) key of a row, number checks and cell reading. |
| `fmt3(x)`, `fmt_signed(x)`, `fmt_pct(fraction)` | Number formatters ("0.914", "-0.238", a percentage), with "n/a" when a value is missing. |
| `ppp_se(points_per_unit, n)` | Rough standard error of a points-per-pick or points-per-drive value. |
| `fg_points(shot_row, prefix)` | Field-goal points per attempt and its exact standard error. |
| `percentile_rank(x, values)` | The share (0-100) of the other values that are lower than `x`. |
| `empirical_bayes(values, variances)` | Shrink noisy per-player numbers toward their group mean (plain Python). |
| `alias_map()`, `merge_aliases(rows, aliases, formulas)` | Merge the rows of people listed under two ids into one row per club, recomputing every rate from the counts. |
| `load_tables()` | Load the three season tables, drop the "total" rows of traded players and merge aliases. |
| `print_data_notes(tables, dropped, merged)` | Row counts, traded players and merged people. |
| `coverage_effects(pick_rows)`, `coverage_reading(estimate)` | The shrunk effect of each coverage for every peer handler, and its plain-language reading from the defence's side. |
| `reliable_coverages(row)`, `raw_spread(row)`, `handler_estimates(row, effects)` | Per-handler coverage figures: PPP for coverages with enough picks, the raw best-minus-worst spread, and the shrunk estimates. |
| `profile_tags(row, peers)` | Tags for the metrics where a handler is in the top or bottom quarter. |
| `print_how_to_read()`, `print_handler_card(position, row, ctx)`, `print_scouting_sheet(summaries)` | The legend, one scouting card, and the one-page sheet of all card holders. |
| `build_board(rows, min_volume, volume_fn, value_fn, se_fn)`, `build_boards(tables)` | Qualifying rows with raw value, standard error and noise-adjusted value, ranked, for the four role boards. |
| `print_board_header(number, board)`, `shown(entries, top)` | Shared banner and the `--top` cut. |
| `print_shooters`, `print_handlers`, `print_screeners`, `print_drivers` | Print boards 3.1 to 3.4. |
| `print_player_lookup(query, tables, ctx, boards)` | Every role of every player whose name contains `query`. |
| `build_context(tables)` | Peer handlers, their coverage effects and the shot and drive lookups. |
| `main(argv)` | Parse the command line, load the data once and print the requested parts. |

---

## 4. `analysis/shot_quality.py`

**Purpose:** Answers "what makes one shot better than another?" for the 10 tracked games.
For each shot it takes the tracking frame at release and the frames 0.5 s and 1 s
earlier, and builds 30 features in five groups: location, defensive pressure, movement,
spacing and game context. It compares each feature against a baseline for the shot's
location, then ranks the features by a stratified AUC inside rim, two-point jumper and
three. The full write-up is `analysis/SHOT-QUALITY.md`.

**Run it:** `python analysis/shot_quality.py`. It takes about 7 to 20 seconds depending on
the machine (7.0 s in the latest check). Add `--progress` to see one line per game on
stderr while it runs. It prints a report of nine sections (401 lines) and writes nothing.
It fits no model. Two runs print the same report. It keeps 1,322 of the 1,459 shot
events: it drops 111 missed shots on which the shooter was fouled and 26 shots with no
location. (`ml_analysis/` uses 1,433 shots because it applies a different filter.)

### Functions
| Function | Purpose |
|---|---|
| `load_project_module()` | Import `analysis/project.py` as a module. |
| `distance_ft(a, b)`, `convex_hull_area(points)` | Distance between two points, and the area of the convex hull of a set of points. |
| `average_ranks(values)`, `auc_of(positive_values, negative_values)`, `auc_standard_error(auc, n_pos, n_neg)`, `spearman(xs, ys)`, `std_dev(values)`, `fmt_signed(value, decimals)` | Statistics helpers: ranks with ties, AUC, the Hanley and McNeil standard error, Spearman correlation, standard deviation, and signed number text. |
| `read_frames(game_id, wanted)` | Return `{frameIdx: parsed frame}` for the frames you ask for, streaming the tracking file once. |
| `oriented_players(frame, home_is_offence, sign)` | Split a frame into attackers and defenders, with x and y turned so the attack is always toward the same hoop. |
| `shot_features(shot, chance, minutes, frames, home_is_offence, audit)` | The feature dict of one shot, or `None` with the reason counted in the audit. |
| `build_shots()` | Build the shot table for the 10 tracked games. |
| `location_key(row)`, `add_location_baseline(rows)`, `stratum_of(row)` | The location baseline (three flag and 3 ft distance bin) and the rim / two-point jumper / three strata. |
| `cut_labeller`, `count_labeller`, `flag_labeller`, `tertile_labeller`, `build_bucketers(rows)` | Build the buckets and labels for each table of features. |
| `bucket_table(rows, title, labeller, order, with_sq)` | Print one table: shots, share, FG%, PPS and PPS above the location baseline with a 95% margin. |
| `stratified_auc(rows, key)`, `stratified_sq_correlation(rows, key)`, `feature_ranking(rows)` | AUC of a feature inside each location stratum, its correlation with the vendor `shotQuality`, and the ranking of all features. |
| `section_features(rows, bucketers, groups_wanted)` | Shared helper: prints the bucket tables of one group of features. |
| `section_data`, `section_location`, `section_pressure`, `section_movement`, `section_spacing`, `section_context`, `section_selection`, `section_ranking`, `section_conclusions` | One function for each of the nine report sections: data, location, pressure, movement, spacing, context, selection, ranking and conclusions. |
| `main()` | Build the shot table once and print every section. |

---

## 5. `docs/make_charts.py`

**Purpose:** Draws the same findings as `analysis/project.py` as real PNG charts (with
`matplotlib`) instead of ASCII, for the Markdown and PDF documentation. It imports
`analysis/project.py` (through `load_project_module()`, called `P` inside the script),
so the peer group, the thresholds and the subject can't disagree with the report. Every
number on a chart is computed when the script runs. Apart from the `ml_analysis/` folder,
it is the only script that needs a package outside the Python standard library.

**Run it:**

```
python docs/make_charts.py                  # writes the 7 PNGs into docs/images/
python docs/make_charts.py --out some/dir   # writes them into another folder
```

Files with the same names are overwritten, so use `--out` to preview a change without
touching the images that `DOCUMENTATION.md` links to. Install the dependency with
`python -m pip install matplotlib`.

### Functions
| Function | Purpose |
|---|---|
| `load_project_module()` | Import `analysis/project.py` by path and return it. |
| `save(fig, file_name, out_dir)` | Write a figure as a 150 dpi PNG into `out_dir` and report it. |
| `style(ax)`, `caption(fig, text, x, y, width)` | Clean axes style, and a wrapped grey caption under a figure (`x`, `y` and `width` are optional and place and wrap it). |
| `describe_correlation(r)`, `role_colour(cov, ctx)`, `worst_is_underused(ctx)` | Wording and colour helpers (best coverage red, worst green, others grey). |
| `gather(subject, peer_group)` | Compute every number the charts quote once, into a single dict. |
| `chart_coverage(ctx)` | Chart 1: his PPP against each reliable coverage, with the peer-average line. |
| `chart_usage_vs_value(ctx)` | Chart 2: how often each coverage is used against how well it works. |
| `chart_league_context(ctx)` | Chart 3: volume against efficiency for the whole peer group. |
| `peer_deltas(peer_group, coverage)` / `chart_peer_check(ctx)` | Chart 4: the worst-coverage effect for every qualifying peer (not a league-wide rule). |
| `chart_mechanism(ctx)` | Chart 5: four panels (shot rate, pass rate, FG2%, turnover rate) by coverage. |
| `draw_court(ax)` / `collect_shots(ids_by_game)` / `chart_shot_map(ids_by_game)` | Chart 6: every tracked shot he took, on a half court, made against missed. |
| `chart_shot_value()` | Chart 7: league-wide points per shot and shot share by court zone. |
| `parse_args()` / `main()` | Parse `--out`, load the subject and peers once and draw the charts in order, skipping any that can't be drawn. |

---

## 6. `docs/check_doc.py`

**Purpose:** A small read-only script that checks a Markdown file (default
`docs/DOCUMENTATION.md`) is safe to convert to PDF. It never edits anything.

**Run it:**

```
python docs/check_doc.py                   # checks docs/DOCUMENTATION.md
python docs/check_doc.py path/to/other.md  # checks another file
```

**Exit status:** `0` means every check passed, `1` means at least one problem was found
(the details are printed), and `2` means the file couldn't be read (missing, a folder,
no permission, or not UTF-8).

### What it checks
1. **Non-ASCII characters.** Some PDF engines and fonts show smart quotes, emoji and
   similar characters as missing-glyph boxes. Every offending character is reported by
   code point and name (for example `U+2014 EM DASH`) with its count and the line where
   it first appears, so the report itself is plain ASCII and can be redirected to a
   file.
2. **Image links.** Every local `![...](path)` reference outside a code fence and
   outside inline code must point to a file that exists. Paths in `<...>`, `%20` and `#`
   or `?` suffixes are handled. Web links (`http`, `https`, `data`) aren't checked.
3. **Code fences.** Triple-backtick lines must come in open and close pairs. An unclosed
   fence turns the rest of the document into literal code.
4. **Table consistency.** All rows of one table must have the same number of cells. The
   pipe at the start and end of a row is optional, and an escaped pipe is text. Fenced
   code blocks are skipped, because folder trees use `|` too.

**Not checked:** `~~~` fences, tables whose rows don't start with `|`, reference-style
images and HTML `<img>` tags.

### Functions
`read_text(path)`, `count_lines(text)`, `split_into_lines(text)`, `count_cells(row)`,
`check_non_ascii(text)`, `check_images(lines, base_dir)`, `check_fences(lines)`,
`check_tables(lines)` and `main(argv)`. The constants are `DEFAULT_DOC`,
`IMAGE_PATTERN`, `INLINE_CODE` and `REMOTE_PREFIXES`.

---

## 7. `fix_header.py` (repository root)

**Purpose:** A safety tool for one specific past problem. The module docstring at the
top of `analysis/project.py` was once duplicated and left unterminated, which put plain
prose into executable code and made the file impossible to run. The script detects that
kind of damage and can splice a known-good header back in front of the untouched body of
the file.

**It is safe by default.** With no options it only diagnoses and writes nothing. It does
nothing at all when the header is healthy, even with `--apply`. It keeps no copy of the
header inside the script. The replacement is read from a file you name with
`--header-from` (for example an earlier copy or a backup), so it can't go out of date.
Before writing, it saves a time-stamped, byte-for-byte backup next to the target, and it
refuses to write if the rebuilt file would still be damaged. It keeps the target's line
endings (LF or CRLF) and any UTF-8 byte-order mark.

**Run it:**

```
python fix_header.py                                          # diagnose project.py
python fix_header.py --header-from good_project.py            # dry run of a repair
python fix_header.py --header-from good_project.py --apply    # perform the repair
python fix_header.py --target other.py                        # check another file
```

`--target` is meant for copies of `project.py`. The checks describe its header layout, so
a different script (for example `analysis/analyze.py`, which has no
`WHAT THIS SCRIPT DOES` section) is reported as not having that layout.

**Exit status:** `0` means the target is healthy (or was repaired). `1` means it is
damaged and was not repaired. `2` means a file couldn't be read (missing, a folder, no
permission, or not UTF-8), or the repair couldn't be done safely (an unhealthy
`--header-from` file, or a target whose body can't be located).

"Healthy" means all of these:

- The file parses as Python (a UTF-8 byte-order mark is ignored).
- It starts with a module docstring, and `WHAT THIS SCRIPT DOES` appears exactly once in
  the top-level strings of the file. A duplicated docstring has it twice, whether or not
  the first copy was closed.
- The standard imports (`csv`, `gzip`, `json`, `math`, `os`) are present.
- The anchor line `AGG = os.path.join(ROOT, "aggregates")` appears exactly once.
  Everything above it is the replaceable header, and everything from it down is kept as
  it is.

### Functions
`read_text(path)`, `top_level_strings(tree)`, `diagnose(text)`, `anchor_index(lines)`,
`rebuild(damaged_text, good_text)`, `backup_path(target)`, `load(path, role)`,
`parse_args(argv)` and `main(argv)`. The constants are `DEFAULT_TARGET`, `ANCHOR`,
`REQUIRED_IMPORTS`, `SECTION_MARKER` and `BOM`.

---

## 8. `ml_analysis/` (the machine-learning folder)

**Purpose:** A machine-learning companion to `analysis/project.py`. It lives in its own
folder because it needs `numpy` and `scikit-learn`, and I wanted the rest of the
repository to stay standard-library-only. It is documented in `ml_analysis/START-HERE.md`
(for beginners), `ml_analysis/README.md` (overview and real results) and
`ml_analysis/CODE-EXPLAINED.md` (line-by-line walkthrough). Install the packages with
`pip install numpy scikit-learn`.

The scripts share one library, `ml_common.py`, which imports `analysis/project.py`. It
holds the pieces that used to be copied between the scripts: the pick dataset builder,
the model factories, the shared 5-fold cross-validation splitter, the AUC standard error
and no-skill band, a paired-bootstrap AUC comparison and the console formatting helpers.
The label the pick models predict is "the handler scored OR created a scoring chance"
(tags FGM, FGM3, AST, AST0, AST2, AST3, ASTF). It isn't simply "made or assisted".

| Script | Purpose |
|---|---|
| `ml_common.py` | Shared library (not run directly). |
| `ml_project.py` | Two checks aimed at limitations `project.py` already admits. (1) A trained shot-make model is compared with the vendor's `shotQuality` field, and the vendor score wins. (2) An empirical-Bayes shrinkage estimate of the switch-coverage effect across peer handlers. His raw -0.238 shrinks to about -0.07, because most of the spread between handlers is sampling noise. |
| `pick_outcome_model.py` | A Random Forest that predicts the pick outcome from coverage and location, with cross-validation and out-of-fold permutation importances. |
| `model_comparison.py` | Random Forest, Logistic Regression and Gradient Boosting on identical data and folds. |
| `metrics_report.py` | The full set of classification metrics (accuracy, precision, recall, F1, confusion matrix, log loss) for those three models, from honest out-of-fold predictions. |
| `neural_network_test.py` | Adds two small neural networks to the line-up to test whether they do any better. |
| `improved_models.py` | Rebuilds the shot and pick models with richer inputs (contest level, shot clock, player season rates that exclude the ten games) and a stricter leave-one-game-out test, with 95% ranges and paired bootstrap comparisons. About 18 s in the latest check (its own docstring says about 50 s). |

With only about 800 direct picks and 15 features, none of the first-generation
pick-outcome models beats the no-skill band (AUC about 0.46 to 0.54). `improved_models.py`
changes the picture a little:

* Shots: the richer inputs raise the AUC from 0.622 to 0.668 under the same strict test
  (a paired gain of +0.046, range +0.024 to +0.068). Most of the gain comes from the
  contest level. The vendor's `shotQuality` is still better (0.715).
* Picks: the full v2 models stay inside the band (0.514 and 0.518). Only a compact model
  (shot clock plus handler quality) reaches 0.563, above the band. Its inputs were chosen
  after looking at these same 823 picks, so it is a lead to confirm on new games and not a
  proof.

The scripts print these conclusions and don't hide them.

---

## 9. `docs/make_work_report.py`

**Purpose:** Builds a Word summary of the later work (the scouting cards and boards and the
improved models) with five new charts. The scouting and machine-learning numbers are not
typed in. The script runs `analysis/scouting.py` and `ml_analysis/improved_models.py`, reads
their printed output and draws the charts from it. The numbers about the first-generation
work are quoted from `analysis/ANALYSIS-SYSTEM.md`.

**It checks itself first.** Before it writes anything it compares the key numbers it quotes
(the `EXPECTED_ML`, `EXPECTED_BOARD_SIZES` and `EXPECTED_HUERTAS` constants) with the fresh
output. If any differs it stops and lists the differences, so the report can't contradict
the code. In the latest check this guard found no differences.

**Run it:**

```
python docs/make_work_report.py                              # runs both scripts, writes the report
python docs/make_work_report.py --out my_report.docx         # another file name
python docs/make_work_report.py --scouting-output s.txt --ml-output m.txt
                                                             # reuse saved outputs instead of running them
```

It overwrites `docs/WORK-REPORT.docx` and the five charts in `docs/images/work-report/`
(the seven charts of `make_charts.py` are only read). Install the packages with
`python -m pip install matplotlib python-docx`. The two scripts it runs need `numpy` and
`scikit-learn`.

### Functions
| Function | Purpose |
|---|---|
| `run_script(path)` | Run one project script and return its printed output (stops on failure). |
| `is_number(token)` | True for tokens such as 186, 1.409, -0.070 or 24.7%. |
| `parse_scouting(text)` / `parse_ml(text)` | Read the scouting sheet and the four role boards, and the model score tables, paired comparisons and shot-clock table, from the printed output. |
| `check_expected(sheet, boards, ml)` | List every quoted number that no longer matches the fresh output. |
| `code_stats(path)` | Docstring and comment counts of one Python file, measured with `ast`. |
| `style(ax)` / `save(fig, name)` | Common chart look, and writing one chart into `docs/images/work-report/`. |
| `chart_pipeline()`, `chart_scouting_sheet(sheet)`, `chart_role_boards(boards)`, `chart_shot_model(ml)`, `chart_pick_model(ml)` | The five charts: the system block diagram, raw against noise-adjusted coverage spread, the four role boards, the shot model scores, and the pick model against the no-skill band. |
| `write_report(path, sheet, boards, ml, charts, stats)` | Assemble every section of the Word report and save it. |
| `parse_args()` / `main()` | Parse the options, get and check the numbers, draw the charts and write the report. |

---

## How the scripts relate to each other

```
opendata-basketball/data/   <-- raw SkillCorner Open Data (CSV + JSON + gzip), read-only
        |
        |---- analysis/analyze.py      (broad, exploratory, whole-dataset report)
        |---- analysis/project.py      (the main one: one player, one question, full pipeline)
        |          ^
        |          |  imported by
        |---- analysis/scouting.py     (the same method for every player, noise-adjusted)
        |---- analysis/shot_quality.py (what makes one shot better than another)
        |---- docs/make_charts.py      (same numbers as project.py, drawn as PNGs)
        |---- ml_analysis/*.py         (imported helpers via ml_common.py; needs numpy + scikit-learn)
        |---- docs/make_work_report.py (runs scouting.py and improved_models.py, writes WORK-REPORT.docx)
        |
docs/DOCUMENTATION.md          <-- the written report, embeds the PNGs above
docs/check_doc.py              <-- checks that DOCUMENTATION.md is PDF-safe
fix_header.py                  <-- diagnose-only tool that guards project.py's header
```
