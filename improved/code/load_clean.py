#!/usr/bin/env python3
"""Python translation of analysis/treatment_effects/clean/load_clean.do, the one Stata step of the
replication package for Agarwal, Moehring, Rajpurkar and Salz, "Combining Human Expertise with
Artificial Intelligence: Experimental Evidence from Radiology" (Zenodo 10.5281/zenodo.24805660).

Reads   $DIAGNOSTIC_AI_DIR/draft/raw/experiment.dta        (written by the authors' master.py)
Writes  $DIAGNOSTIC_AI_DIR/draft/cleaned/{experiment,first_treat,SE,SE_IN,SE_NIN}.dta

Each function names the lines of the do-file it stands for. Stata's silent rules that matter here:
 - `gen` and `egen cut` store single precision, and a comparison with a constant is made in double;
 - a missing value counts as larger than any number;
 - `encode` numbers the labels in alphabetical (byte) order;
 - `logit` drops a regressor that is non-zero only where the outcome never varies, with those rows,
   and `predict` leaves those rows missing.
"""
import os
import sys

import numpy as np
import pandas as pd

NOT_TOP = ("106_abnormal", "78_support_device_hardware")


def encode(s):
    """encode x, gen(y): codes 1, 2, ... in alphabetical order; an empty string is missing."""
    s = s.where(s != "", None)
    return pd.Categorical(s, categories=sorted(s.dropna().unique()))


def cut_icodes(x, at):
    """egen y = cut(x), at(...) icodes: bin number from 0; outside [first, last) is missing."""
    v = np.asarray(x, dtype="float64")
    code = np.searchsorted(np.asarray(at, dtype="float64"), v, side="right") - 1.0
    code[~((v >= at[0]) & (v < at[-1]))] = np.nan
    return code.astype("float32")


def winsor(x, p):
    """winsor x, p(p): h = int(p * N) values in each tail take the nearest kept value; missing stay."""
    v = np.asarray(x, dtype="float64").copy()
    ok = ~np.isnan(v)
    s = np.sort(v[ok])
    h = int(p * len(s))
    if h == 0:
        raise ValueError("0 values to be Winsorized")
    v[ok] = np.clip(v[ok], s[h], s[len(s) - h - 1])
    return v


def proper(s):
    """Stata's proper(): capital after any character that is not a letter, the rest lower case."""
    out, prev = [], False
    for c in s:
        out.append(c.lower() if prev else c.upper())
        prev = c.isalpha()
    return "".join(out)


def path_label(p):
    """Lines 60-65: the figure label built from the pathology name."""
    a = (p.split("_") + [""] * 6)[:6]
    a[1] = proper(a[1])
    if a[0] == "68":
        a[2] = "(shoulders)"
    if a[0] == "58":
        a[2] = "(ribs)"
    return " ".join(a[1:5])


def fit_cell(x, y, max_iter=60):
    """Logit of y on a constant and x in one cell. Returns the fitted probabilities and a status."""
    n, k = len(y), y.sum()
    if k == 0 or k == n:
        return np.full(n, k / n), "constant outcome"
    if np.ptp(x) == 0:
        return np.full(n, k / n), "constant report"
    z = (x - x.mean()) / x.std()
    X = np.column_stack([np.ones(n), z])
    b, ll_old, status = np.zeros(2), -np.inf, "no convergence (separated)"
    for _ in range(max_iter):
        eta = np.clip(X @ b, -500, 500)
        mu = 1 / (1 + np.exp(-eta))
        ll = -np.sum(np.logaddexp(0, np.where(y == 1, -eta, eta)))
        if abs(ll - ll_old) < 1e-12 * (1 + abs(ll)):
            status = "converged" if np.abs(b).max() < 20 else "separated"
            break
        ll_old = ll
        w = mu * (1 - mu)
        H = X.T @ (X * w[:, None])
        if np.linalg.cond(H) > 1e13:
            status = "separated"
            break
        b = b + np.linalg.solve(H, X.T @ (y - mu))
    return mu, status


