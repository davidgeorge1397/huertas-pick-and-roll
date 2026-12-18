"""Verify a markdown document (default: DOCUMENTATION.md) is safe to convert to PDF.

WHAT THIS SCRIPT DOES
---------------------
It runs four independent, purely textual sanity checks over the markdown source
before a PDF export tool gets anywhere near it, because each of these problems
tends to produce a silently broken or ugly PDF rather than a clear error:

  1. non-ASCII characters       - some PDF engines/fonts render these as
                                   missing-glyph boxes. Each one is reported
                                   by code point and Unicode name (for example
                                   U+2014 EM DASH), never as the character
                                   itself, so the report is plain ASCII and
                                   can be redirected to a file.
  2. broken image links         - a referenced image file that does not exist
                                   on disk renders as a blank gap. Web links
                                   (http, https, data) are not checked.
  3. unbalanced code fences     - a ``` line that is opened but never closed
                                   makes everything after it render as literal
                                   code instead of prose.
  4. inconsistent table widths  - a table row with a different number of cells
                                   than its neighbours usually means a column
                                   was dropped by accident and the table will
                                   render mis-aligned or garbled.

Lines inside a code fence are never treated as image links or table rows, so a
folder-tree diagram that uses "|" characters is not mistaken for a table.
Inline code (text between backticks) is not searched for image links either,
so a sentence that shows the syntax `![alt](path)` is not reported as missing.

No automatic fixing is done - the script only reports problems so they can be
fixed by hand before export.

LIMITS
------
These markdown forms are not checked: "~~~" code fences (only ``` is
recognised), tables whose rows do not start with "|", reference-style images
(![alt][ref]), HTML <img> tags, and image paths that contain ")".

HOW TO RUN IT
-------------
    python docs/check_doc.py                    # checks docs/DOCUMENTATION.md
    python docs/check_doc.py path/to/other.md   # checks another file

Image paths are resolved relative to the folder that holds the checked file.

EXIT STATUS
-----------
    0   every check passed
    1   at least one problem was found (the details are printed)
    2   the file could not be read (missing, a folder, no permission, or not
        valid UTF-8)
"""
import os
import re
import sys
import unicodedata
from urllib.parse import unquote

HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT_DOC = os.path.join(HERE, "DOCUMENTATION.md")

# ![alt text](path), ![alt text](path "title") or ![alt text](<path with spaces>).
# Group 1 is a path written inside <...>, group 2 a plain path; one of them is empty.
IMAGE_PATTERN = re.compile(r"!\[[^\]]*\]\(\s*(?:<([^>]+)>|([^)\s]+))[^)]*\)")
# An inline code span: a run of backticks, some text, then the same run again.
INLINE_CODE = re.compile(r"(`+).+?\1")
REMOTE_PREFIXES = ("http://", "https://", "data:")


def read_text(path):
    """Return the whole file as text, or exit with status 2 and a clear message.

    Windows line endings are normalised to "\\n" by Python's text mode, so the
    checks behave the same on CRLF and LF files. A UTF-8 byte-order mark at the
    start of the file is dropped ("utf-8-sig"), so it is not reported as a
    non-ASCII character. The file is closed again as soon as it has been read."""
    if os.path.isdir(path):
        print("this is a folder, not a file: %s" % path)
        sys.exit(2)
    try:
        with open(path, encoding="utf-8-sig") as handle:
            return handle.read()
    except FileNotFoundError:
        print("cannot find the file: %s" % path)
    except UnicodeDecodeError as error:
        print("not valid UTF-8 (%s): %s" % (error.reason, path))
    except OSError as error:
        print("cannot read the file (%s): %s" % (error.strerror or error, path))
    sys.exit(2)


def count_lines(text):
    """Return the number of lines as an editor shows them: a newline at the very
    end does not start an extra line, and an empty file has 0 lines."""
    if not text:
        return 0
    return text.count("\n") + (0 if text.endswith("\n") else 1)


def split_into_lines(text):
    """Return [(line_number, line_text, inside_code_fence)] for the document.

    A fence line is any line whose first non-blank characters are three
    backticks. It toggles the fence state, and is itself reported as inside the
    fence so that neither the opening nor the closing marker is read as prose.
    The same rule is used by every check, so they can never disagree."""
    lines = []
    inside_fence = False
    for number, line in enumerate(text.split("\n"), 1):
        if line.lstrip().startswith("```"):
            inside_fence = not inside_fence
            lines.append((number, line, True))
        else:
            lines.append((number, line, inside_fence))
    return lines


