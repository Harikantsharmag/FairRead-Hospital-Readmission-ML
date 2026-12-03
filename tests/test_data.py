"""Cleaning and splitting checks."""
import numpy as np

from src.data.clean_data import clean
from src.data.split_data import make_splits


def test_cleaning_removes_expired_hospice_and_invalid_gender(raw, cfg):
    df, steps = clean(raw.replace({"?": np.nan}), cfg)
    assert not df["discharge_disposition_id"].astype(int).isin(cfg["data"]["exclude_discharge_ids"]).any()
    assert "Unknown/Invalid" not in set(df["gender"])
    assert steps["rows_remaining"].is_monotonic_decreasing


def test_target_is_binary_and_correct(raw, cfg):
    df, _ = clean(raw.replace({"?": np.nan}), cfg)
    assert set(df["target"].unique()) <= {0, 1}
    kept = raw[~raw.discharge_disposition_id.isin(cfg["data"]["exclude_discharge_ids"])
               & (raw.gender != "Unknown/Invalid")]
    assert df["target"].sum() == (kept["readmitted"] == "<30").sum()


def test_no_missing_values_after_cleaning(raw, cfg):
    df, _ = clean(raw.replace({"?": np.nan}), cfg)
    assert df.drop(columns=["age_years"]).isna().sum().sum() == 0


def test_no_patient_leakage(raw, cfg):
    """The most important test: no patient in both dev and test, or in train and val of a fold."""
    df, _ = clean(raw.replace({"?": np.nan}), cfg)
    sp = make_splits(df, cfg)
    pid = df["patient_nbr"].values
    assert set(pid[sp["dev_idx"]]).isdisjoint(pid[sp["test_idx"]])
    for tr, va in sp["folds"]:
        assert set(pid[tr]).isdisjoint(pid[va])
        assert set(tr) | set(va) <= set(sp["dev_idx"])


def test_test_size_about_20_percent(raw, cfg):
    df, _ = clean(raw.replace({"?": np.nan}), cfg)
    sp = make_splits(df, cfg)
    assert 0.15 < len(sp["test_idx"]) / len(df) < 0.25
