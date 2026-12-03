"""Fairness audit per race, gender and age group (SPEC-4, SPEC-6 per group).

Owner: Aastha Mistry

For each group we report:
- count and number of readmitted patients (so small groups are visible)
- recall (= true-positive rate) and false-negative rate  <- equal opportunity
- false-positive rate                                    <- equalised odds
- selection rate (share flagged high-risk)                <- demographic parity
- precision, ROC-AUC, Brier score and mean predicted vs observed rate (calibration)
- bootstrap 95% confidence intervals for recall

Equal-opportunity gap = highest group recall - lowest group recall.
Target (SPEC-4): <= 0.05 after mitigation.
"""
import logging

import numpy as np
import pandas as pd
from fairlearn.metrics import (MetricFrame, demographic_parity_difference, equalized_odds_difference,
                               false_negative_rate, false_positive_rate, selection_rate,
                               true_positive_rate)
from sklearn.metrics import brier_score_loss, precision_score, roc_auc_score

log = logging.getLogger("pipeline")


def _safe_auc(y, p):
    return roc_auc_score(y, p) if len(np.unique(y)) == 2 else np.nan


def bootstrap_recall(y, pred, groups, n_boot: int, seed: int):
    """Bootstrap 95% CI of recall per group and of the max-min recall gap."""
    rng = np.random.default_rng(seed)
    y = np.asarray(y)
    pred = np.asarray(pred)
    labels, g = np.unique(groups, return_inverse=True)
    k = len(labels)
    n = len(y)
    recalls = np.full((n_boot, k), np.nan)
    for b in range(n_boot):
        i = rng.integers(0, n, n)
        pos = np.bincount(g[i], weights=(y[i] == 1), minlength=k)
        tp = np.bincount(g[i], weights=((y[i] == 1) & (pred[i] == 1)), minlength=k)
        with np.errstate(invalid="ignore", divide="ignore"):
            recalls[b] = np.where(pos > 0, tp / pos, np.nan)
    gaps = np.nanmax(recalls, axis=1) - np.nanmin(recalls, axis=1)
    ci = {lab: (np.nanpercentile(recalls[:, j], 2.5), np.nanpercentile(recalls[:, j], 97.5))
          for j, lab in enumerate(labels)}
    return ci, (np.percentile(gaps, 2.5), np.percentile(gaps, 97.5))


def audit(y, pred, proba, sens: pd.DataFrame, n_boot: int, seed: int, proba_available=True):
    """Return (per-group table, summary table with gaps per attribute)."""
    y = np.asarray(y)
    pred = np.asarray(pred)
    metrics = {
        "recall": true_positive_rate, "fnr": false_negative_rate, "fpr": false_positive_rate,
        "selection_rate": selection_rate,
        "precision": lambda yt, yp: precision_score(yt, yp, zero_division=0),
    }
    group_rows, summary = [], []
    for attr in sens.columns:
        groups = sens[attr].values
        mf = MetricFrame(metrics=metrics, y_true=y, y_pred=pred, sensitive_features=groups)
        t = mf.by_group.reset_index().rename(columns={"sensitive_feature_0": "group", attr: "group"})
        t.insert(0, "attribute", attr)
        t["count"] = [int((groups == gname).sum()) for gname in t.group]
        t["positives"] = [int(((groups == gname) & (y == 1)).sum()) for gname in t.group]
        if proba_available:
            t["roc_auc"] = [_safe_auc(y[groups == gname], proba[groups == gname]) for gname in t.group]
            t["brier"] = [brier_score_loss(y[groups == gname], proba[groups == gname]) for gname in t.group]
            t["mean_predicted"] = [proba[groups == gname].mean() for gname in t.group]
        t["observed_rate"] = [y[groups == gname].mean() for gname in t.group]
        ci, gap_ci = bootstrap_recall(y, pred, groups, n_boot, seed)
        t["recall_ci_low"] = [ci[gname][0] for gname in t.group]
        t["recall_ci_high"] = [ci[gname][1] for gname in t.group]
        group_rows.append(t)
        rec = t["recall"]
        summary.append({
            "attribute": attr,
            "eo_gap": rec.max() - rec.min(),
            "eo_gap_ci_low": gap_ci[0], "eo_gap_ci_high": gap_ci[1],
            "highest_recall_group": t.loc[rec.idxmax(), "group"],
            "lowest_recall_group": t.loc[rec.idxmin(), "group"],
            "equalized_odds_diff": equalized_odds_difference(y, pred, sensitive_features=groups),
            "demographic_parity_diff": demographic_parity_difference(y, pred, sensitive_features=groups),
            "smallest_group_n": int(t["count"].min()),
        })
    groups_table = pd.concat(group_rows, ignore_index=True)
    summary_table = pd.DataFrame(summary)
    log.info("Fairness |\n%s", summary_table[["attribute", "eo_gap", "eo_gap_ci_low", "eo_gap_ci_high",
                                              "lowest_recall_group", "highest_recall_group"]].round(4).to_string(index=False))
    return groups_table, summary_table
