"""Patient-grouped splitting: no patient may appear in both train and test.

Owner: Aastha Mistry

Why: 71,518 patients make 101,766 visits, so many patients appear more than
once. If one visit is in training and another visit of the same patient is in
testing, the model has effectively "seen" that patient and the test score is
too optimistic (data leakage).

What this module produces
- test_idx:  row positions of the held-out test set (about 20% of PATIENTS)
- dev_idx:   row positions of the development set (the other 80%)
- folds:     list of (train_idx, val_idx) pairs INSIDE the dev set,
             stratified by target and grouped by patient.
All indices are positions in the cleaned dataframe, and are saved so every
model and every experiment uses exactly the same split.
"""
import logging

import numpy as np
from sklearn.model_selection import KFold, StratifiedGroupKFold

log = logging.getLogger("pipeline")


def make_splits(df, cfg: dict) -> dict:
    scfg = cfg["split"]
    seed = cfg["project"]["random_seed"]
    y = df["target"].values
    groups = df[cfg["data"]["patient_id_column"]].values

    # 1) Test hold-out: one of k grouped folds, where k = round(1 / test_size)
    k = int(round(1 / scfg["test_size"]))
    outer = StratifiedGroupKFold(n_splits=k, shuffle=True, random_state=seed)
    dev_idx, test_idx = next(outer.split(np.zeros(len(y)), y, groups))

    # 2) CV folds inside the dev set (positions are converted back to full-data positions)
    folds = make_cv_folds(y[dev_idx], groups[dev_idx], scfg["n_folds"], scfg["n_repeats"], seed)
    folds = [(dev_idx[tr], dev_idx[va]) for tr, va in folds]

    check_no_overlap(groups, dev_idx, test_idx)
    log.info("Split | dev rows=%d test rows=%d | dev patients=%d test patients=%d",
             len(dev_idx), len(test_idx), len(set(groups[dev_idx])), len(set(groups[test_idx])))
    log.info("Split | positive rate dev=%.4f test=%.4f", y[dev_idx].mean(), y[test_idx].mean())
    return {"dev_idx": dev_idx, "test_idx": test_idx, "folds": folds}


def make_cv_folds(y, groups, n_folds: int, n_repeats: int, seed: int) -> list:
    """Stratified, patient-grouped K-fold, optionally repeated with new shuffles."""
    folds = []
    for r in range(n_repeats):
        cv = StratifiedGroupKFold(n_splits=n_folds, shuffle=True, random_state=seed + r)
        folds.extend(cv.split(np.zeros(len(y)), y, groups))
    return folds


def make_random_row_folds(n_rows: int, n_folds: int, seed: int) -> list:
    """Plain row-level K-fold (IGNORES patients). Used ONLY in the leakage experiment."""
    cv = KFold(n_splits=n_folds, shuffle=True, random_state=seed)
    return list(cv.split(np.zeros(n_rows)))


def check_no_overlap(groups, idx_a, idx_b) -> None:
    overlap = set(groups[idx_a]) & set(groups[idx_b])
    if overlap:
        raise ValueError(f"Data leakage: {len(overlap)} patients appear in both sets.")
