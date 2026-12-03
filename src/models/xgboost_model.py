"""Proposed model: XGBoost (gradient boosting ensemble, Module 5).

Owner: Harikant Sharma

Trees are added one at a time; each new tree focuses on the errors of the
previous ones. scale_pos_weight = (#negatives / #positives) makes the rare
readmitted class count more (class weighting, our primary imbalance method).
"""
from xgboost import XGBClassifier


def make_xgboost(params: dict, imbalance: bool, seed: int, n_jobs: int, pos_weight: float):
    return XGBClassifier(
        n_estimators=int(params.get("n_estimators", 400)),
        learning_rate=params.get("learning_rate", 0.05),
        max_depth=int(params.get("max_depth", 5)),
        subsample=params.get("subsample", 0.8),
        colsample_bytree=params.get("colsample_bytree", 0.6),
        min_child_weight=params.get("min_child_weight", 5),
        reg_lambda=params.get("reg_lambda", 1.0),
        scale_pos_weight=pos_weight if imbalance else 1.0,
        tree_method="hist",
        eval_metric="logloss",
        n_jobs=n_jobs,
        random_state=seed,
        verbosity=0,
    )
