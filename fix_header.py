"""Check (and, if really needed, repair) the header of analysis/project.py.

WHY THIS SCRIPT EXISTS
----------------------
Once, the module docstring at the top of analysis/project.py was duplicated and
left unterminated, which put plain prose into executable code and made the file
impossible to run. This tool detects that kind of damage and can splice a
known-good header back in front of the untouched body of the file.

It is SAFE BY DEFAULT:

  * With no options it only DIAGNOSES. It never writes anything.
  * It does nothing at all when the header is healthy, even with --apply, so
    running it by mistake cannot overwrite a good file.
  * It never keeps a copy of the header inside this script. The replacement
    header is read from a file you name with --header-from (for example an
    earlier copy or a backup), so it can never go out of date with the real file.
  * Before writing it saves a time-stamped, byte-for-byte backup next to the
    target (project.py.YYYYMMDD-HHMMSS.bak) and re-checks the result, and it
    refuses to write if the rebuilt file would still be damaged.
  * The line endings of the target (LF or CRLF) are preserved, and so is a
    UTF-8 byte-order mark if the target starts with one.

HOW TO USE IT
-------------
    python fix_header.py
        Diagnose analysis/project.py. Prints "healthy" or the list of problems.
        Exit status 0 = healthy, 1 = damaged.

    python fix_header.py --header-from path/to/good_project.py
        Dry run: shows what a repair would do, writes nothing.

    python fix_header.py --header-from path/to/good_project.py --apply
        Performs the repair (only when the target is damaged).

    python fix_header.py --target other.py ...
        Work on a different file instead of analysis/project.py. The checks
        below describe the header layout of project.py, so another file is
        only reported as healthy if it has the same layout (analysis/analyze.py,
        for example, has no "WHAT THIS SCRIPT DOES" section and is reported as
        not matching that layout).

WHAT "HEALTHY" MEANS
--------------------
  1. the file parses as Python (a UTF-8 byte-order mark at the start is
     ignored, as Python itself ignores it);
  2. it starts with a module docstring, and the heading "WHAT THIS SCRIPT DOES"
     appears exactly once in the strings at the top level of the file. A
     duplicated docstring has it twice, whether or not the first copy was
     closed;
  3. the standard imports (csv, gzip, json, math, os) are present;
  4. the anchor line  AGG = os.path.join(ROOT, "aggregates")  appears exactly
     once. Everything from that line downward is the body and is kept as it is;
     everything above it is the header that gets replaced.

EXIT STATUS
-----------
    0   the target is healthy, or it was repaired
    1   the target is damaged and was not repaired (diagnosis or dry run)
    2   a file could not be read (missing, a folder, no permission, or not
        valid UTF-8), or the repair could not be done safely (an unhealthy
        --header-from file, or a target whose body cannot be located)
"""
import argparse
import ast
import datetime
import os
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT_TARGET = os.path.join(HERE, "analysis", "project.py")

# First line of the body that is kept unchanged (right after the header and the
# path set-up lines). Everything above it is the replaceable header.
ANCHOR = 'AGG = os.path.join(ROOT, "aggregates")'
REQUIRED_IMPORTS = {"csv", "gzip", "json", "math", "os"}
SECTION_MARKER = "WHAT THIS SCRIPT DOES"
BOM = "\ufeff"                      # UTF-8 byte-order mark, as read by Python


def read_text(path):
    """Return (text, uses_crlf, bom) for a file, keeping line endings untouched.

    Reading with newline="" stops Python from translating "\\r\\n", so the style
    of the file can be detected and restored when writing. A byte-order mark at
    the start is split off (bom is BOM or "") so that the text parses, and is
    put back when the file is written. Raises ValueError with a short reason
    when the path is a folder, cannot be opened, or is not valid UTF-8."""
    if os.path.isdir(path):
        raise ValueError("it is a folder, not a file")
    try:
        with open(path, encoding="utf-8", newline="") as handle:
            text = handle.read()
    except UnicodeDecodeError as error:
        raise ValueError("it is not valid UTF-8: %s" % error.reason)
    except OSError as error:
        raise ValueError(error.strerror or str(error))
    bom = BOM if text.startswith(BOM) else ""
    text = text[len(bom):]
    return text, "\r\n" in text, bom


def top_level_strings(tree):
    """Return every bare string statement at the top level of a parsed file.

    The module docstring is the first of them. A docstring that was pasted in
    twice and closed both times becomes a second bare string, which is why the
    section heading is counted across all of them and not only in the first."""
    return [node.value.value for node in tree.body
            if isinstance(node, ast.Expr) and isinstance(node.value, ast.Constant)
            and isinstance(node.value.value, str)]


