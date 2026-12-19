"""joloz: type diff.

Reads a CSV file, infers a type for every column from its majority of cells
and reports rows whose cells or field count differ from it.

>>> kind("42"), kind("4.5"), kind("007"), kind("true"), kind("2024-01-31"), kind("x"), kind("")
('int', 'float', 'zeros', 'bool', 'date', 'text', 'empty')
>>> rows = [["id", "n"], ["1", "5"], ["2", "x"], ["3", "7"]]
>>> [r[:2] for r in analyse(rows)]
[('ok', 'header ok'), ('ok', 'types match'), ('warn', "type diff: column 'n' is int, found text"), ('ok', 'types match')]
>>> analyse([["a", "b"], ["1", "2", "", ""]])[1][0]
'fix'
>>> run([])
2
"""
import csv
import io
import json
import re
import sys
from collections import Counter

VERSION = "0.3.6"


def kind(cell):
    """Return the inferred type of one cell."""
    c = cell.strip()
    if not c:
        return "empty"
    if re.fullmatch(r"0\d+", c):
        return "zeros"
    if re.fullmatch(r"[+-]?\d+", c):
        return "int"
    if re.fullmatch(r"[+-]?(\d+\.\d*|\.\d+)([eE][+-]?\d+)?", c):
        return "float"
    if c.lower() in ("true", "false"):
        return "bool"
    if re.fullmatch(r"\d{4}-\d\d-\d\d", c):
        return "date"
    return "text"


def analyse(rows, bom=False, mixed=False):
    """Return [(status, note, fixed_row), ...] for every row; row 0 is the header."""
    head = rows[0]
    norm = [re.sub(r"[\W_]+", "", h).lower() for h in head]
    notes = []
    if bom:
        notes.append("UTF-8 BOM removed")
    if mixed:
        notes.append("mixed line endings appear when files are concatenated")
    if len(set(norm)) != len(norm):
        res = [("warn", "header names differ only in case, spaces or punctuation", head)]
    elif notes:
        res = [("fix", "; ".join(notes), head)]
    else:
        res = [("ok", "header ok", head)]
    types = []
    for i in range(len(head)):
        c = Counter(kind(r[i]) for r in rows[1:] if i < len(r) and kind(r[i]) != "empty")
        top = c.most_common(1)
        types.append(top[0][0] if top and top[0][1] * 2 > sum(c.values()) else None)
    for r in rows[1:]:
        if len(r) > len(head) and not any(x.strip() for x in r[len(head):]):
            res.append(("fix", "empty trailing columns change the field count per row", r[:len(head)]))
        elif len(r) != len(head):
            res.append(("warn", "row has %d fields, header has %d" % (len(r), len(head)), r))
        else:
            bad = [i for i, x in enumerate(r) if kind(x) not in ("empty", types[i]) and types[i]
                   and not (types[i] == "float" and kind(x) == "int")]
            if bad:
                i = bad[0]
                k = kind(r[i])
                note = ("numeric-looking IDs lose leading zeros when opened in spreadsheets" if k == "zeros"
                        else "type diff: column '%s' is %s, found %s" % (head[i], types[i], k))
                res.append(("warn", note, r))
            else:
                res.append(("ok", "types match", r))
    return res


def run(argv):
    """Check the inputs named in argv and return an exit code."""
    quiet = fix = stdin = as_json = False
    limit, files, i = None, [], 0
    while i < len(argv):
        a = argv[i]
        if a == "--quiet":
            quiet = True
        elif a == "--fix":
            fix = True
        elif a in ("--stdin", "-"):
            stdin = True
        elif a == "--report":
            if i + 1 < len(argv) and argv[i + 1] == "json":
                as_json = True
                i += 1
        elif a == "--max":
            i += 1
            if i >= len(argv) or not argv[i].isdigit() or int(argv[i]) < 1:
                print("joloz: --max needs a positive integer", file=sys.stderr)
                return 2
            limit = int(argv[i])
        elif a.startswith("--"):
            print("joloz: unknown flag " + a, file=sys.stderr)
            return 2
        else:
            files.append(a)
        i += 1
    if not files and not stdin:
        print("usage: joloz FILE", file=sys.stderr)
        return 2
    try:
        if stdin:
            text = sys.stdin.buffer.read().decode("utf-8")
        else:
            with open(files[0], "rb") as f:
                text = f.read().decode("utf-8")
    except (OSError, UnicodeDecodeError):
        print("joloz: cannot read " + ("stdin" if stdin else files[0]), file=sys.stderr)
        return 2
    bom = text.startswith("﻿")
    text = text.lstrip("﻿")
    mixed = "\r\n" in text and re.search(r"(?<!\r)\n", text) is not None
    delim = ";" if text.split("\n", 1)[0].count(";") > text.split("\n", 1)[0].count(",") else ","
    rows = [r for r in csv.reader(io.StringIO(text, newline=""), delimiter=delim) if r]
    if not rows:
        return 0
    res = analyse(rows, bom, mixed)[:limit]
    code = 0
    for n, (status, note, _) in enumerate(res, 1):
        if status != "ok":
            code = 1
        if not quiet:
            print(json.dumps({"row": n, "status": status, "note": note}) if as_json
                  else "joloz: row %d: %s - %s" % (n, status, note))
    if fix:
        buf = io.StringIO()
        csv.writer(buf, delimiter=delim, lineterminator="\n").writerows(r[2] for r in res)
        if stdin:
            sys.stdout.write(buf.getvalue())
        else:
            with open(files[0] + ".fixed", "w", encoding="utf-8", newline="") as f:
                f.write(buf.getvalue())
    return code


if __name__ == "__main__":
    sys.exit(run(sys.argv[1:]))
