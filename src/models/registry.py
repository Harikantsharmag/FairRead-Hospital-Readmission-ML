"""Build a complete model pipeline: preprocessing + (optional resampling) + classifier.

Owner: Harikant Sharma

Putting the preprocessor INSIDE the pipeline means the scaler and one-hot
encoder are fitted on the training fold only, then applied to the validation
fold / test set. This prevents information from the test data leaking in.
"""
from imblearn.over_sampling import SMOTENC, RandomOverSampler
from imblearn.pipeline import Pipeline as ImbPipeline
from sklearn.pipeline import Pipeline

from src.features.build_features import build_preprocessor
from src.models.baseline import make_logistic_regression
from src.models.optional_models import make_lightgbm, make_mlp
from src.models.random_forest import make_random_forest
from src.models.xgboost_model import make_xgboost

MODEL_LABELS = {
    "logistic_regression": "Logistic Regression (baseline)",
    "random_forest": "Random Forest",
    "xgboost": "XGBoost (proposed)",
    "lightgbm": "LightGBM (optional)",
    "mlp": "MLP neural network (optional)",
}


def make_classifier(name: str, params: dict, cfg: dict, imbalance: bool, pos_weight: float):
    seed = cfg["project"]["random_seed"]
    n_jobs = cfg["project"]["n_jobs"]
    if name == "logistic_regression":
        return make_logistic_regression(params, imbalance, seed)
    if name == "random_forest":
        return make_random_forest(params, imbalance, seed, n_jobs)
    if name == "xgboost":
        return make_xgboost(params, imbalance, seed, n_jobs, pos_weight)
    if name == "lightgbm":
        return make_lightgbm(params, imbalance, seed, n_jobs)
    if name == "mlp":
        return make_mlp(params, seed)
    raise ValueError(f"Unknown model: {name}")


def build_pipeline(name: str, params: dict, cfg: dict, num_cols: list, cat_cols: list,
                   pos_weight: float, imbalance: bool = True, smotenc: bool = False):
    """Return an unfitted pipeline.

    imbalance=True  -> class weights (or oversampling for the MLP)
    smotenc=True    -> SMOTE-NC inside the training fold instead of class weights
                       (comparison only; SMOTE-NC handles categorical features correctly,
                       unlike plain SMOTE on one-hot columns)
    """
    seed = cfg["project"]["random_seed"]
    pre = build_preprocessor(num_cols, cat_cols, cfg)
    if smotenc:
        clf = make_classifier(name, params, cfg, imbalance=False, pos_weight=1.0)
        smote = SMOTENC(categorical_features=cat_cols, sampling_strategy=0.5,
                        random_state=seed, k_neighbors=5)
        return ImbPipeline([("smote", smote), ("prep", pre), ("clf", clf)])
    if name == "mlp" and imbalance:
        clf = make_classifier(name, params, cfg, imbalance=False, pos_weight=1.0)
        return ImbPipeline([("prep", pre), ("oversample", RandomOverSampler(random_state=seed)), ("clf", clf)])
    clf = make_classifier(name, params, cfg, imbalance=imbalance, pos_weight=pos_weight)
    return Pipeline([("prep", pre), ("clf", clf)])


def supports_sample_weight(name: str) -> bool:
    return name in ("logistic_regression", "random_forest", "xgboost", "lightgbm")
