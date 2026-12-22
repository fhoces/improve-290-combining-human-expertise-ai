#!/usr/bin/env python3
"""Reads the printed cells of Tables 1 and C.6 to C.11 from the text of the August 2026 revision of
NBER Working Paper 31422 (pdftotext-style text with '=== PAGE n ===' lines) into inputs/targets.tsv.
Usage: python3 code/make_targets.py <text of the paper>"""
import csv
import os
import re
import sys

TABLES = [("1", 8, "Table 1: Summary statistics", "summary_table.tex"),
          ("C.6", 9, "Table C.6:", "ate_top_level.tex"), ("C.7", 6, "Table C.7:", "ate_dev_gt_specs.tex"),
          ("C.8", 4, "Table C.8:", "ate_first_treatment.tex"), ("C.9", 5, "Table C.9:", "ate_pooled_abnormal.tex"),
          ("C.10", 6, "Table C.10:", "ate_incentives.tex"), ("C.11", 4, "Table C.11:", "ate_sess_ctrl.tex")]
CELL = re.compile(r"^(\(?-?[\d.,]*\d\)?|-|\(-\)|Yes|No)$")
here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
lines = open(sys.argv[1], encoding="utf-8").read().split("\n")
rows = []
for table, n, start, tex in TABLES:
    i = next(k for k, l in enumerate(lines) if l.startswith(start))
    page = next(l.split()[2] for l in reversed(lines[:i]) if l.startswith("=== PAGE"))
    j = next(k for k in range(i, len(lines)) if lines[k].startswith("Note:"))
    body = [l.strip() for l in lines[i + 1:j]]
    first = body.index("(1)")
    assert body[first:first + n] == [f"({k + 1})" for k in range(n)], table
    order = 0
    for l in body[first + n:]:
        if CELL.match(l):
            rows.append([table, page, tex, order, l])
            order += 1
os.makedirs(os.path.join(here, "inputs"), exist_ok=True)
with open(os.path.join(here, "inputs", "targets.tsv"), "w", newline="") as f:
    w = csv.writer(f, delimiter="\t", lineterminator="\n")
    w.writerow(["table", "pdf_page", "file_of_the_run", "order_in_table", "printed"])
    w.writerows(rows)
print(len(rows), "cells")