def calibrated_reports(rad, path, prob, y):
    """Lines 68-97: logit y i.path##c.prob##i.rad on the two top-level pathologies, then predict.

    The model is saturated in radiologist x pathology, so it splits into one logit per cell. What does
    not split is Stata's search for perfect predictors, which goes over the columns of the full model;
    it is done here in the order of the columns. Cells with no positive case are set to 0 (the authors'
    last step). rad and path are integer codes from 0. Returns the prediction (NaN where Stata leaves a
    missing value) and the counts for the log.
    """
    n_rad = rad.max() + 1
    p1 = path == 1
    used = np.ones(len(y), dtype=bool)
    rows_of = [np.flatnonzero(rad == r) for r in range(n_rad)]
    everyone = np.arange(len(y))

    def screen(rows, nonzero):
        r = rows[nonzero[rows] & used[rows]]
        if len(r) and (y[r] == y[r][0]).all():
            used[r] = False
            return 1
        return 0

    yes, has_prob = np.ones(len(y), dtype=bool), prob != 0
    n_rules = sum(screen(everyone, c) for c in (p1, has_prob, p1 & has_prob))
    for c in (yes, p1, has_prob, p1 & has_prob):       # i.rad, path#rad, rad#c.prob, path#rad#c.prob
        n_rules += sum(screen(rows_of[r], c) for r in range(1, n_rad))

    pred = np.full(len(y), np.nan)
    status = {}
    no_pos = 0
    for r in range(n_rad):
        for q in (0, 1):
            cell = rows_of[r][path[rows_of[r]] == q]
            if len(cell) == 0:
                continue
            if y[cell].max() == 0:
                pred[cell] = 0.0
                no_pos += 1
                continue
            use = cell[used[cell]]
            if len(use):
                pred[use], st = fit_cell(prob[use], y[use])
                status[st] = status.get(st, 0) + 1
    info = {"rows": len(y), "rows dropped by the perfect-prediction rule": int((~used).sum()),
            "columns dropped by the rule": n_rules, "cells with no positive case, set to 0": no_pos,
            "rows left missing": int(np.isnan(pred).sum()), "cells fitted": status}
    return pred, info


def own_report_bins(df, no_ai, with_ai):
    """Lines 109-143: bins of the radiologist's own report without AI, clinical history held fixed."""
    d = df[(df["design"] != 1) & df["treatment"].isin([no_ai, with_ai])]
    order = np.lexsort((d["ntreatment"].cat.codes, d["npathology"].cat.codes,
                        d["npatientid"].cat.codes, d["radid"].cat.codes))
    d = d.iloc[order].reset_index(drop=True)
    if no_ai == "NIN_NAI":     # the do-file has this check (isid) in the first block only
        assert not d.duplicated(["radid", "patient_id", "pathology", "treatment"]).any()
    pid, pat = d["npatientid"].cat.codes.to_numpy(), d["npathology"].cat.codes.to_numpy()
    same = np.r_[False, (pid[1:] == pid[:-1]) & (pat[1:] == pat[:-1])]
    se0 = np.where((d["treatment"] == no_ai).to_numpy() & same, d["probability"], np.nan).astype("float32")
    nxt = np.r_[se0[1:], np.float32(np.nan)]
    se0 = np.where(np.isnan(nxt), se0, nxt)
    d["bins_se_5"] = cut_icodes(se0, [0, .2, .4, .6, .8, 1.1]) + np.float32(1)
    d["bins_se_3"] = cut_icodes(se0, [0, .3, .7, 1.1]) + np.float32(1)
    return d


def first_treatment(df):
    """Lines 145-168: rounds before a radiologist's first change of information condition."""
    d = df[(df["design"] != 3) & (df["experiment_session"] == 0)].copy()
    code = d["ntreatment"].cat.codes
    first_round = d.groupby("radid", observed=True)["round"].transform("min")
    # the do-file takes the mean code over the rows of the first round; one round has one condition
    start = code.where(d["round"] == first_round).groupby(d["radid"], observed=True).transform("mean")
    change = d["round"].where(code != start).groupby(d["radid"], observed=True).transform("min")
    d["first_treat"] = np.where(d["round"] < change.fillna(np.inf), 1.0, np.nan).astype("float32")
    return d


