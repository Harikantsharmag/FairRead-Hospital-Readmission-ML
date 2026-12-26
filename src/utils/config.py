"""Load project settings from configs/config.yaml.

Every module reads its settings from the dictionary returned here, so the
whole project is controlled from one file (SPEC-7: reproducibility).
"""
import copy
import os

import yaml


def load_config(path: str = "configs/config.yaml", quick: bool = False) -> dict:
    """Read the YAML config. If quick=True, apply the fast 'quick' overrides."""
    with open(path, encoding="utf-8") as f:
        cfg = yaml.safe_load(f)
    if quick:
        cfg = apply_quick_mode(cfg)
    for key in ("interim", "processed", "models", "metrics", "figures", "logs"):
        os.makedirs(cfg["paths"][key], exist_ok=True)
    return cfg


def apply_quick_mode(cfg: dict) -> dict:
    """Return a copy of the config with smaller settings for a fast check run."""
    cfg = copy.deepcopy(cfg)
    q = cfg["quick"]
    cfg["tuning"]["n_trials"] = {m: q["tuning_trials"] for m in cfg["tuning"]["n_trials"]}
    cfg["default_params"]["random_forest"]["n_estimators"] = q["rf_estimators"]
    cfg["default_params"]["xgboost"]["n_estimators"] = q["xgb_estimators"]
    cfg["fairness"]["bootstrap_iterations"] = q["bootstrap_iterations"]
    cfg["models"]["run_smotenc_comparison"] = q["run_smotenc_comparison"]
    cfg["project"]["quick"] = True
    # keep check runs away from the full results
    for key in ("metrics", "figures"):
        cfg["paths"][key] = cfg["paths"][key].replace("results/", "results/quick/", 1)
    cfg["paths"]["models"] = os.path.join(cfg["paths"]["models"], "quick/")
    return cfg
