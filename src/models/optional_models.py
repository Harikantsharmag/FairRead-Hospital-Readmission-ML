"""Optional models (run only if models.run_optional is true): MLP and LightGBM.

Owner: Harikant Sharma

- MLP (Modules 8-9): a small neural network. scikit-learn's MLP has no class
  weights, so imbalance is handled by random oversampling of the minority
  class inside each training fold (see src/models/registry.py).
- LightGBM: another gradient-boosting library, usually faster than XGBoost.
"""
from lightgbm import LGBMClassifier
from sklearn.neural_network import MLPClassifier


def make_mlp(params: dict, seed: int):
    return MLPClassifier(
        hidden_layer_sizes=tuple(params.get("hidden_layer_sizes", (64, 32))),
        alpha=params.get("alpha", 1e-3),
        learning_rate_init=params.get("learning_rate_init", 1e-3),
        max_iter=int(params.get("max_iter", 60)),
        early_stopping=True,
        random_state=seed,
    )


def make_lightgbm(params: dict, imbalance: bool, seed: int, n_jobs: int):
    return LGBMClassifier(
        n_estimators=int(params.get("n_estimators", 400)),
        learning_rate=params.get("learning_rate", 0.05),
        num_leaves=int(params.get("num_leaves", 31)),
        min_child_samples=int(params.get("min_child_samples", 50)),
        subsample=params.get("subsample", 0.8),
        subsample_freq=int(params.get("subsample_freq", 1)),
        colsample_bytree=params.get("colsample_bytree", 0.6),
        class_weight="balanced" if imbalance else None,
        n_jobs=n_jobs,
        random_state=seed,
        verbose=-1,
    )