def main():
    root = os.environ["DIAGNOSTIC_AI_DIR"]
    out = os.path.join(root, "draft", "cleaned")
    df = pd.read_stata(os.path.join(root, "draft", "raw", "experiment.dta"))
    log = [f"rows read: {len(df)}"]

    # lines 22-28
    new = {"npatientid": encode(df["patient_id"]), "ntreatment": encode(df["treatment"]),
           "npathology": encode(df["pathology"]), "nuid": encode(df["uid"]),
           "radid": encode(df["uid_clean"].str[:-2])}
    # lines 30-42
    gt, ai = df["gt_binary_simple_us"], df["alg_pred"]
    one = np.float32(1)
    new["bins_ai_5"] = cut_icodes(ai, [0, .2, .4, .6, .8, 1.1]) + one
    new["bins_ai_3"] = cut_icodes(ai, [0, .3, .7, 1]) + one
    new["bins_ai_gt"] = cut_icodes((ai - gt).abs().astype("float32"), [0, .2, .4, .6, .8, 1]) + one
    # lines 44-50; a missing value would count as larger than .3 and not as smaller than .05
    new["gt_binary_confident_us"] = (df["gt_average_pval_us"] < 0.05).astype("float32")
    new["gt_binary_lower_cutoff"] = ((df["gt_average_us"] > 0.3) | df["gt_average_us"].isna()).astype("float32")
    # lines 52-58
    new["active_time_w5"] = winsor(df["active_time"], .05)
    new["num_clicks_w5"] = winsor(df["num_clicks"], .05)
    new["incentivized"] = df["incentive_round"].map({1: 1.0, 1000: 0.0}).astype("float32")
    # lines 60-65
    new["path"] = df["pathology"].map({p: path_label(p) for p in df["pathology"].unique()})
    df = pd.concat([df, pd.DataFrame(new, index=df.index)], axis=1)

    # lines 68-97: calibrated reports
    top = ((df["level"] == 0) & ~df["pathology"].isin(NOT_TOP) & df["alg_pred"].notna()).to_numpy()
    paths = np.sort(df.loc[top, "npathology"].cat.codes.unique())
    assert len(paths) == 2, paths
    pred, info = calibrated_reports(
        df.loc[top, "radid"].cat.codes.to_numpy().astype(int),
        (df.loc[top, "npathology"].cat.codes == paths[1]).to_numpy().astype(int),
        df.loc[top, "probability"].to_numpy(), df.loc[top, "gt_binary_simple_us"].to_numpy().astype(int))
    df["robust_rad_prob"] = np.float32(np.nan)
    df.loc[top, "robust_rad_prob"] = pred.astype("float32")
    log += [f"calibration, {k}: {v}" for k, v in info.items()]

    # lines 99-107: sess = group(design experiment_session)
    keys = df[["design", "experiment_session"]].dropna().drop_duplicates().sort_values(["design", "experiment_session"])
    keys["sess"] = np.arange(1, len(keys) + 1, dtype="float32")
    assert len(keys) == 6, keys
    df["sess"] = df[["design", "experiment_session"]].merge(keys, how="left")["sess"].to_numpy()
    df["sess_d"] = df["sess"]
    log.append("sessions: " + str({(int(a), int(b)): int(c) for a, b, c in keys.to_numpy()}))

    # lines 92-97: the merge, and the sort by radiologist and pathology it brings, happens only when some
    # cell has no positive case. Otherwise every sort in the do-file is undone and the rows keep the file's order.
    if info["cells with no positive case, set to 0"]:
        df = df.iloc[np.lexsort((df["npathology"].cat.codes, df["radid"].cat.codes))].reset_index(drop=True)

    def save(d, name):
        d.to_stata(os.path.join(out, name), write_index=False, version=118)
        log.append(f"{name}: {len(d)} rows, {d['radid'].nunique()} radiologists")

    nin = own_report_bins(df, "NIN_NAI", "NIN_AI")
    save(nin, "SE_NIN.dta")
    cin = own_report_bins(df, "IN_NAI", "IN_AI")
    save(cin, "SE_IN.dta")
    save(pd.concat([nin, cin], ignore_index=True), "SE.dta")
    ft = first_treatment(df)
    log.append(f"first_treat == 1: {int((ft['first_treat'] == 1).sum())} rows")
    save(ft, "first_treat.dta")
    del nin, cin, ft
    save(df, "experiment.dta")

    for w in ("active_time_w5", "num_clicks_w5"):
        log.append(f"{w}: from {df[w].min():g} to {df[w].max():g}, {int(df[w].notna().sum())} rows")
    log.append(f"radiologists: {df['radid'].nunique()}; positive share, confident rows: "
               f"{int(df['gt_binary_confident_us'].sum())}")
    with open(os.path.join(out, "load_clean_log.txt"), "w") as f:
        f.write("\n".join(log) + "\n")
    print("\n".join(log))


if __name__ == "__main__":
    sys.exit(main())
