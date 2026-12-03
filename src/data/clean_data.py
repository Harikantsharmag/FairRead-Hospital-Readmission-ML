"""Clean the raw data and create the binary target.

Owner: Aastha Mistry

Steps (each one is logged with the number of rows it removes):
1. Remove encounters where the patient died or went to hospice -
   they cannot be readmitted, so keeping them teaches the model something false.
2. Remove the few rows with gender 'Unknown/Invalid'.
3. Drop ID / near-empty / constant columns (encounter_id, weight, examide, citoglipton).
4. Replace remaining missing categories with the word 'Missing'
   (e.g., payer_code, medical_specialty, race) - missingness can be informative.
5. Create the target: '<30' -> 1, everything else -> 0.
6. Create the fairness grouping columns (merged race, age_group).
"""
import logging

import numpy as np
import pandas as pd

log = logging.getLogger("pipeline")

ID_COLUMNS_AS_CATEGORY = ["admission_type_id", "discharge_disposition_id", "admission_source_id"]


def clean(df: pd.DataFrame, cfg: dict) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Return (clean dataframe, table of cleaning steps with row counts)."""
    dcfg = cfg["data"]
    steps = [("Raw data", len(df))]
    df = df.copy()

    # 1. expired / hospice
    excl = set(dcfg["exclude_discharge_ids"])
    df = df[~df["discharge_disposition_id"].isin(excl)]
    steps.append(("Removed expired / hospice discharges", len(df)))

    # 2. invalid gender
    df = df[~df["gender"].isin(dcfg["invalid_gender_values"])]
    steps.append(("Removed invalid gender rows", len(df)))

    # 3. drop columns
    drop = [c for c in dcfg["drop_columns"] if c in df.columns]
    df = df.drop(columns=drop)

    # 4. missing categories
    obj_cols = [c for c in df.columns if df[c].dtype == object or str(df[c].dtype).startswith(("str", "string"))]
    for col in obj_cols:
        df[col] = df[col].fillna("Missing").astype(str)
    for col in ID_COLUMNS_AS_CATEGORY:
        df[col] = df[col].astype(str)

    # 5. target
    tcol = dcfg["target_column"]
    df["target"] = (df[tcol] == dcfg["positive_label"]).astype(int)
    df = df.drop(columns=[tcol])

    # 6. fairness grouping columns
    df = add_fairness_groups(df, cfg)

    df = df.reset_index(drop=True)
    step_table = pd.DataFrame(steps, columns=["step", "rows_remaining"])
    step_table["rows_removed"] = (-step_table["rows_remaining"].diff()).fillna(0).astype(int)
    for _, r in step_table.iterrows():
        log.info("Cleaning | %-40s rows=%d removed=%d", r["step"], r["rows_remaining"], r["rows_removed"])
    log.info("Cleaning | positive rate (<30 days) = %.4f", df["target"].mean())
    return df, step_table


def age_band_to_years(age_band: pd.Series) -> pd.Series:
    """'[70-80)' -> 75 (middle of the band)."""
    lo = age_band.str.extract(r"\[(\d+)-")[0].astype(float)
    return lo + 5


def add_fairness_groups(df: pd.DataFrame, cfg: dict) -> pd.DataFrame:
    """Add 'race_group' (small races merged) and 'age_group' (3 bands)."""
    fcfg = cfg["fairness_groups"]
    # race: merge groups smaller than min_group_size into 'Other'
    counts = df["race"].value_counts()
    small = [r for r, n in counts.items() if n < fcfg["min_group_size"] and r != "Missing"]
    race = df["race"].replace({r: "Other" for r in small})
    df["race_group"] = race.replace({"Missing": "Unknown"})
    # age: 3 bands like Strack et al. (2014)
    years = age_band_to_years(df["age"])
    df["age_years"] = years
    df["age_group"] = pd.cut(
        years, bins=fcfg["age_bins"], labels=fcfg["age_labels"], right=True, include_lowest=True
    ).astype(str)
    return df


def sensitive_frame(df: pd.DataFrame) -> pd.DataFrame:
    """The three sensitive attributes used in the fairness audit."""
    return pd.DataFrame(
        {"race": df["race_group"].values, "gender": df["gender"].values, "age_group": df["age_group"].values},
        index=df.index,
    )
