"""Ablation studies: remove ONE component at a time and measure the change.

Owner: Harikant Sharma

All ablations use the SAME patient-grouped folds, seed and tuned settings as
the full system (A0), and are measured on out-of-fold predictions of the dev
set, so the test set is not reused.

A0  Full proposed system
A1  No imbalance handling (no class weights)
A2  No engineered features (raw diagnosis codes, no utilisation / medication counts)
A3  No demographic attributes as inputs (race, gender, age removed)
A4  No fairness mitigation (taken from the fairness stage: base vs mitigated, test set)
A5  Default 0.5 threshold instead of the recall-targeted threshold
"""
import logging

import numpy as np
import pandas as pd

from src.data.clean_data import sensitive_frame
from src.evaluation.metrics import classification_metrics
from src.features.build_features import feature_lists
from src.models.train import run_model

log = logging.getLogger("pipeline")


def equal_opportunity_gap(y, pred, groups) -> float:
    rec = []
    for g in np.unique(groups):
        m = (groups == g) & (y == 1)
        if m.sum() > 0:
            rec.append(pred[m].mean())
    return float(max(rec) - min(rec)) if rec else np.nan


def _row(label, change, result, df, threshold=None):
    y = df["target"].values[result.dev_idx]
    thr = result.threshold if threshold is None else threshold
    m = classification_metrics(y, result.oof_cal, thr)
    sens = sensitive_frame(df.iloc[result.dev_idx])
    pred = (result.oof_cal >= thr).astype(int)
    return {
        "id": label, "change": change,
        "cv_roc_auc": result.fold_scores.roc_auc.mean(), "cv_pr_auc": result.fold_scores.pr_auc.mean(),
        "threshold": thr, "recall": m["recall"], "precision": m["precision"],
        "share_flagged": m["share_flagged"],
        "eo_gap_race": equal_opportunity_gap(y, pred, sens["race"].values),
        "eo_gap_gender": equal_opportunity_gap(y, pred, sens["gender"].values),
        "eo_gap_age_group": equal_opportunity_gap(y, pred, sens["age_group"].values),
    }


def run_ablations(df, splits, cfg, name, params, base_result, fairness_cost=None) -> pd.DataFrame:
    rows = [_row("A0", "Full proposed system", base_result, df)]

    num, cat = feature_lists(cfg)
    r1 = run_model(name, params, df, splits, cfg, num, cat, imbalance=False, fit_final=False)
    rows.append(_row("A1", "No imbalance handling", r1, df))

    num2, cat2 = feature_lists(cfg, use_engineered=False)
    r2 = run_model(name, params, df, splits, cfg, num2, cat2, fit_final=False)
    rows.append(_row("A2", "No engineered features", r2, df))

    num3, cat3 = feature_lists(cfg, use_demographics=False)
    r3 = run_model(name, params, df, splits, cfg, num3, cat3, fit_final=False)
    rows.append(_row("A3", "No demographic attributes", r3, df))

    rows.append(_row("A5", "Default 0.5 threshold", base_result, df, threshold=0.5))

    table = pd.DataFrame(rows)
    a0 = table.iloc[0]
    for col in ("cv_roc_auc", "cv_pr_auc", "recall", "precision", "eo_gap_race"):
        table[f"delta_{col}"] = table[col] - a0[col]

    if fairness_cost is not None:
        # A4: from the fairness stage (test set): base model vs best mitigation
        base = fairness_cost[fairness_cost.method == "No mitigation"].iloc[0]
        note = pd.DataFrame([{
            "id": "A4", "change": "No fairness mitigation (see fairness_mitigation_cost.csv; test set)",
            "recall": base["recall"], "precision": base["precision"], "share_flagged": base["share_flagged"],
            "eo_gap_race": base["eo_gap_race"], "eo_gap_gender": base["eo_gap_gender"],
            "eo_gap_age_group": base["eo_gap_age_group"],
        }])
        table = pd.concat([table, note], ignore_index=True)
    log.info("Ablation |\n%s", table[["id", "change", "cv_roc_auc", "cv_pr_auc", "recall", "precision"]]
             .round(4).to_string(index=False))
    return table
