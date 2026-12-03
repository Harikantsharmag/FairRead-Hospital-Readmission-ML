"""Comparison model: Random Forest (bagging ensemble, Module 5).

Owner: Harikant Sharma

Many decision trees, each trained on a bootstrap sample with a random subset
of features at each split; the forest averages their votes.
class_weight='balanced_subsample' re-balances classes inside each bootstrap sample.
"""
from sklearn.ensemble import RandomForestClassifier


def make_random_forest(params: dict, imbalance: bool, seed: int, n_jobs: int):
    return RandomForestClassifier(
        n_estimators=int(params.get("n_estimators", 300)),
        max_depth=params.get("max_depth", 14),
        min_samples_leaf=int(params.get("min_samples_leaf", 20)),
        max_features=params.get("max_features", "sqrt"),
        class_weight="balanced_subsample" if imbalance else None,
        n_jobs=n_jobs,
        random_state=seed,
    )
