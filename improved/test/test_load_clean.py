#!/usr/bin/env python3
"""Execution tests of code/load_clean.py on small made-up cases with known answers. No number from here is
reported anywhere. Usage: python3 test/test_load_clean.py"""
import os
import sys
import tempfile

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "code"))
import load_clean as lc

nan = np.nan
# cut: a break belongs to the bin above it; the last break and values outside are missing
np.testing.assert_array_equal(lc.cut_icodes([0, .2, .19, 1, 1.1, -.1, nan], [0, .2, .4, .6, .8, 1.1]), [0, 1, 0, 4, nan, nan, nan])
np.testing.assert_array_equal(lc.cut_icodes([.7, 1.0], [0, .3, .7, 1]), [2, nan])
# single precision, as gen stores it: .7 becomes a little less than .7 and falls in the bin below
np.testing.assert_array_equal(lc.cut_icodes(np.float32([.7, .2]), [0, .2, .7, 1.1]), [1, 1])
# winsor: h = int(.05 * 40) = 2 values in each tail; missing stay out of the count
w = lc.winsor(list(range(40)) + [nan], .05)
assert np.nanmin(w) == 2 and np.nanmax(w) == 37 and np.isnan(w[-1]) and (w[:40] == 2).sum() == 3
# encode: alphabetical, "34_" after "2_" and "10_" before both
assert list(lc.encode(pd.Series(["34_b", "2_a", "10_c", ""])).codes) == [2, 1, 0, -1]
assert lc.path_label("2_airspace_opacity") == "Airspace opacity  "
assert lc.path_label("58_fracture") == "Fracture (ribs)  " and lc.path_label("68_fracture") == "Fracture (shoulders)  "
# logit: against statsmodels, in a full model with two radiologists and two pathologies
import statsmodels.formula.api as smf
r = np.random.RandomState(1)
d = pd.DataFrame({"rad": np.repeat([0, 1], 200), "path": np.tile([0, 1], 200), "p": r.uniform(.05, .95, 400)})
d["y"] = (r.uniform(size=400) < d.p).astype(int)
pred, info = lc.calibrated_reports(d.rad.to_numpy(), d.path.to_numpy(), d.p.to_numpy(), d.y.to_numpy())
full = smf.logit("y ~ C(path) * p * C(rad)", d).fit(disp=0, maxiter=200, tol=1e-12)
assert np.abs(pred - full.predict(d)).max() < 1e-6 and info["rows left missing"] == 0
# perfect prediction: radiologist 2, pathology 2 has one report above zero, on a negative case
e = d.copy()
c = (e.rad == 1) & (e.path == 1)
e.loc[c, "p"] = 0.0
i = e.index[c & (e.y == 0)][0]
e.loc[i, "p"] = .3
pred, info = lc.calibrated_reports(e.rad.to_numpy(), e.path.to_numpy(), e.p.to_numpy(), e.y.to_numpy())
assert np.flatnonzero(np.isnan(pred)).tolist() == [i]
rest = c & (e.index != i)
assert np.allclose(pred[rest], e.y[rest].mean())
# a cell with no positive case gets 0
e = d.copy()
e.loc[c, "y"] = 0
pred, _ = lc.calibrated_reports(e.rad.to_numpy(), e.path.to_numpy(), e.p.to_numpy(), e.y.to_numpy())
assert (pred[c] == 0).all()
# own report without AI goes to both rows of the pair; first change of condition
f = pd.DataFrame({"radid": ["a"] * 6, "patient_id": ["1", "1", "2", "2", "3", "3"], "pathology": ["2_a"] * 6,
                  "treatment": ["NIN_AI", "NIN_NAI", "NIN_NAI", "NIN_AI", "IN_AI", "IN_NAI"], "design": 2.0,
                  "probability": [.9, .1, .5, .3, .5, .85], "experiment_session": 0, "round": [3, 1, 2, 4, 5, 6]})
f["radid"], f["npatientid"] = pd.Categorical(f.radid), lc.encode(f.patient_id)
f["npathology"], f["ntreatment"] = lc.encode(f.pathology), lc.encode(f.treatment)
assert lc.own_report_bins(f, "NIN_NAI", "NIN_AI")["bins_se_5"].tolist() == [1, 1, 3, 3]
assert lc.own_report_bins(f, "IN_NAI", "IN_AI")["bins_se_5"].tolist() == [5, 5]
assert lc.first_treatment(f).query("first_treat == 1")["round"].tolist() == [1, 2]
print("all tests passed")
