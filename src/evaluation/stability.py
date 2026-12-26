"""How much do the fairness results move when only the training seed changes?

Owner: Harikant Sharma

The smallest race groups have only 37 to 45 readmitted patients in the test set,
so a few patients crossing the cut-off change a group's recall by several points.
One run is therefore not enough to report a race gap. This stage trains the
proposed model again with several seeds (same data, split and settings) and
records the gap before and after each threshold method.
"""
import copy
import logging

import pandas as pd

from src.data.clean_data import sensitive_frame
from src.evaluation.metrics import classification_metrics
from src.fairness.mitigation import (
    eo_gaps,
    fit_group_thresholds,
    fit_threshold_optimizer,
    predict_group_thresholds,
    predict_threshold_optimizer,
)
from src.features.build_features import feature_lists
from src.models.train import run_model

log = logging.getLogger("pipeline")


def run_stability(df, splits, cfg, best_params) -> pd.DataFrame:
    """One row per training seed and method."""
    name = cfg["models"]["proposed"]
    attr = cfg["fairness"]["mitigation_attribute"]
    target = cfg["threshold"]["target_recall"]
    dev, test = splits["dev_idx"], splits["test_idx"]
    y = df["target"].values
    sens_dev, sens_test = sensitive_frame(df.iloc[dev]), sensitive_frame(df.iloc[test])
    a_dev, a_test = sens_dev[attr].values, sens_test[attr].values
    num, cat = feature_lists(cfg)
    rows = []
    for seed in cfg["stability"]["seeds"]:
        c = copy.deepcopy(cfg)
        c["project"]["random_seed"] = seed
        r = run_model(name, best_params[name], df, splits, c, num, cat)
        thresholds = fit_group_thresholds(r.oof_cal, y[dev], a_dev, target, r.threshold)
        optimizer = fit_threshold_optimizer(r.oof_cal, y[dev], a_dev, seed)
        predictions = {
            "No mitigation": (r.test_proba >= r.threshold).astype(int),
            "ThresholdOptimizer": predict_threshold_optimizer(optimizer, r.test_proba, a_test, seed),
            "Group thresholds": predict_group_thresholds(thresholds, r.test_proba, a_test),
        }
        auc = classification_metrics(y[test], r.test_proba, r.threshold)["roc_auc"]
        for method, pred in predictions.items():
            rows.append({"seed": seed, "method": method, "test_roc_auc": auc,
                         "recall": pred[y[test] == 1].mean(), "share_flagged": pred.mean(),
                         **eo_gaps(y[test], pred, sens_test)})
        log.info("Stability | seed %s done", seed)
    table = pd.DataFrame(rows)
    log.info("Stability |\n%s", table.groupby("method", sort=False)["eo_gap_race"]
             .agg(["min", "median", "max"]).round(3).to_string())
    return table