def diagnose(text):
    """Return a list of problems found in the header of a project.py source text.

    An empty list means the header is healthy (see the section WHAT "HEALTHY"
    MEANS at the top of this file). A file that does not even parse is reported
    with the line number Python complains about and no further checks are made."""
    try:
        tree = ast.parse(text)
    except SyntaxError as error:
        return ["the file does not parse as Python: %s (line %s)" % (error.msg, error.lineno)]

    problems = []
    strings = top_level_strings(tree)
    sections = sum(block.count(SECTION_MARKER) for block in strings)
    if not ast.get_docstring(tree, clean=False):
        problems.append("there is no module docstring at the top of the file")
    elif sections == 0:
        problems.append("the docstring has no '%s' section, so this file does not have the header "
                        "layout of analysis/project.py" % SECTION_MARKER)
    elif sections > 1:
        problems.append("'%s' appears %d times in %d top-level string(s) (expected exactly 1) "
                        "- the docstring may be duplicated" % (SECTION_MARKER, sections, len(strings)))

    imported = {alias.name.split(".")[0] for node in tree.body if isinstance(node, ast.Import)
                for alias in node.names}
    missing = sorted(REQUIRED_IMPORTS - imported)
    if missing:
        problems.append("missing top-level imports: %s" % ", ".join(missing))

    n_anchors = sum(1 for line in text.splitlines() if line.startswith(ANCHOR))
    if n_anchors != 1:
        problems.append("the anchor line  %s  appears %d times (expected exactly 1)" % (ANCHOR, n_anchors))
    return problems


def anchor_index(lines):
    """Index of the anchor line in a list of lines, or None when absent."""
    for index, line in enumerate(lines):
        if line.startswith(ANCHOR):
            return index
    return None


def rebuild(damaged_text, good_text):
    """Return damaged_text with its header replaced by the header of good_text.

    Header = every line above the anchor line. Both texts are handled with
    "\\n" endings internally; the caller restores CRLF if the target used it."""
    damaged = damaged_text.replace("\r\n", "\n").splitlines(keepends=True)
    good = good_text.replace("\r\n", "\n").splitlines(keepends=True)
    damaged_at, good_at = anchor_index(damaged), anchor_index(good)
    if damaged_at is None:
        raise ValueError("the target has no anchor line, so its body cannot be located")
    if good_at is None:
        raise ValueError("the --header-from file has no anchor line")
    return "".join(good[:good_at]) + "".join(damaged[damaged_at:]), good_at, damaged_at


def backup_path(target):
    """A new, unused backup name next to the target, e.g. project.py.20260101-120000.bak."""
    stamp = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
    candidate = "%s.%s.bak" % (target, stamp)
    suffix = 1
    while os.path.exists(candidate):
        suffix += 1
        candidate = "%s.%s-%d.bak" % (target, stamp, suffix)
    return candidate


def load(path, role):
    """Read one file for main(): return read_text(path), or print why the file
    cannot be used and return None. role names the file in the message, for
    example "target file" or "--header-from file"."""
    if not os.path.exists(path):
        print("cannot find the %s: %s" % (role, path))
        return None
    try:
        return read_text(path)
    except ValueError as error:
        print("cannot read the %s (%s): %s" % (role, error, path))
        return None


def parse_args(argv):
    """Command-line options (see the top of this file)."""
    parser = argparse.ArgumentParser(description="Check and, if needed, repair the header of project.py.")
    parser.add_argument("--target", default=DEFAULT_TARGET, help="file to check (default: %(default)s)")
    parser.add_argument("--header-from", metavar="FILE", help="known-good file whose header replaces the damaged one")
    parser.add_argument("--apply", action="store_true", help="really write the repair (default is a dry run)")
    return parser.parse_args(argv)


def main(argv):
    """Diagnose the target and, only when asked and only when needed, repair it.

    Returns the process exit status described at the top of this file."""
    if hasattr(sys.stdout, "reconfigure"):
        # Python's syntax-error text can quote a character from the target that
        # the console cannot show; print it as an escape instead of crashing.
        sys.stdout.reconfigure(errors="backslashreplace")
    args = parse_args(argv)
    target = os.path.abspath(args.target)
    loaded = load(target, "target file")
    if loaded is None:
        return 2
    target_text, uses_crlf, target_bom = loaded

    problems = diagnose(target_text)
    if not problems:
        print("healthy: %s" % target)
        print("nothing to do (the header is a single, parseable docstring and the body anchor is present).")
        return 0

    print("DAMAGED: %s" % target)
    for problem in problems:
        print("  - " + problem)

    if not args.header_from:
        print("\nTo repair it, give a known-good copy:  python fix_header.py --header-from GOOD_FILE [--apply]")
        return 1

    good_path = os.path.abspath(args.header_from)
    print()
    loaded = load(good_path, "--header-from file")
    if loaded is None:
        return 2
    good_text = loaded[0]
    good_problems = diagnose(good_text)
    if good_problems:
        print("the --header-from file is not healthy itself, so it cannot be used:")
        for problem in good_problems:
            print("  - " + problem)
        return 2

    try:
        rebuilt, good_at, damaged_at = rebuild(target_text, good_text)
    except ValueError as error:
        print("cannot rebuild: %s" % error)
        return 2
    leftover = diagnose(rebuilt)
    if leftover:
        print("the rebuilt file would still be damaged, so nothing is written:")
        for problem in leftover:
            print("  - " + problem)
        return 2

    print("repair plan: replace the first %d lines of the target with the first %d lines of %s;"
          % (damaged_at, good_at, good_path))
    print("the body (from line %d of the target onward) is kept as it is." % (damaged_at + 1))
    if not args.apply:
        print("dry run - nothing was written. Add --apply to perform the repair.")
        return 1

    saved = backup_path(target)
    shutil.copyfile(target, saved)          # exact bytes of the damaged file
    final_text = rebuilt.replace("\n", "\r\n") if uses_crlf else rebuilt
    with open(target, "w", encoding="utf-8", newline="") as handle:
        handle.write(target_bom + final_text)
    print("backup saved to %s" % saved)
    print("repaired %s" % target)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
