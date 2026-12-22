#!/usr/bin/env python3
"""Second check (22 December 2026, another agent). Each cleaning step is computed again by separate code and compared with
the files the translation wrote. Nothing here feeds a result.
Usage: python3 test/second_check.py <package copy> <data directory of a finished run>"""
import os
import sys

import numpy as np
import pandas as pd
import scipy.stats

package, data = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])
os.environ["DIAGNOSTIC_AI_DIR"] = data
sys.path[:0] = [package, os.path.join(package, "analysis", "treatment_effects")]
import clean_data_utils
import te_utils

TWO = ["2_airspace_opacity", "34_cardiomediastinal_abnormality"]
KEY = ["patient_id", "pathology"]
failed = []


def check(what, ok):
    print(("passed  " if ok else "FAILED  ") + what)
    if not ok:
        failed.append(what)


def same(a, b):
    return np.array_equal(np.asarray(a, dtype=float), np.asarray(b, dtype=float), equal_nan=True)


def bins(v, breaks):
    out = np.full(len(v), np.nan)
    for k in range(len(breaks) - 1):
        out[(v >= breaks[k]) & (v < breaks[k + 1])] = k + 1
    return out


def stata(name, columns=None):
    return pd.read_stata(os.path.join(data, "draft", "cleaned", name), columns=columns)


osf = pd.read_table(os.path.join(data, "data", "experiment", "experiment_ingested", "data_public.txt.gz"), low_memory=False)
d = osf[(osf.treatment != "warmup") & ~osf.group_ground_truth].reset_index(drop=True)
main = d[d.pathology.isin(TWO)]

print("1. The posted file")
print(f"rows {len(osf)}, columns {osf.shape[1]}, sessions {osf.uid_clean.nunique()}; without practice and standard-setting reads {len(d)}")
reads = osf[osf.group_ground_truth & osf.uid_clean.str.startswith("gt_us") & (osf.treatment != "warmup")]
std = reads.assign(p=reads.probability.fillna(0)).groupby(KEY).p.agg(["mean", "std", "size"])
check("the diagnostic standard is the mean of five reads that the file holds, for every case and pathology", (std["size"] == 5).all())
own = osf[KEY].join(std, on=KEY)
check("  its mean and its yes or no value, computed again, equal the posted columns in all rows",
      np.abs(osf.gt_average_us - own["mean"]).max() < 1e-12 and (osf.gt_binary_simple_us == (own["mean"] > .5)).all())
check("the 41,920 rows of the main table: no missing report, AI prediction or standard, all shown to the reader",
      len(main) == 41920 and main[["probability", "alg_pred", "gt_binary_simple_us"]].notna().all().all() and main.visible.all())
y = (main.probability - (own.set_index(KEY)["mean"].groupby(level=[0, 1]).first().reindex(
    pd.MultiIndex.from_frame(main[KEY])).to_numpy() > .5)).abs()
m = y.groupby(main.treatment).mean()
print("main numbers with the standard computed from the reads: AI {:.6f}, CH {:.6f}, AI x CH {:.6f}, control mean {:.6f}".format(
    m["NIN_AI"] - m["NIN_NAI"], m["IN_NAI"] - m["NIN_NAI"], m["IN_AI"] - m["NIN_AI"] - m["IN_NAI"] + m["NIN_NAI"], m["NIN_NAI"]))

print("2. The cleaned file")
x = stata("experiment.dta")
check("no row dropped, order of the posted file kept", len(x) == len(d) and (x.uid_clean == d.uid_clean).all()
      and (x.pathology == d.pathology).all() and (x.patient_id == d.patient_id.astype(str)).all())
check("columns that must not change", all(same(d[c].fillna(0) if c == "probability" else d[c], x[c]) for c in (
    "probability", "alg_pred", "gt_binary_simple_us", "gt_average_us", "design", "round", "active_time", "num_clicks", "treat")))
check("the radiologist code is one to one with the radiologist", (x.radid.astype(str) == d.uid_clean.str[:-2]).all()
      and d.groupby("experiment_id").uid_clean.agg(lambda s: s.str[:-2].nunique()).max() == 1 and x.radid.nunique() == d.experiment_id.nunique())
for c in ("active_time", "num_clicks"):
    v = np.sort(d[c].dropna().to_numpy())
    h = int(.05 * len(v))
    check(f"extreme values of {c}: {h} rows in each tail, limits {v[h]:g} and {v[-h - 1]:g}", same(d[c].clip(v[h], v[-h - 1]), x[c + "_w5"]))
check("bins of the AI's report", same(bins(d.alg_pred.to_numpy(), [0, .2, .4, .6, .8, 1.1]), x.bins_ai_5)
      and same(bins(d.alg_pred.to_numpy(), [0, .3, .7, 1]), x.bins_ai_3))
with np.errstate(all="ignore"):
    p = 2 * scipy.stats.t.sf(np.abs((std["mean"] - .5) / (std["std"] / np.sqrt(5))), 4)
