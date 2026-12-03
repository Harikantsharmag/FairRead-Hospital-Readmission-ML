"""Bias mitigation and what it costs (SPEC-4, SPEC-5).

Owner: Aastha Mistry

Mitigation 1 - Reweighing (Kamiran & Calders, 2012), pre-processing
    Each training row gets weight  w = P(A=a) * P(Y=y) / P(A=a, Y=y),
    so that the sensitive attribute A and the label Y look independent in the
    weighted training data. The model is retrained with these weights.
    Needs the sensitive attribute only during TRAINING.

Mitigation 2 - ThresholdOptimizer (Hardt et al., 2016), post-processing
    Chooses a separate decision threshold for each group so that recall
    (true-positive rate) is equal across groups ("equal opportunity").
    CAVEAT: it needs the patient's race at PREDICTION time and treats groups
    differently on purpose (a disparate-treatment concern) - discussed in the report.
    It is fitted on out-of-fold predictions of the dev set, never on the test set.

Mitigation 2b - Group-specific thresholds at the target recall (same idea as Hardt et al.)
    ThresholdOptimizer maximises balanced accuracy, which can move overall recall
    away from our 0.60 target. This variant picks, for EACH group, the highest
    threshold that reaches recall 0.60 on the dev out-of-fold predictions, so
    every group gets (about) the same recall as the target. Same caveat: it needs
    the sensitive attribute at prediction time.

Cost: change in overall recall, precision, false-positive rate and number of
patients flagged, relative to the unmitigated model (SPEC-5 target <= 5%).
"""
import logging

import numpy as np
import pandas as pd
from fairlearn.postprocessing import ThresholdOptimizer
from sklearn.base import BaseEstimator, ClassifierMixin

from src.evaluation.metrics import binary_metrics

log = logging.getLogger("pipeline")


def reweighing_weights(y, a) -> np.ndarray:
    """Kamiran & Calders weights for every row."""
    y = np.asarray(y)
    a = np.asarray(a)
    n = len(y)
    w = np.ones(n)
    for av in np.unique(a):
        for yv in (0, 1):
            m = (a == av) & (y == yv)
            if m.sum() == 0:
                continue
            w[m] = ((a == av).mean() * (y == yv).mean()) / (m.sum() / n)
    return w


class ProbabilityPassThrough(BaseEstimator, ClassifierMixin):
    """'Model' whose input is already a probability. Lets ThresholdOptimizer work on
    out-of-fold probabilities instead of re-predicting the training data."""

    def fit(self, X, y=None):
        self.classes_ = np.array([0, 1])
        self.fitted_ = True
        return self

    def predict_proba(self, X):
        p = np.asarray(X, dtype=float).reshape(-1)
        return np.column_stack([1 - p, p])

    def predict(self, X):
        return (self.predict_proba(X)[:, 1] >= 0.5).astype(int)


def fit_threshold_optimizer(oof_proba, y_dev, a_dev, seed: int) -> ThresholdOptimizer:
    est = ProbabilityPassThrough().fit(None)
    to = ThresholdOptimizer(estimator=est, constraints="true_positive_rate_parity",
                            objective="balanced_accuracy_score", prefit=True,
                            predict_method="predict_proba")
    to.fit(pd.DataFrame({"p": oof_proba}), y_dev, sensitive_features=a_dev)
    return to


def predict_threshold_optimizer(to, proba, a, seed: int) -> np.ndarray:
    return np.asarray(to.predict(pd.DataFrame({"p": proba}), sensitive_features=a, random_state=seed)).astype(int)


def fit_group_thresholds(oof_proba, y_dev, a_dev, target_recall: float, fallback: float) -> dict:
    """Per-group threshold reaching the target recall on dev OOF predictions."""
    from src.models.threshold import select_threshold
    th = {}
    for g in np.unique(a_dev):
        m = a_dev == g
        th[g] = select_threshold(y_dev[m], oof_proba[m], target_recall) if y_dev[m].sum() >= 20 else fallback
    th["__default__"] = fallback
    return th


def predict_group_thresholds(th: dict, proba, a) -> np.ndarray:
    t = np.array([th.get(g, th["__default__"]) for g in a])
    return (np.asarray(proba) >= t).astype(int)


def eo_gaps(y, pred, sens: pd.DataFrame) -> dict:
    out = {}
    y = np.asarray(y)
    for attr in sens.columns:
        rec = [pred[(sens[attr].values == g) & (y == 1)].mean()
               for g in sens[attr].unique() if ((sens[attr].values == g) & (y == 1)).sum() > 0]
        out[f"eo_gap_{attr}"] = max(rec) - min(rec)
    return out


def cost_table(y, predictions: dict, sens: pd.DataFrame, max_change: float, max_gap: float) -> pd.DataFrame:
    """One row per method: overall metrics, gaps, relative change vs 'No mitigation', spec checks."""
    rows = []
    for method, pred in predictions.items():
        m = binary_metrics(y, pred)
        rows.append({"method": method, **{k: m[k] for k in ("recall", "precision", "fpr", "n_flagged", "share_flagged")},
                     **eo_gaps(y, np.asarray(pred), sens)})
    t = pd.DataFrame(rows)
    base = t.iloc[0]
    for col in ("recall", "precision", "fpr", "n_flagged"):
        t[f"rel_change_{col}"] = (t[col] - base[col]) / base[col]
    t["spec5_cost_ok"] = (t[[f"rel_change_{c}" for c in ("recall", "precision", "n_flagged")]].abs() <= max_change).all(axis=1)
    gap_cols = [c for c in t.columns if c.startswith("eo_gap_")]
    t["spec4_all_gaps_ok"] = (t[gap_cols] <= max_gap).all(axis=1)
    log.info("Mitigation |\n%s", t[["method", "recall", "precision", "n_flagged"] + gap_cols].round(4).to_string(index=False))
    return t
