#!/usr/bin/env python3
"""Two diagnoses; nothing here feeds a result. (1) How far the order of the rows moves the clustered errors.
(2) Why one of the 525 printed cells, a count of rows, differs from the run.
Usage: PYTHONPATH=<package copy> DIAGNOSTIC_AI_DIR=<data directory> python3 test/why_a_cell_differs.py <package copy>"""
import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.join(sys.argv[1], "analysis", "treatment_effects"))
import clean_data_utils as cdu
import te_utils

NOT_TOP = ["106_abnormal", "78_support_device_hardware"]
cols = ["radid", "patient_id", "pathology", "probability", "alg_pred", "gt_binary_simple_us", "gt_binary_simple_experiment",
        "gt_binary_simple_experimentNoCH", "gt_binary_lower_cutoff", "gt_average_us", "treat", "active_time", "active_time_w5",
        "num_clicks_w5", "level", "design", "incentivized", "sess_d", "with_ai", "with_ch"]
d = pd.read_stata(os.path.join(os.environ["DIAGNOSTIC_AI_DIR"], "draft", "cleaned", "experiment.dta"), columns=cols)
top = d[(d.level == 0) & d.alg_pred.notna() & ~d.pathology.isin(NOT_TOP)]


class Quiet:
    def __enter__(self): self.o, sys.stdout = sys.stdout, open(os.devnull, "w")
    def __exit__(self, *a): sys.stdout = self.o


def stats(order_seed, exact=False):
    e = top if order_seed is None else top.sample(frac=1, random_state=order_seed)
    fit = te_utils.AbsorbingLS.fit
    if exact:
        te_utils.AbsorbingLS.fit = lambda s, **k: fit(s, **{**k, "clusters": k["clusters"].astype("int64")})
    try:
        with Quiet():
            t = cdu.load_data(e, level="top_level")
            _, se, _ = te_utils.estimate_main_treat_effect(t, "dev_gt")
            _, _, _, f = te_utils.estimate_main_treat_effect_sessions(t, "dev_ai", path_fe=False)
    finally:
        te_utils.AbsorbingLS.fit = fit
    return se["ai"], se["ch"], f["F"], f["p"]


print("1. Order of the rows: errors of Table C.6, column 4, and Wald statistic of Table C.11, column 1 (printed 3.56, 0.61)")
fmt = "   {:34s} se(AI) {:.6f}  se(CH) {:.6f}  Wald {:.4f}  p {:.4f}"
print(fmt.format("row order of the run", *stats(None)))
r = np.array([stats(s) for s in range(20)])
print(fmt.format("20 random row orders, lowest", *r.min(0)))
print(fmt.format("20 random row orders, highest", *r.max(0)))
print(f"   random orders whose Wald statistic prints as 3.56: {(np.round(r[:, 2], 2) == 3.56).sum()} of 20")
print(fmt.format("same, cluster codes in 64 bits", *stats(None, exact=True)))
print(fmt.format("same in 64 bits, a random order", *stats(1, exact=True)))

print("2. Table C.7, column 5 (printed 41917 rows)")
nz = top[top.probability != 0]
for keys, name in ((["radid", "pathology"], "own radiologist and pathology"),):
    g = nz.groupby(keys, observed=True).gt_binary_simple_us
    one = g.agg(["nunique", "size"])
    one = one[one["nunique"] == 1]
    print(f"   rows with a report above zero where the outcome never varies within {name}: {int(one['size'].sum())}")
    print(one.to_string())
