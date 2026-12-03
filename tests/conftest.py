"""Shared test fixtures: a small SYNTHETIC dataset with the same columns as the
real UCI file, so the tests run in seconds and never need the real data."""
import os
import sys

import numpy as np
import pandas as pd
import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src.features.build_features import MEDICATIONS  # noqa: E402
from src.utils.config import load_config  # noqa: E402


def make_synthetic_raw(n_patients=600, seed=0) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    visits = rng.integers(1, 4, n_patients)
    pid = np.repeat(np.arange(1, n_patients + 1), visits)
    n = len(pid)
    inpatient = rng.poisson(0.6, n)
    risk = 0.06 + 0.05 * (inpatient > 1)
    df = pd.DataFrame({
        "encounter_id": np.arange(n), "patient_nbr": pid,
        "race": rng.choice(["Caucasian", "AfricanAmerican", "Hispanic", "Asian", "Other", "?"], n,
                           p=[.6, .2, .08, .04, .05, .03]),
        "gender": rng.choice(["Female", "Male", "Unknown/Invalid"], n, p=[.52, .47, .01]),
        "age": rng.choice([f"[{a}-{a + 10})" for a in range(0, 100, 10)], n),
        "weight": "?",
        "admission_type_id": rng.choice([1, 2, 3, 6], n),
        "discharge_disposition_id": rng.choice([1, 3, 6, 11, 13], n, p=[.6, .15, .15, .05, .05]),
        "admission_source_id": rng.choice([1, 7, 17], n),
        "time_in_hospital": rng.integers(1, 15, n),
        "payer_code": rng.choice(["MC", "HM", "?"], n),
        "medical_specialty": rng.choice(["InternalMedicine", "Cardiology", "Surgery-General", "?"], n),
        "num_lab_procedures": rng.integers(1, 100, n), "num_procedures": rng.integers(0, 6, n),
        "num_medications": rng.integers(1, 60, n), "number_outpatient": rng.poisson(0.3, n),
        "number_emergency": rng.poisson(0.2, n), "number_inpatient": inpatient,
        "diag_1": rng.choice(["428", "250.83", "486", "V57", "715", "?"], n),
        "diag_2": rng.choice(["427", "250", "599", "E878"], n),
        "diag_3": rng.choice(["401", "250.02", "?"], n),
        "number_diagnoses": rng.integers(1, 10, n),
        "max_glu_serum": rng.choice(["None", "Norm", ">200"], n),
        "A1Cresult": rng.choice(["None", ">8", "Norm"], n),
    })
    for m in MEDICATIONS:
        df[m] = rng.choice(["No", "Steady", "Up", "Down"], n, p=[.8, .15, .03, .02])
    df["examide"] = "No"
    df["citoglipton"] = "No"
    df["change"] = rng.choice(["No", "Ch"], n)
    df["diabetesMed"] = rng.choice(["Yes", "No"], n)
    df["readmitted"] = np.where(rng.random(n) < risk, "<30", rng.choice([">30", "NO"], n))
    return df


@pytest.fixture(scope="session")
def cfg(tmp_path_factory):
    c = load_config(os.path.join(ROOT, "configs", "config.yaml"), quick=True)
    base = tmp_path_factory.mktemp("run")
    for k in ("interim", "processed", "models", "metrics", "figures", "logs"):
        c["paths"][k] = str(base / k) + "/"
        os.makedirs(c["paths"][k], exist_ok=True)
    c["fairness_groups"]["min_group_size"] = 50
    c["features"]["onehot_min_frequency"] = 5
    return c


@pytest.fixture(scope="session")
def raw():
    return make_synthetic_raw()
