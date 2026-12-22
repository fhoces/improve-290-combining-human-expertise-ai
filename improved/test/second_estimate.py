#!/usr/bin/env python3
"""A second estimate of Table C.6, columns (1) and (4), that uses neither the authors' code nor the
translation: straight from the OSF file, least squares and two-way clustered errors written out here.
Usage: python3 test/second_estimate.py <data_public.txt.gz>"""
import sys

import numpy as np
import pandas as pd

use = ["uid_clean", "patient_id", "pathology", "treatment", "probability", "alg_pred", "gt_binary_simple_us", "group_ground_truth"]
d = pd.read_table(sys.argv[1], usecols=use)
d = d[(d.treatment != "warmup") & ~d.group_ground_truth
      & d.pathology.isin(["2_airspace_opacity", "34_cardiomediastinal_abnormality"])]
rad = d.uid_clean.where(~d.uid_clean.str.startswith("vn_exp_"), d.uid_clean.str.rsplit("_", n=1).str[0])
ai = d.treatment.str.endswith("_AI").to_numpy(float)
ch = d.treatment.str.startswith("IN_").to_numpy(float)
X = np.column_stack([ai, ch, ai * ch, np.ones(len(d))])
bread = np.linalg.inv(X.T @ X)
r, p = pd.factorize(rad)[0], pd.factorize(d.patient_id)[0]
n, k = X.shape


def cov(e, g, adjust):
    s = np.zeros((g.max() + 1, k))
    np.add.at(s, g, X * e[:, None])
    c = g.max() + 1
    f = c / (c - 1) * (n - 1) / (n - k) if adjust else 1
    return f * bread @ s.T @ s @ bread


print(f"observations {n}, radiologists {r.max() + 1}, patients {p.max() + 1}")
for name, y in (("deviation from AI", d.alg_pred), ("deviation from the diagnostic standard", d.gt_binary_simple_us)):
    y = (d.probability - y).abs().to_numpy()
    b = bread @ X.T @ y
    e = y - X @ b
    print(name)
    for adjust in (False, True):
        both = pd.factorize(r * 1000 + p)[0]
        V = cov(e, r, adjust) + cov(e, p, adjust) - cov(e, both, adjust)
        print("  small-sample factor" if adjust else "  no small-sample factor", "; ".join(
            f"{l} {v:.6f} ({s:.6f})" for l, v, s in zip(("AI", "CH", "AI x CH", "control"), b, np.sqrt(np.diag(V)))))
