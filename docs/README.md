# docs/

The full project documentation in one file, with charts.

| File | What it is |
|---|---|
| `DOCUMENTATION.md` | The whole project in one document. 12 sections and 7 charts. It converts to PDF cleanly. |
| `CODE-EXPLAINED.md` | The code explained for someone who doesn't know Python. Every snippet is followed by a plain-English translation. |
| `SCRIPTS-OVERVIEW.md` | One page listing every script and function in the repository, how to run each one and what it needs. |
| `BEST-RESULTS.md` | The best result of every analysis and script, with the number, a plain-words reading and the source. |
| `RELIABILITY.md` | Optional extra: for every analysis, what is solid, what is only a hint and what the data does not support. |
| `CHANGES.md` | What was revised in this version of the project and why, checked against the original. |
| `PRESENTATION.md` | A slide-by-slide script (26 slides) for presenting the analysis, with the numbers and where each one comes from. |
| `make_charts.py` | Generates the 7 charts from the raw data (needs matplotlib). |
| `make_work_report.py` | Builds `WORK-REPORT.docx`, a Word summary of the later work, with 5 extra charts (needs matplotlib and python-docx). It runs `scouting.py` and `improved_models.py` first. |
| `make_analysis_report.py` | Builds `ANALYSIS-REPORT.docx` (needs matplotlib and python-docx). It draws 3 extra charts into `images/analysis-report/`. |
| `ANALYSIS-REPORT.docx` | Word document with every analysis (A1 to A7): the question, what was done, 15 figures and a table of all results. |
| `WORK-REPORT.docx` | The Word report written by `make_work_report.py`. |
| `check_doc.py` | Checks that a document is safe to convert to PDF. It never edits anything. |
| `images/` | The 7 chart PNGs, plus `images/work-report/` with the 5 charts of the Word report. |

## Convert to PDF

Use whichever of these you have.

**VS Code:** install the "Markdown PDF" extension, right-click `DOCUMENTATION.md` and
choose *Markdown PDF: Export (pdf)*.

**Pandoc:**

```
pandoc docs/DOCUMENTATION.md -o documentation.pdf
```

**Browser:** open the Markdown preview and print to PDF.

Keep `images/` in the same folder as the document, because the image links are relative.

## Why it converts cleanly

`check_doc.py` checks four things that often break a PDF export. This is its current
output for `DOCUMENTATION.md`:

```
file            : c:\Integration\data_analyze_b\docs\DOCUMENTATION.md
lines           : 896
characters      : 40116
non-ascii       : none - safe
images linked   : 7
images missing  : none - safe
code fences     : 16 (even = balanced)
table issues    : none - safe

all checks passed
```

- **Plain ASCII throughout.** There are no smart quotes, dashes, arrows or emoji, so
  there are no font or encoding problems.
- **All 7 image links point to files that exist.**
- **Code fences are balanced.** An unclosed fence swallows the rest of a document.
- **Tables have the same number of columns in every row,** so no row collapses.

There are also `page-break-after` markers between the major sections. Tools that honour
them give clean section breaks, and the others ignore them.

Run the check again after any edit:

```
python docs\check_doc.py
python docs\check_doc.py path\to\other.md     (check another file)
```

The exit status is 0 if every check passed, 1 if at least one problem was found (it is
printed), and 2 if the file couldn't be read (missing, a folder, or not UTF-8). The
script never changes the file. A non-ASCII character is reported by its code point and
name (for example `U+2014 EM DASH`) and never printed as itself, so the report can be
saved with `>`.

It doesn't check `~~~` fences, tables whose rows don't start with `|`, reference-style
images or HTML `<img>` tags.

## Regenerate the charts

```
python docs\make_charts.py                  (overwrites the PNGs in docs\images)
python docs\make_charts.py --out some\dir   (writes them to another folder instead)
```

This needs matplotlib (`pip install matplotlib`) and takes a few seconds. The chart
script imports `analysis\project.py`, so every number on a chart comes from the same
code as the printed report. Use `--out` to preview changes without touching the images
that `DOCUMENTATION.md` links to. The analysis itself needs no extra packages. Only the
charts and the optional `..\ml_analysis\` folder do.

## The 7 charts

| Image | What it shows |
|---|---|
| `01-coverage-efficiency.png` | The headline. Points per screen against each of the three coverages. |
| `02-usage-vs-value.png` | The argument. How often each coverage is used against how well it works. |
| `03-league-context.png` | Volume against efficiency for all 26 busy handlers, which is why this subject was chosen. |
| `04-peer-check.png` | The check on the result. The same test applied to all 26, showing it isn't a general rule. |
| `05-mechanism.png` | Four panels showing why the switch works. |
| `06-shot-map.png` | Every shot he took in the tracked games he appears in (1 of the 10), on a drawn half court. |
| `07-league-shot-value.png` | League context: shot value against how often each shot is taken. |

The colours are the same on every chart. Red means dangerous for the defence, green
means the defensive answer works, and grey is neutral.

## Related

The `../analysis/` folder holds the code, the written report (`REPORT.md`,
`PITCH.md`) and three plain-language guides. `DOCUMENTATION.md` here puts all of it into
a single document. The optional `../ml_analysis/` folder holds the machine-learning
second opinion (start with its `START-HERE.md`). `../START-HERE.md` is the plain-language
page for running everything.

**Data credit:** SkillCorner Open Data (Basketball), Liga ACB 2025-2026.
