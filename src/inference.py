"""Turn one patient's raw details into a prediction (used by the Streamlit demo).

Owner: Harikant Sharma

The SAME preprocessing as training is applied: age band -> years, engineered
features with the saved list of common specialties, then the saved pipeline.
"""
import numpy as np
import pandas as pd

from src.data.clean_data import ID_COLUMNS_AS_CATEGORY, age_band_to_years
from src.features.build_features import add_engineered_features

NUMERIC_INPUTS = ["time_in_hospital", "num_lab_procedures", "num_procedures", "num_medications",
                  "number_outpatient", "number_emergency", "number_inpatient", "number_diagnoses"]


def prepare_patient(patient: dict, bundle: dict) -> pd.DataFrame:
    """Raw patient dict -> one-row dataframe with every model feature."""
    row = {**bundle["defaults"], **patient}
    df = pd.DataFrame([row])
    for c in NUMERIC_INPUTS:
        df[c] = pd.to_numeric(df[c]).astype(int)
    for c in ID_COLUMNS_AS_CATEGORY:
        df[c] = df[c].astype(str)
    for c in df.columns:
        if c not in NUMERIC_INPUTS:
            df[c] = df[c].astype(str)
    df["age_years"] = age_band_to_years(df["age"])
    df = add_engineered_features(df, bundle["config"], bundle["top_specialties"])
    return df


def predict_patient(patient: dict, bundle: dict) -> dict:
    df = prepare_patient(patient, bundle)
    model = bundle["model"]
    p = float(model.predict_proba(df)[0])
    return {"risk": p, "high_risk": p >= bundle["threshold"], "frame": df}


def risk_band(p: float, threshold: float) -> str:
    if p >= max(2 * threshold, 0.3):
        return "Very high"
    if p >= threshold:
        return "High"
    if p >= threshold * 0.6:
        return "Moderate"
    return "Low"
