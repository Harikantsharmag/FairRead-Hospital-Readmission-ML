"""Training engine: cross-validation, out-of-fold predictions and the final fit.

Owner: Harikant Sharma

One function, run_model(), does the whole job for any model so that every
model is treated in exactly the same way:
1. Cross-validate on the dev set with the SAME patient-grouped folds
   -> per-fold ROC-AUC / PR-AUC (used for the corrected t-test)
   -> out-of-fold (OOF) probabilities for every dev row
2. Fit a calibrator on the OOF probabilities
3. Choose the decision threshold on the calibrated OOF probabilities
4. Refit the pipeline on the whole dev set
5. Predict the test set (only when asked - the test set is used once, at the end)
"""
import logging
import time
from dataclasses import dataclass, field

import numpy as np
import pandas as pd
from sklearn.base import clone
from sklearn.metrics import average_precision_score, roc_auc_score

from src.models.registry import build_pipeline, supports_sample_weight
from src.models.threshold import CalibratedModel, Calibrator, select_threshold

log = logging.getLogger("pipeline")


@dataclass
class ModelResult:
    name: str
    params: dict
    fold_scores: pd.DataFrame
    oof_raw: np.ndarray                      # raw OOF probabilities (dev rows only, in dev order)
    oof_cal: np.ndarray                      # calibrated OOF probabilities
    dev_idx: np.ndarray
    threshold: float
    model: CalibratedModel = None            # final model fitted on all dev data
    test_proba: np.ndarray = None            # calibrated test probabilities
    info: dict = field(default_factory=dict)


def positive_weight(y) -> float:
    y = np.asarray(y)
    return float((y == 0).sum() / max((y == 1).sum(), 1))


def fit_pipeline(pipe, X, y, sample_weight, name):
    if sample_weight is not None:
        if not supports_sample_weight(name):
            raise ValueError(f"{name} does not support sample weights")
        pipe.fit(X, y, clf__sample_weight=sample_weight)
    else:
        pipe.fit(X, y)
    return pipe


def cross_validate_oof(name, params, df, folds, dev_idx, cfg, num_cols, cat_cols,
                       imbalance=True, smotenc=False, sample_weight=None):
    """Return (fold score table, OOF probabilities aligned with dev_idx)."""
    cols = num_cols + cat_cols
    y_all = df["target"].values
    pos_w = positive_weight(y_all[dev_idx])
    template = build_pipeline(name, params, cfg, num_cols, cat_cols, pos_w, imbalance, smotenc)
    pos_in_dev = {row: i for i, row in enumerate(dev_idx)}
    oof_sum = np.zeros(len(dev_idx))
    oof_n = np.zeros(len(dev_idx))
    rows = []
    for k, (tr, va) in enumerate(folds):
        t0 = time.time()
        pipe = clone(template)
        sw = None if sample_weight is None else sample_weight[tr]
        fit_pipeline(pipe, df.iloc[tr][cols], y_all[tr], sw, name)
        p = pipe.predict_proba(df.iloc[va][cols])[:, 1]
        idx = np.fromiter((pos_in_dev[r] for r in va), dtype=int, count=len(va))
        oof_sum[idx] += p
        oof_n[idx] += 1
        rows.append({
            "model": name, "fold": k,
            "roc_auc": roc_auc_score(y_all[va], p),
            "pr_auc": average_precision_score(y_all[va], p),
            "n_train": len(tr), "n_val": len(va), "seconds": round(time.time() - t0, 1),
        })
    oof = oof_sum / np.maximum(oof_n, 1)
    scores = pd.DataFrame(rows)
    log.info("CV | %-20s ROC-AUC %.4f +/- %.4f | PR-AUC %.4f", name,
             scores.roc_auc.mean(), scores.roc_auc.std(), scores.pr_auc.mean())
    return scores, oof


def run_model(name, params, df, splits, cfg, num_cols, cat_cols, imbalance=True,
              smotenc=False, sample_weight=None, fit_final=True, predict_test=True) -> ModelResult:
    dev_idx, test_idx, folds = splits["dev_idx"], splits["test_idx"], splits["folds"]
    y_dev = df["target"].values[dev_idx]
    scores, oof = cross_validate_oof(name, params, df, folds, dev_idx, cfg, num_cols, cat_cols,
                                     imbalance, smotenc, sample_weight)
    calibrator = Calibrator(cfg["calibration"]["method"]).fit(oof, y_dev)
    oof_cal = calibrator.transform(oof)
    thr = select_threshold(y_dev, oof_cal, cfg["threshold"]["target_recall"])
    result = ModelResult(name, params, scores, oof, oof_cal, dev_idx, thr)
    if fit_final:
        cols = num_cols + cat_cols
        pipe = build_pipeline(name, params, cfg, num_cols, cat_cols, positive_weight(y_dev), imbalance, smotenc)
        sw = None if sample_weight is None else sample_weight[dev_idx]
        fit_pipeline(pipe, df.iloc[dev_idx][cols], y_dev, sw, name)
        result.model = CalibratedModel(pipe, calibrator, thr, num_cols, cat_cols, name)
        if predict_test:
            result.test_proba = result.model.predict_proba(df.iloc[test_idx])
    return result
