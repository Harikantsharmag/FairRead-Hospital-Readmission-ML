"""Statistical tests, threshold selection and fairness helpers."""
import numpy as np
import pandas as pd
from sklearn.metrics import roc_auc_score

from src.evaluation.stats_tests import corrected_resampled_ttest, delong_test, holm_adjust
from src.fairness.mitigation import eo_gaps, fit_group_thresholds, predict_group_thresholds, reweighing_weights
from src.models.threshold import select_threshold


def test_delong_matches_sklearn_auc_and_identical_models():
    rng = np.random.default_rng(1)
    y = rng.integers(0, 2, 1500)
    a, b = y + rng.normal(0, 1.2, 1500), y + rng.normal(0, 2.0, 1500)
    r = delong_test(y, a, b)
    assert abs(r["auc_a"] - roc_auc_score(y, a)) < 1e-9
    assert abs(r["auc_b"] - roc_auc_score(y, b)) < 1e-9
    assert r["p_value"] < 0.05
    assert delong_test(y, a, a)["p_value"] == 1.0


def test_corrected_ttest_is_more_conservative_than_plain():
    from scipy import stats
    a = np.array([.70, .71, .69, .72, .70])
    b = np.array([.69, .70, .69, .70, .69])
    corrected = corrected_resampled_ttest(a, b, n_train=60000, n_test=15000)["p_value"]
    plain = stats.ttest_rel(a, b).pvalue
    assert corrected > plain


def test_holm():
    reject, p = holm_adjust([0.01, 0.04, 0.03])
    assert np.allclose(p, [0.03, 0.06, 0.06])
    assert list(reject) == [True, False, False]


def test_threshold_reaches_target_recall():
    rng = np.random.default_rng(2)
    y = rng.integers(0, 2, 3000)
    p = np.clip(0.3 * y + rng.random(3000) * 0.7, 0, 1)
    t = select_threshold(y, p, 0.6)
    assert ((p >= t) & (y == 1)).sum() / y.sum() >= 0.6
    # the next higher threshold must miss the target (we chose the HIGHEST valid one)
    higher = np.unique(p[p > t])
    if len(higher):
        assert ((p >= higher[0]) & (y == 1)).sum() / y.sum() < 0.6


def test_reweighing_makes_attribute_and_label_independent():
    rng = np.random.default_rng(3)
    a = rng.choice(["A", "B"], 5000, p=[.8, .2])
    y = (rng.random(5000) < np.where(a == "A", 0.1, 0.3)).astype(int)
    w = reweighing_weights(y, a)
    rate_a = np.average(y[a == "A"], weights=w[a == "A"])
    rate_b = np.average(y[a == "B"], weights=w[a == "B"])
    assert abs(rate_a - rate_b) < 1e-9


def test_group_thresholds_give_every_group_the_target_recall():
    rng = np.random.default_rng(4)
    a = rng.choice(["A", "B"], 6000, p=[.8, .2])
    y = (rng.random(6000) < 0.3).astype(int)
    p = np.clip(0.3 * y + rng.random(6000) * 0.6 - 0.15 * (a == "B"), 0, 1)   # group B is scored lower
    sens = pd.DataFrame({"race": a})
    before = eo_gaps(y, (p >= select_threshold(y, p, 0.6)).astype(int), sens)["eo_gap_race"]
    th = fit_group_thresholds(p, y, a, 0.6, fallback=0.5)
    after = eo_gaps(y, predict_group_thresholds(th, p, a), sens)["eo_gap_race"]
    assert before > 0.1
    assert after < 0.02
