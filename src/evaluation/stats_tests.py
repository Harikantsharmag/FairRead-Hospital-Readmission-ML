"""Statistical tests: is a model REALLY better than the baseline, or just lucky?

Owner: Harikant Sharma

1. Corrected resampled paired t-test (Nadeau & Bengio, 2003)
   The ordinary paired t-test on CV folds is too optimistic because the
   training sets of different folds overlap. Nadeau & Bengio inflate the
   variance by (1/J + n_test/n_train), where J is the number of folds.

2. DeLong test (DeLong et al., 1988)
   Compares two ROC-AUCs measured on the SAME test patients, accounting for
   the correlation between the two models' predictions. Implemented with the
   fast algorithm of Sun & Xu (2014).

3. Holm correction
   We compare several models with the baseline, so the chance of at least one
   false "significant" result grows. Holm's step-down method adjusts the
   p-values to control this (family-wise error rate).
"""
import numpy as np
from scipy import stats
from statsmodels.stats.multitest import multipletests


def corrected_resampled_ttest(scores_a, scores_b, n_train: int, n_test: int) -> dict:
    """Paired, corrected t-test on per-fold scores (a - b). Two-sided."""
    d = np.asarray(scores_a, dtype=float) - np.asarray(scores_b, dtype=float)
    J = len(d)
    mean = d.mean()
    var = d.var(ddof=1)
    if var == 0:
        return {"mean_diff": mean, "t": np.inf if mean else 0.0, "p_value": 0.0 if mean else 1.0, "df": J - 1}
    t = mean / np.sqrt((1.0 / J + n_test / n_train) * var)
    p = 2 * stats.t.sf(abs(t), df=J - 1)
    return {"mean_diff": mean, "t": t, "p_value": p, "df": J - 1}


def _fast_delong(preds_sorted, m: int):
    """preds_sorted: (k, n) array, positives in the first m columns."""
    n = preds_sorted.shape[1] - m
    k = preds_sorted.shape[0]
    tx = np.empty((k, m))
    ty = np.empty((k, n))
    tz = np.empty((k, m + n))
    for r in range(k):
        tx[r] = stats.rankdata(preds_sorted[r, :m])
        ty[r] = stats.rankdata(preds_sorted[r, m:])
        tz[r] = stats.rankdata(preds_sorted[r])
    aucs = tz[:, :m].sum(axis=1) / m / n - (m + 1.0) / (2.0 * n)
    v01 = (tz[:, :m] - tx) / n
    v10 = 1.0 - (tz[:, m:] - ty) / m
    sx = np.atleast_2d(np.cov(v01))
    sy = np.atleast_2d(np.cov(v10))
    return aucs, sx / m + sy / n


def delong_test(y_true, proba_a, proba_b) -> dict:
    """Two-sided DeLong test for ROC-AUC(a) vs ROC-AUC(b) on the same cases."""
    y_true = np.asarray(y_true)
    order = np.r_[np.where(y_true == 1)[0], np.where(y_true == 0)[0]]
    m = int((y_true == 1).sum())
    preds = np.vstack([np.asarray(proba_a)[order], np.asarray(proba_b)[order]])
    aucs, cov = _fast_delong(preds, m)
    diff = aucs[0] - aucs[1]
    var = cov[0, 0] + cov[1, 1] - 2 * cov[0, 1]
    if var <= 0:
        return {"auc_a": aucs[0], "auc_b": aucs[1], "diff": diff, "z": 0.0, "p_value": 1.0}
    z = diff / np.sqrt(var)
    return {"auc_a": aucs[0], "auc_b": aucs[1], "diff": diff, "z": z, "p_value": 2 * stats.norm.sf(abs(z))}


def holm_adjust(p_values, alpha: float = 0.05):
    """Return (reject flags, Holm-adjusted p-values)."""
    reject, p_adj, _, _ = multipletests(np.asarray(p_values, dtype=float), alpha=alpha, method="holm")
    return reject, p_adj
