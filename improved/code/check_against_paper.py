#!/usr/bin/env python3
"""Compares the tables written by the authors' code with the cells printed in the paper (inputs/targets.tsv).
Usage: python3 code/check_against_paper.py <data directory of the run>
Writes out/checks.tsv (every cell) and out/checks.txt (counts, and each cell that differs)."""
import csv
import os
import re
import sys

here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
tables = os.path.join(sys.argv[1], "draft", "assets", "exp", "tables")


def read_tex(path):
    """Cells of a table in reading order, each with its row label and column."""
    cells, label, body = [], "", False
    for line in open(path):
        if not body:
            body = re.search(r"&\s*\(1\)\s*&", line) is not None
            continue
        if "&" not in line:
            continue
        parts = [p.strip() for p in line.strip().rstrip("\\").split("&")]
        se = parts[0] == ""
        label = parts[0] or label
        col = 0
        for p in parts[1:]:
            col += 1
            m = re.match(r"\\multicolumn\{(\d)\}\{c\}\{(.*)\}$", p)
            cells.append((label + (" (se)" if se else ""), col, m[2] if m else p))
            col += int(m[1]) - 1 if m else 0
    return cells


printed = {}
for r in csv.DictReader(open(os.path.join(here, "inputs", "targets.tsv")), delimiter="\t"):
    printed.setdefault((r["table"], r["file_of_the_run"]), []).append(r["printed"])
out, summary, ok = [], [], True
for (table, tex), want in printed.items():
    got = read_tex(os.path.join(tables, tex))
    if len(got) != len(want):
        summary.append(f"Table {table}: {len(want)} printed cells, {len(got)} in the run. NOT COMPARED")
        ok = False
        continue
    same = 0
    for (row, col, g), w in zip(got, want):
        eq = g == w
        same += eq
        out.append([table, row, col, w, g, "equal" if eq else "differs"])
    summary.append(f"Table {table}: {same} of {len(want)} cells equal")
n, e = len(out), sum(r[5] == "equal" for r in out)
summary.append(f"All tables: {e} of {n} cells equal")
summary += [f"  differs: Table {t}, {r}, column {c}: printed {w}, run {g}" for t, r, c, w, g, v in out if v != "equal"]
const = os.path.join(sys.argv[1], "draft", "assets", "constants")
for name, want, what in (("devgt_ch_versus_control.txt", "4.0", "clinical history on the deviation from the standard, percent"),
                         ("devai_ai_versus_control.txt", "18.3", "AI on the deviation from the AI, percent")):
    got = open(os.path.join(const, name)).read().strip()
    summary.append(f"Text, {what}: printed {want}, run {got}: {'equal' if got == want else 'differs'}")
os.makedirs(os.path.join(here, "out"), exist_ok=True)
with open(os.path.join(here, "out", "checks.tsv"), "w", newline="") as f:
    w = csv.writer(f, delimiter="\t", lineterminator="\n")
    w.writerow(["table", "row", "column", "printed", "run", "verdict"])
    w.writerows(out)
open(os.path.join(here, "out", "checks.txt"), "w").write("\n".join(summary) + "\n")
print("\n".join(summary))
sys.exit(0 if ok else 1)
