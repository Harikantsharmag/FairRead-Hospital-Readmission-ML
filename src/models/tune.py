"""Hyperparameter tuning with Optuna, inside the dev set only.

Owner: Harikant Sharma

For each trial Optuna proposes settings; we score them with patient-grouped
cross-validation (3 folds by default, to save time) and return the mean
ROC-AUC. Optuna's TPE sampler learns which regions of the search space work
and tries better settings each time. The test set is never touched.
"""
import logging
import time

import numpy as np
import optuna
import pandas as pd
from sklearn.base import clone
from sklearn.metrics import roc_auc_score

from src.data.split_data import make_cv_folds
from src.models.registry import build_pipeline
from src.models.train import positive_weight

log = logging.getLogger("pipeline")
optuna.logging.set_verbosity(optuna.logging.WARNING)


def search_space(trial, name: str) -> dict:
    if name == "logistic_regression":
        return {"C": trial.suggest_float("C", 1e-3, 10.0, log=True)}
    if name == "random_forest":
        return {
            "n_estimators": trial.suggest_int("n_estimators", 150, 400, step=50),
            "max_depth": trial.suggest_int("max_depth", 6, 20),
            "min_samples_leaf": trial.suggest_int("min_samples_leaf", 5, 60),
            "max_features": trial.suggest_categorical("max_features", ["sqrt", 0.2, 0.35]),
        }
    if name == "xgboost":
        return {
            "n_estimators": trial.suggest_int("n_estimators", 150, 800, step=50),
            "learning_rate": trial.suggest_float("learning_rate", 0.01, 0.2, log=True),
            "max_depth": trial.suggest_int("max_depth", 3, 8),
            "subsample": trial.suggest_float("subsample", 0.6, 1.0),
            "colsample_bytree": trial.suggest_float("colsample_bytree", 0.3, 1.0),
            "min_child_weight": trial.suggest_float("min_child_weight", 1, 20, log=True),
            "reg_lambda": trial.suggest_float("reg_lambda", 0.1, 10, log=True),
        }
    if name == "lightgbm":
        return {
            "n_estimators": trial.suggest_int("n_estimators", 150, 800, step=50),
            "learning_rate": trial.suggest_float("learning_rate", 0.01, 0.2, log=True),
            "num_leaves": trial.suggest_int("num_leaves", 15, 127),
            "min_child_samples": trial.suggest_int("min_child_samples", 20, 200),
            "subsample": trial.suggest_float("subsample", 0.6, 1.0),
            "subsample_freq": 1,
            "colsample_bytree": trial.suggest_float("colsample_bytree", 0.3, 1.0),
        }
    if name == "mlp":
        return {
            "hidden_layer_sizes": trial.suggest_categorical("hidden_layer_sizes", ["64", "64-32", "128-64"]),
            "alpha": trial.suggest_float("alpha", 1e-5, 1e-2, log=True),
            "learning_rate_init": trial.suggest_float("learning_rate_init", 1e-4, 1e-2, log=True),
            "max_iter": 60,
        }
    raise ValueError(name)


def _fix(params: dict) -> dict:
    p = dict(params)
    if isinstance(p.get("hidden_layer_sizes"), str):
        p["hidden_layer_sizes"] = [int(x) for x in p["hidden_layer_sizes"].split("-")]
    return p


def tune_model(name, df, splits, cfg, num_cols, cat_cols, default_params: dict) -> tuple[dict, pd.DataFrame]:
    """Return (best params, table of all trials)."""
    tcfg = cfg["tuning"]
    n_trials = tcfg["n_trials"].get(name, 10)
    seed = cfg["project"]["random_seed"]
    dev_idx = splits["dev_idx"]
    y = df["target"].values
    groups = df[cfg["data"]["patient_id_column"]].values
    inner = make_cv_folds(y[dev_idx], groups[dev_idx], tcfg["cv_folds"], 1, seed)
    folds = [(dev_idx[tr], dev_idx[va]) for tr, va in inner]
    cols = num_cols + cat_cols
    pos_w = positive_weight(y[dev_idx])

    def objective(trial):
        params = {**default_params, **_fix(search_space(trial, name))}
        pipe0 = build_pipeline(name, params, cfg, num_cols, cat_cols, pos_w)
        aucs = []
        for tr, va in folds:
            pipe = clone(pipe0).fit(df.iloc[tr][cols], y[tr])
            aucs.append(roc_auc_score(y[va], pipe.predict_proba(df.iloc[va][cols])[:, 1]))
        return float(np.mean(aucs))

    t0 = time.time()
    study = optuna.create_study(direction="maximize", sampler=optuna.samplers.TPESampler(seed=seed))
    # trial 0 = the default settings, so tuning can never do worse than the defaults
    study.enqueue_trial({k: v for k, v in default_params.items()
                         if k in _space_keys(name)} | _default_extras(name, default_params))
    study.optimize(objective, n_trials=n_trials, timeout=tcfg["timeout_minutes"] * 60)
    best = {**default_params, **_fix(study.best_params)}
    log.info("Tuning | %-20s best CV ROC-AUC %.4f after %d trials (%.0fs) -> %s",
             name, study.best_value, len(study.trials), time.time() - t0, best)
    return best, study.trials_dataframe()


def _space_keys(name) -> list:
    """Names of the settings that search_space() tunes for this model."""
    class Recorder:  # records parameter names without sampling
        def __init__(self):
            self.keys = []

        def _record(self, key, value):
            self.keys.append(key)
            return value

        def suggest_float(self, key, *args, **kwargs):
            return self._record(key, 0.5)

        def suggest_int(self, key, *args, **kwargs):
            return self._record(key, 1)

        def suggest_categorical(self, key, choices):
            return self._record(key, choices[0])

    recorder = Recorder()
    search_space(recorder, name)
    return recorder.keys


def _default_extras(name, default_params):
    if name == "mlp" and "hidden_layer_sizes" in default_params:
        return {"hidden_layer_sizes": "-".join(str(x) for x in default_params["hidden_layer_sizes"])}
    return {}
