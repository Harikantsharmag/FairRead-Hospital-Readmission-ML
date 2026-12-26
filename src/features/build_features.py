"""Feature engineering and encoding.

Owner: Aastha Mistry

Engineered features (row-by-row, so they cannot leak information between rows):
- diag_1_group, diag_2_group, diag_3_group: ICD-9 codes mapped to 9 clinical
  groups, exactly as in Strack et al. (2014), Table 2.
- service_utilization: outpatient + emergency + inpatient visits in the prior year.
- n_med_changes: number of diabetes medications changed (Up or Down).
- n_meds_used: number of diabetes medications prescribed (not 'No').
- specialty_grouped: top medical specialties, rest grouped as 'Other'.

Encoding (fitted on TRAINING data only, inside a scikit-learn Pipeline):
- numeric -> standardised (helps Logistic Regression and the MLP; harmless for trees)
- categorical -> one-hot, with rare categories grouped as 'infrequent'
"""
import math

import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.preprocessing import OneHotEncoder, StandardScaler

MEDICATIONS = [
    "metformin", "repaglinide", "nateglinide", "chlorpropamide", "glimepiride", "acetohexamide",
    "glipizide", "glyburide", "tolbutamide", "pioglitazone", "rosiglitazone", "acarbose", "miglitol",
    "troglitazone", "tolazamide", "insulin", "glyburide-metformin", "glipizide-metformin",
    "glimepiride-pioglitazone", "metformin-rosiglitazone", "metformin-pioglitazone",
]

BASE_NUMERIC = [
    "time_in_hospital", "num_lab_procedures", "num_procedures", "num_medications",
    "number_outpatient", "number_emergency", "number_inpatient", "number_diagnoses",
]
BASE_CATEGORICAL = [
    "admission_type_id", "discharge_disposition_id", "admission_source_id", "payer_code",
    "max_glu_serum", "A1Cresult", "change", "diabetesMed",
]
DEMOGRAPHIC_CATEGORICAL = ["race", "gender"]
DEMOGRAPHIC_NUMERIC = ["age_years"]
ENGINEERED_NUMERIC = ["service_utilization", "n_med_changes", "n_meds_used"]
ENGINEERED_CATEGORICAL = ["diag_1_group", "diag_2_group", "diag_3_group", "specialty_grouped"]
RAW_DIAG = ["diag_1", "diag_2", "diag_3"]


# ----------------------------------------------------------------- ICD-9 grouping
def icd9_group(code) -> str:
    """Map one ICD-9 code to a clinical group (Strack et al., 2014, Table 2)."""
    if code is None or (isinstance(code, float) and np.isnan(code)):
        return "Missing"
    code = str(code).strip()
    if code in ("", "Missing", "nan"):
        return "Missing"
    if code[0] in ("V", "E"):
        return "Other"
    try:
        x = float(code)
    except ValueError:
        return "Other"
    if not math.isfinite(x):
        return "Other"
    if 250 <= x < 251:
        return "Diabetes"
    if 390 <= x <= 459 or int(x) == 785:
        return "Circulatory"
    if 460 <= x <= 519 or int(x) == 786:
        return "Respiratory"
    if 520 <= x <= 579 or int(x) == 787:
        return "Digestive"
    if 800 <= x <= 999:
        return "Injury"
    if 710 <= x <= 739:
        return "Musculoskeletal"
    if 580 <= x <= 629 or int(x) == 788:
        return "Genitourinary"
    if 140 <= x <= 239:
        return "Neoplasms"
    return "Other"


def top_specialties(df: pd.DataFrame, cfg: dict) -> list:
    """The most common admitting specialties (others are grouped as 'Other')."""
    counts = df["medical_specialty"].value_counts().drop("Missing", errors="ignore")
    return list(counts.index[: cfg["features"]["max_specialties"]])


def add_engineered_features(df: pd.DataFrame, cfg: dict, specialties: list | None = None) -> pd.DataFrame:
    """Add the engineered columns. Row-wise transforms (plus a fixed list of common
    specialties), so they are safe to apply before splitting."""
    df = df.copy()
    specialties = top_specialties(df, cfg) if specialties is None else specialties
    for col in RAW_DIAG:
        df[f"{col}_group"] = df[col].map(icd9_group)
    df["service_utilization"] = df["number_outpatient"] + df["number_emergency"] + df["number_inpatient"]
    meds = [m for m in MEDICATIONS if m in df.columns]
    df["n_med_changes"] = df[meds].isin(["Up", "Down"]).sum(axis=1)
    df["n_meds_used"] = (df[meds] != "No").sum(axis=1)
    df["specialty_grouped"] = np.where(
        df["medical_specialty"].isin(specialties), df["medical_specialty"],
        np.where(df["medical_specialty"] == "Missing", "Missing", "Other"))
    return df


# ----------------------------------------------------------------- feature lists
def feature_lists(cfg: dict, use_engineered=None, use_demographics=None) -> tuple[list, list]:
    """Return (numeric columns, categorical columns) for the chosen feature set."""
    fcfg = cfg["features"]
    use_engineered = fcfg["use_engineered"] if use_engineered is None else use_engineered
    use_demographics = fcfg["use_demographics"] if use_demographics is None else use_demographics
    num = list(BASE_NUMERIC)
    cat = list(BASE_CATEGORICAL) + [m for m in MEDICATIONS]
    if use_engineered:
        num += ENGINEERED_NUMERIC
        cat += ENGINEERED_CATEGORICAL
    else:
        # without engineering, the raw diagnosis codes and specialty are used directly
        cat += RAW_DIAG + ["medical_specialty"]
    if use_demographics:
        num += DEMOGRAPHIC_NUMERIC
        cat += DEMOGRAPHIC_CATEGORICAL
    return num, cat


def build_preprocessor(num_cols: list, cat_cols: list, cfg: dict) -> ColumnTransformer:
    """Scale numeric columns and one-hot encode categorical columns."""
    ohe = OneHotEncoder(
        handle_unknown="infrequent_if_exist",
        min_frequency=cfg["features"]["onehot_min_frequency"],
        sparse_output=False,
    )
    return ColumnTransformer(
        [("num", StandardScaler(), num_cols), ("cat", ohe, cat_cols)],
        verbose_feature_names_out=True,
    )


def original_feature_name(encoded_name: str, cat_cols: list) -> str:
    """'cat__race_Caucasian' -> 'race'; 'num__time_in_hospital' -> 'time_in_hospital'."""
    name = encoded_name.split("__", 1)[1]
    if encoded_name.startswith("num__"):
        return name
    for col in sorted(cat_cols, key=len, reverse=True):
        if name.startswith(col + "_"):
            return col
    return name