std["sure"] = np.where(std["std"] == 0, std["mean"] != .5, p < .05).astype(float)
own = d[KEY].join(std, on=KEY)
check("confident standard and lower cutoff", same(own.sure, x.gt_binary_confident_us) and same(own["mean"] > .3, x.gt_binary_lower_cutoff))
check("incentive", same(d.incentive_round.map({1: 1, 1000: 0}), x.incentivized))
code = {(1, 0): 1, (2, 0): 2, (2, 1): 3, (2, 2): 4, (2, 3): 5, (3, 0): 6}
check("session codes", same([code[k] for k in zip(d.design, d.experiment_session)], x.sess_d))

print("3. The two other files")
s = stata("SE.dta", ["uid_clean"] + KEY + ["treatment", "bins_se_5"])
s["patient_id"], s["experiment_id"] = s.patient_id.astype(int), s.uid_clean.where(~s.uid_clean.str.startswith("vn_exp_"), s.uid_clean.str[:-2])
who = ["experiment_id"] + KEY
q = d[d.design != 1]
for no_ai, ai in (("NIN_NAI", "NIN_AI"), ("IN_NAI", "IN_AI")):
    z = q[q.treatment.isin([no_ai, ai])]
    alone = z[z.treatment == no_ai].set_index(who).probability.fillna(0)
    z = z[who + ["treatment"]].join(alone.rename("alone"), on=who)
    j = z.merge(s[s.treatment.isin([no_ai, ai])], on=who + ["treatment"], how="outer", indicator=True)
    check(f"report without AI, conditions {no_ai} and {ai}: {len(z)} rows, every read has its pair", alone.index.is_unique
          and (j._merge == "both").all() and same(bins(j.alone.astype("float32").astype(float).to_numpy(), [0, .2, .4, .6, .8, 1.1]), j.bins_se_5))
f = stata("first_treat.dta", ["uid_clean", "first_treat"])
q = d[(d.design != 3) & (d.experiment_session == 0)]
change = {}
for u, r in q[q.pathology == TWO[0]].groupby("uid_clean"):
    r = r.sort_values("round")
    later = r["round"][r.treatment != r.treatment.iloc[0]]
    change[u] = later.min() if len(later) else np.inf
check("first condition of each radiologist", len(q) == len(f) and np.array_equal((q["round"] < q.uid_clean.map(change)).to_numpy(), (f.first_treat == 1).to_numpy()))

print("4. The calibrated reports: Table C.7, column 5, under three rules for the rows the logit drops")
t = x[x.pathology.isin(TWO)].copy()
cell = t.groupby(["radid", "pathology"], observed=True).gt_binary_simple_us
check("every one of the 454 cells has a positive case and a negative case", cell.ngroups == 454 and cell.nunique().min() == 2)
above = t[t.probability != 0]
one = above.groupby(["radid", "pathology"], observed=True).gt_binary_simple_us.transform("nunique") == 1
strict = t.copy()
import statsmodels.api as sm
dropped = one.index[one]
for _, c in t.loc[t.set_index(["radid", "pathology"]).index.isin(t.loc[dropped].set_index(["radid", "pathology"]).index)].groupby(
        ["radid", "pathology"], observed=True):
    kept = c.drop(index=c.index.intersection(dropped))
    strict.loc[c.index, "robust_rad_prob"] = np.float32(np.nan)
    strict.loc[kept.index, "robust_rad_prob"] = np.float32(kept.gt_binary_simple_us.mean())   # its reports are all zero
nothing = t.assign(robust_rad_prob=t.robust_rad_prob.fillna(0))
gap = 0.0
for _, c in t.groupby(["radid", "pathology"], observed=True):
    c = c[c.robust_rad_prob.notna()]
    if c.probability.nunique() == 1:
        continue
    try:
        fit = sm.GLM(c.gt_binary_simple_us.astype(float), sm.add_constant(c.probability), family=sm.families.Binomial()).fit(tol=1e-13, maxiter=300)
    except sm.tools.sm_exceptions.PerfectSeparationError:
        continue
    gap = max(gap, np.abs(fit.fittedvalues - c.robust_rad_prob).max())
check("the fitted reports equal those of statsmodels, cell by cell", gap < 1e-6)
printed = set()
for name, e in (("as built", t), ("within each cell", strict), ("none dropped", nothing)):
    b, se, n = te_utils.estimate_main_treat_effect(clean_data_utils.load_data(e, "top_level", rad_cal=True), "dev_gt_cal")
    print(f"  {name}: {n} rows; " + "; ".join(f"{k} {b[k]:.6f} ({se[k]:.6f})" for k in b))
    printed.add(tuple(f"{b[k]:.3f} {se[k]:.3f}" for k in b))
check("the three rules give the same estimates and errors at the printed digits", len(printed) == 1)
print("all passed" if not failed else f"{len(failed)} FAILED")
sys.exit(bool(failed))
