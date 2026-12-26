"""Feature engineering checks."""
import numpy as np

from src.data.clean_data import clean
from src.features.build_features import (
    add_engineered_features,
    build_preprocessor,
    feature_lists,
    icd9_group,
    original_feature_name,
)


def test_icd9_grouping_matches_strack_table2():
    cases = {"428": "Circulatory", "785": "Circulatory", "486": "Respiratory", "786.5": "Respiratory",
             "250.83": "Diabetes", "250": "Diabetes", "560": "Digestive", "787": "Digestive",
             "850": "Injury", "715": "Musculoskeletal", "599": "Genitourinary", "788": "Genitourinary",
             "174": "Neoplasms", "V57": "Other", "E878": "Other", "Missing": "Missing", "042": "Other",
             "v57": "Other", "XYZ": "Other", "inf": "Other", "": "Missing"}
    for code, group in cases.items():
        assert icd9_group(code) == group, code


def test_engineered_features(raw, cfg):
    df, _ = clean(raw.replace({"?": np.nan}), cfg)
    df = add_engineered_features(df, cfg)
    assert (df["service_utilization"] == df.number_outpatient + df.number_emergency + df.number_inpatient).all()
    assert df["n_med_changes"].between(0, 21).all()


def test_preprocessor_output_has_no_nans(raw, cfg):
    df, _ = clean(raw.replace({"?": np.nan}), cfg)
    df = add_engineered_features(df, cfg)
    num, cat = feature_lists(cfg)
    X = build_preprocessor(num, cat, cfg).fit_transform(df[num + cat])
    assert not np.isnan(X).any()


def test_demographics_can_be_removed(cfg):
    num, cat = feature_lists(cfg, use_demographics=False)
    assert not {"race", "gender", "age_years"} & set(num + cat)


def test_original_feature_name():
    assert original_feature_name("cat__race_Caucasian", ["race", "gender"]) == "race"
    assert original_feature_name("num__time_in_hospital", []) == "time_in_hospital"
    assert original_feature_name("cat__diag_1_group_Circulatory", ["diag_1_group", "diag_2_group"]) == "diag_1_group"