def count_cells(row):
    """Return the number of cells in one table row.

    Cells are separated by "|". An escaped pipe (\\|) is text, not a separator,
    and the pipe at the very start and at the very end of a row is optional in
    markdown, so "| a | b |" and "| a | b" both have 2 cells."""
    row = row.strip().replace("\\|", "")
    if row.startswith("|"):
        row = row[1:]
    if row.endswith("|"):
        row = row[:-1]
    return row.count("|") + 1


def check_non_ascii(text):
    """Problem 1: report every character above codepoint 127, with its count and
    the line where it first appears.

    Each character is named by code point and Unicode name (U+2014 EM DASH)
    instead of being printed, so the report never fails on a console or in a
    redirected file that cannot show it."""
    counts, first_line = {}, {}
    for number, line in enumerate(text.split("\n"), 1):
        for character in line:
            if ord(character) > 127:
                counts[character] = counts.get(character, 0) + 1
                first_line.setdefault(character, number)
    if not counts:
        print("non-ascii       : none - safe")
        return []
    print("NON-ASCII FOUND : %d character(s), %d different - listed below"
          % (sum(counts.values()), len(counts)))
    return ["non-ASCII U+%04X %s x%d, first on line %d"
            % (ord(ch), unicodedata.name(ch, "(no name)"), count, first_line[ch])
            for ch, count in counts.items()]


def check_images(lines, base_dir):
    """Problem 2: every local image referenced outside a code fence must exist.

    Inline code spans are removed from a line before it is searched. Paths are
    resolved against base_dir. URL-encoded characters (%20) are decoded and any
    "#fragment" or "?query" part is dropped before the lookup."""
    references = []
    for number, line, inside_fence in lines:
        if inside_fence:
            continue
        for in_angle_brackets, plain in IMAGE_PATTERN.findall(INLINE_CODE.sub("", line)):
            path = (in_angle_brackets or plain).strip()
            if not path.lower().startswith(REMOTE_PREFIXES):
                references.append((number, path))
    missing = []
    for number, path in references:
        clean = unquote(re.split(r"[?#]", path)[0])
        if not os.path.exists(os.path.join(base_dir, clean)):
            missing.append((number, path))
    print("images linked   :", len(references))
    print("images missing  :", [path for _, path in missing] if missing else "none - safe")
    return ["image not found: %s (line %d)" % (path, number) for number, path in missing]


def check_fences(lines):
    """Problem 3: code fences must come in open/close pairs.

    Uses the same toggle as split_into_lines(), so an odd number of fence lines
    is reported together with the line of the fence that was never closed."""
    fence_lines = [number for number, line, _ in lines if line.lstrip().startswith("```")]
    balanced = len(fence_lines) % 2 == 0
    print("code fences     :", len(fence_lines), "(even = balanced)" if balanced else "ODD - UNBALANCED")
    if balanced:
        return []
    return ["code fence opened on line %d is never closed" % fence_lines[-1]]


def check_tables(lines):
    """Problem 4: all rows of one table must have the same number of cells.

    A table is a run of consecutive lines that start with "|" outside a code
    fence; count_cells() decides how many cells each row has. The run is also
    checked when the document ends, so a table on the last lines is not
    skipped."""
    problems = []
    block = []                      # [(line_number, cell_count)] of the current table

    def close_block():
        """Record the current table if its rows disagree, then start a new one."""
        if len(block) > 1:
            counts = sorted({cells for _, cells in block})
            if len(counts) > 1:
                problems.append((block[0][0], counts))
        block.clear()

    for number, line, inside_fence in lines:
        if not inside_fence and line.strip().startswith("|"):
            block.append((number, count_cells(line)))
        else:
            close_block()
    close_block()                   # the document may end inside a table
    if problems:
        print("table issues    : tables starting on line(s)",
              ", ".join(str(start) for start, _ in problems))
    else:
        print("table issues    : none - safe")
    return ["table starting on line %d has rows with different cell counts %s" % (start, counts)
            for start, counts in problems]


def main(argv):
    """Run the four checks on the file named in argv[1] (or DEFAULT_DOC) and
    return the process exit status described at the top of this file."""
    if hasattr(sys.stdout, "reconfigure"):
        # A file name or an image path may itself contain characters the
        # console cannot show; print those as escapes instead of crashing.
        sys.stdout.reconfigure(errors="backslashreplace")
    path = os.path.abspath(argv[1]) if len(argv) > 1 else DEFAULT_DOC
    text = read_text(path)
    print("file            :", path)
    print("lines           :", count_lines(text))
    print("characters      :", len(text))

    lines = split_into_lines(text)
    problems = []
    problems += check_non_ascii(text)
    problems += check_images(lines, os.path.dirname(path))
    problems += check_fences(lines)
    problems += check_tables(lines)

    if problems:
        print("\n%d problem(s) found:" % len(problems))
        for problem in problems:
            print("  - " + problem)
        return 1
    print("\nall checks passed")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
