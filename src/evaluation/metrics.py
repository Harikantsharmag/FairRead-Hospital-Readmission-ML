"""Evaluation metrics (SPEC-1, SPEC-2, SPEC-3, SPEC-6).

Owner: Harikant Sharma

Accuracy is reported only for context: a model that always says
"not readmitted" already scores about 89% on this data.
"""
import numpy as np
import pandas as pd
from sklearn.calibration import calibration_curve
from sklearn.metrics import (average_precision_score, brier_score_loss, confusion_matrix,
                             roc_auc_score)


def classification_metrics(y_true, proba, threshold: float) -> dict:
    y_true = np.asarray(y_true)
    proba = np.asarray(proba)
    pred = (proba >= threshold).astype(int)
    tn, fp, fn, tp = confusion_matrix(y_true, pred, labels=[0, 1]).ravel()
    precision = tp / max(tp + fp, 1)
    recall = tp / max(tp + fn, 1)
    return {
        "roc_auc": roc_auc_score(y_true, proba),
        "pr_auc": average_precision_score(y_true, proba),
        "precision": precision,
        "recall": recall,
        "f1": 2 * precision * recall / max(precision + recall, 1e-12),
        "specificity": tn / max(tn + fp, 1),
        "fpr": fp / max(fp + tn, 1),
        "accuracy": (tp + tn) / len(y_true),
        "brier": brier_score_loss(y_true, proba),
        "threshold": threshold,
        "n_flagged": int(tp + fp),
        "share_flagged": (tp + fp) / len(y_true),
        "tp": int(tp), "fp": int(fp), "fn": int(fn), "tn": int(tn),
    }


def binary_metrics(y_true, pred) -> dict:
    """Metrics for hard 0/1 predictions (used for ThresholdOptimizer, which has no scores)."""
    y_true = np.asarray(y_true)
    pred = np.asarray(pred).astype(int)
    tn, fp, fn, tp = confusion_matrix(y_true, pred, labels=[0, 1]).ravel()
    precision = tp / max(tp + fp, 1)
    recall = tp / max(tp + fn, 1)
    return {
        "precision": precision, "recall": recall,
        "f1": 2 * precision * recall / max(precision + recall, 1e-12),
        "fpr": fp / max(fp + tn, 1), "specificity": tn / max(tn + fp, 1),
        "n_flagged": int(tp + fp), "share_flagged": (tp + fp) / len(y_true),
        "tp": int(tp), "fp": int(fp), "fn": int(fn), "tn": int(tn),
    }


def calibration_table(y_true, proba, n_bins: int = 10) -> pd.DataFrame:
    """Observed vs predicted readmission rate in quantile bins (calibration curve)."""
    frac_pos, mean_pred = calibration_curve(y_true, proba, n_bins=n_bins, strategy="quantile")
    return pd.DataFrame({"mean_predicted": mean_pred, "observed_rate": frac_pos,
                         "abs_gap": np.abs(frac_pos - mean_pred)})
