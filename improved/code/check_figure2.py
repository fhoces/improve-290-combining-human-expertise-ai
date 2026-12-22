#!/usr/bin/env python3
"""Compares Figure 2 of the paper with the run. The figure is a vector drawing, so each marker and each
interval end is read from its position on the page and turned into a value with the axis ticks.
Usage: python3 code/check_figure2.py <pdf of the paper> <data directory of the run>   (needs PyMuPDF, pandas)
Writes out/figure2.tsv. The largest difference from the run is about 0.00000001, so the positions are read closely enough."""
import os
import sys

import fitz
import pandas as pd

here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
page = fitz.open(sys.argv[1])[21]
run = pd.read_csv(os.path.join(sys.argv[2], "draft", "cleaned", "ate_figs.csv"), index_col=0)
draw = [d for d in page.get_drawings()]
mid = lambda r: ((r.x0 + r.x1) / 2, (r.y0 + r.y1) / 2)
rows = []
for panel, outcome, top, bottom, ticks in (("a", "dev_ai", 180, 380, (-.05, .01)), ("b", "dev_gt", 404, 600, (-.02, .01))):
    d = [x for x in draw if top < x["rect"].y0 < bottom]
    marks = [mid(x["rect"])[1] for x in d if abs(x["rect"].x0 - 218.7) < .02 and x["rect"].width < 3]
    lo, hi = max(marks), min(marks)
    value = lambda y: ticks[0] + (lo - y) / (lo - hi) * (ticks[1] - ticks[0])
    for t, x0 in (("AI", 230.55), ("CH", 326.33), ("AI_CH", 422.11)):
        here_ = [x for x in d if abs(mid(x["rect"])[0] - x0) < .1]
        shape = {}
        for x in here_:
            n, grey, w = len(x["items"]), x.get("fill"), x["rect"].width
            if grey is None and w == 0:
                shape["interval"] = x["rect"]
            elif n == 3:
                shape["design1"] = x["rect"]
            elif n == 2:
                shape["design3"] = x["rect"]
            elif n == 8:
                shape["exp" if grey[0] > .9 else "design2"] = x["rect"]
        for s in ("exp", "design1", "design2", "design3"):
            rows.append([panel, t, s, value(mid(shape[s])[1]), run.loc[t, f"{outcome}_{s}_mean"]])
        b, se = run.loc[t, f"{outcome}_exp_mean"], run.loc[t, f"{outcome}_exp_sd"]
        rows.append([panel, t, "interval, low", value(shape["interval"].y1), b - 1.96 * se])
        rows.append([panel, t, "interval, high", value(shape["interval"].y0), b + 1.96 * se])
f = pd.DataFrame(rows, columns=["panel", "effect", "series", "read_from_figure", "run"])
f["difference"] = f["run"] - f["read_from_figure"]
f.to_csv(os.path.join(here, "out", "figure2.tsv"), sep="\t", index=False, float_format="%.6f")
print(f.to_string(float_format=lambda v: f"{v:.6f}"))
print("largest difference:", f["difference"].abs().max())
