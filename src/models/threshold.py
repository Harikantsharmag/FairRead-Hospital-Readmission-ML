"""Probability calibration and recall-targeted threshold selection (SPEC-2, SPEC-6).

Owner: Harikant Sharma

Calibration: a model's raw scores are not always honest probabilities
(class weights push them upwards). We fit a calibrator on OUT-OF-FOLD
predictions, so a calibrated "30% risk" means about 30% of such patients
are readmitted.

Threshold: instead of the default 0.5 we pick the HIGHEST cut-off that still
reaches the target recall (0.60) on out-of-fold data. Choosing the highest such
cut-off keeps precision (and the number of false alarms) as good as possible.
The test set is never used to choose the threshold.
"""
import numpy as np
import pandas as pd
from sklearn.isotonic import IsotonicRegression
from sklearn.linear_model import LogisticRegression

EPS = 1e-6


class Calibrator:
    """Maps raw model probabilities to calibrated probabilities."""

    def __init__(self, method: str = "isotonic"):
        self.method = method
        self.model = None

    def fit(self, raw_proba, y):
        raw_proba = np.asarray(raw_proba, dtype=float)
        if self.method == "isotonic":
            self.model = IsotonicRegression(y_min=0.0, y_max=1.0, out_of_bounds="clip")
            self.model.fit(raw_proba, y)
        elif self.method == "sigmoid":
            self.model = LogisticRegression()
            self.model.fit(_logit(raw_proba).reshape(-1, 1), y)
        else:
            raise ValueError(f"Unknown calibration method {self.method}")
        return self

    def transform(self, raw_proba):
        raw_proba = np.asarray(raw_proba, dtype=float)
        if self.method == "isotonic":
            return self.model.predict(raw_proba)
        return self.model.predict_proba(_logit(raw_proba).reshape(-1, 1))[:, 1]


class CalibratedModel:
    """A fitted pipeline + calibrator + decision threshold, saved as one object."""

    def __init__(self, pipeline, calibrator: Calibrator, threshold: float, num_cols, cat_cols, name: str):
        self.pipeline = pipeline
        self.calibrator = calibrator
        self.threshold = threshold
        self.num_cols = list(num_cols)
        self.cat_cols = list(cat_cols)
        self.name = name

    @property
    def feature_columns(self):
        return self.num_cols + self.cat_cols

    def raw_proba(self, X):
        return self.pipeline.predict_proba(X[self.feature_columns])[:, 1]

    def predict_proba(self, X):
        """Calibrated probability of readmission within 30 days."""
        return self.calibrator.transform(self.raw_proba(X))

    def predict(self, X):
        return (self.predict_proba(X) >= self.threshold).astype(int)


def _logit(p):
    p = np.clip(p, EPS, 1 - EPS)
    return np.log(p / (1 - p))


def select_threshold(y_true, proba, target_recall: float) -> float:
    """Highest threshold t such that recall(proba >= t) >= target_recall."""
    y_true = np.asarray(y_true)
    proba = np.asarray(proba)
    order = np.argsort(-proba, kind="mergesort")
    p_sorted = proba[order]
    tp_cum = np.cumsum(y_true[order])
    recall = tp_cum / max(y_true.sum(), 1)
    # only evaluate at the last position of each tied block (predictions >= t include all ties)
    last_of_block = np.r_[p_sorted[1:] != p_sorted[:-1], True]
    ok = (recall >= target_recall) & last_of_block
    if not ok.any():
        return float(p_sorted.min())
    first_ok = np.argmax(ok)
    return float(p_sorted[first_ok])


def threshold_table(y_true, proba, thresholds=None) -> pd.DataFrame:
    """Precision / recall / share flagged at a grid of thresholds (for the report)."""
    y_true = np.asarray(y_true)
    thresholds = np.round(np.arange(0.05, 0.96, 0.05), 2) if thresholds is None else thresholds
    rows = []
    for t in thresholds:
        pred = proba >= t
        tp = int((pred & (y_true == 1)).sum())
        fp = int((pred & (y_true == 0)).sum())
        fn = int((~pred & (y_true == 1)).sum())
        rows.append({
            "threshold": t,
            "recall": tp / max(tp + fn, 1),
            "precision": tp / (tp + fp) if tp + fp > 0 else np.nan,   # undefined when nobody is flagged
            "share_flagged": pred.mean(),
        })
    return pd.DataFrame(rows)
