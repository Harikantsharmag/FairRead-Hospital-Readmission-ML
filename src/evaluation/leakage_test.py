"""Leakage-sensitivity experiment (separate; NOT used to choose any model).

Owner: Harikant Sharma

We train the proposed model twice on the dev set:
- with patient-grouped folds (correct, used everywhere else), and
- with random row-level folds (the same patient can be in train AND validation).
The difference in ROC-AUC shows how much repeated patients would inflate the
reported score if we had split by rows.
"""
import logging

import pandas as pd

from src.data.split_data import make_random_row_folds
from src.features.build_features import feature_lists
from src.models.train import cross_validate_oof

log = logging.getLogger("pipeline")


def run_leakage_test(df, splits, cfg, name, params, grouped_scores) -> pd.DataFrame:
    dev_idx = splits["dev_idx"]
    num, cat = feature_lists(cfg)
    folds = make_random_row_folds(len(dev_idx), cfg["split"]["n_folds"], cfg["project"]["random_seed"])
    folds = [(dev_idx[tr], dev_idx[va]) for tr, va in folds]
    row_scores, _ = cross_validate_oof(name, params, df, folds, dev_idx, cfg, num, cat)
    groups = df[cfg["data"]["patient_id_column"]].values
    shared = []
    for tr, va in folds:
        s = set(groups[tr])
        shared.append(sum(g in s for g in groups[va]) / len(va))
    table = pd.DataFrame([
        {"split": "Patient-grouped (correct)", "cv_roc_auc": grouped_scores.roc_auc.mean(),
         "cv_roc_auc_sd": grouped_scores.roc_auc.std(), "cv_pr_auc": grouped_scores.pr_auc.mean(),
         "val_rows_with_patient_in_train": 0.0},
        {"split": "Random row-level (leaky)", "cv_roc_auc": row_scores.roc_auc.mean(),
         "cv_roc_auc_sd": row_scores.roc_auc.std(), "cv_pr_auc": row_scores.pr_auc.mean(),
         "val_rows_with_patient_in_train": sum(shared) / len(shared)},
    ])
    table["roc_auc_inflation"] = table["cv_roc_auc"] - table["cv_roc_auc"].iloc[0]
    log.info("Leakage |\n%s", table.round(4).to_string(index=False))
    return table
