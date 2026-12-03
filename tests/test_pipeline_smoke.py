"""End-to-end smoke test on synthetic data: clean -> split -> features -> train -> predict."""
import numpy as np

from src.data.clean_data import clean
from src.data.split_data import make_splits
from src.features.build_features import add_engineered_features, feature_lists
from src.models.train import run_model


def test_logistic_regression_end_to_end(raw, cfg):
    df, _ = clean(raw.replace({"?": np.nan}), cfg)
    sp = make_splits(df, cfg)
    df = add_engineered_features(df, cfg)
    num, cat = feature_lists(cfg)
    r = run_model("logistic_regression", {"C": 0.1}, df, sp, cfg, num, cat)
    assert r.test_proba.shape == (len(sp["test_idx"]),)
    assert ((r.test_proba >= 0) & (r.test_proba <= 1)).all()
    assert len(r.fold_scores) == cfg["split"]["n_folds"]
    assert 0 <= r.threshold <= 1
