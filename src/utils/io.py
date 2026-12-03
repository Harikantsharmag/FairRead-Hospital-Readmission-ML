"""Small helpers for saving and loading intermediate results.

Saving each stage's output lets you re-run one stage (for example only the
fairness audit) without repeating the slow stages before it.
"""
import json
import os

import joblib
import pandas as pd


def save_pickle(obj, path: str) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    joblib.dump(obj, path)


def load_pickle(path: str):
    if not os.path.exists(path):
        raise FileNotFoundError(
            f"{path} not found. Run the earlier pipeline stages first "
            "(python run_pipeline.py)."
        )
    return joblib.load(path)


def save_table(df: pd.DataFrame, path: str, index: bool = False) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    df.to_csv(path, index=index)


def save_json(obj, path: str) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(obj, f, indent=2, default=str)


def load_json(path: str):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)
