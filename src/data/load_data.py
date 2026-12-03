"""Load the raw UCI 'Diabetes 130-US Hospitals' CSV.

Owner: Aastha Mistry

Notes on the raw file
- Missing values are written as '?'.
- The text 'None' in A1Cresult and max_glu_serum means "test not done".
  We keep it as the word 'None' instead of letting pandas turn it into
  a missing value, because "not tested" is useful information.
"""
import pandas as pd


def load_raw(cfg: dict) -> pd.DataFrame:
    """Read the raw CSV. Only '?' is treated as missing."""
    path = cfg["paths"]["raw_data"]
    df = pd.read_csv(path, na_values=["?"], keep_default_na=False, low_memory=False)
    # keep_default_na=False also stops empty strings being NaN; turn those into NaN.
    df = df.replace({"": pd.NA})
    # Lab results: missing / empty -> 'None' (= not measured)
    for col in ("A1Cresult", "max_glu_serum"):
        if col in df.columns:
            df[col] = df[col].fillna("None").astype(str)
    return df
