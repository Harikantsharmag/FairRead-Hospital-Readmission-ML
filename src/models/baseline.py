"""Baseline model: class-weighted Logistic Regression.

Owner: Harikant Sharma

Why this baseline: it is simple, interpretable, and the standard model in
clinical risk scores, so it sets a fair bar for the advanced models to beat.
class_weight='balanced' makes each readmitted patient count about 8x more,
because only ~11% of visits are readmissions.
"""
from sklearn.linear_model import LogisticRegression


def make_logistic_regression(params: dict, imbalance: bool, seed: int):
    return LogisticRegression(
        C=params.get("C", 0.1),
        class_weight="balanced" if imbalance else None,
        max_iter=3000,
        solver="lbfgs",
        random_state=seed,
    )
