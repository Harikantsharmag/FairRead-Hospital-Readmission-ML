"""Error analysis: where and why does the model fail?

Owner: Aastha Mistry

Focus on FALSE NEGATIVES - patients who WERE readmitted within 30 days but
were predicted "low risk". These are the costly mistakes in this problem.
For each slice of the test set (diagnosis group, age, length of stay, prior
visits, HbA1c tested, race, gender) we compute the miss rate (FNR) and flag
slices where the model misses clearly more often than overall.
"""
import logging

import numpy as np
import pandas as pd

log = logging.getLogger("pipeline")


def build_slices(test_df: pd.DataFrame, cfg: dict) -> pd.DataFrame:
    ecfg = cfg["error_analysis"]
    s = pd.DataFrame(index=test_df.index)
    s["primary_diagnosis"] = test_df["diag_1_group"]
    s["age_group"] = test_df["age_group"]
    s["length_of_stay"] = pd.cut(test_df["time_in_hospital"], bins=ecfg["los_bins"],
                                 labels=["1-3 days", "4-7 days", "8-14 days"]).astype(str)
    s["prior_inpatient_visits"] = pd.cut(test_df["number_inpatient"], bins=ecfg["prior_visit_bins"],
                                         labels=["0", "1-2", "3+"]).astype(str)
    s["hba1c_tested"] = np.where(test_df["A1Cresult"] == "None", "Not tested", "Tested")
    s["discharged_home"] = np.where(test_df["discharge_disposition_id"] == "1", "Home", "Other")
    s["race"] = test_df["race_group"]
    s["gender"] = test_df["gender"]
    return s


def slice_table(y, pred, proba, slices: pd.DataFrame, min_positives: int = 30) -> pd.DataFrame:
    y = np.asarray(y)
    pred = np.asarray(pred)
    overall_fnr = ((pred == 0) & (y == 1)).sum() / max((y == 1).sum(), 1)
    rows = []
    for col in slices.columns:
        for g in sorted(slices[col].unique()):
            m = (slices[col] == g).values
            pos = int((y[m] == 1).sum())
            fn = int(((pred[m] == 0) & (y[m] == 1)).sum())
            fp = int(((pred[m] == 1) & (y[m] == 0)).sum())
            tp = pos - fn
            rows.append({
                "slice": col, "group": g, "count": int(m.sum()), "positives": pos,
                "readmission_rate": y[m].mean(), "mean_predicted_risk": proba[m].mean(),
                "recall": tp / max(pos, 1), "fnr": fn / max(pos, 1),
                "precision": tp / max(tp + fp, 1),
                "fnr_vs_overall": fn / max(pos, 1) - overall_fnr,
                "enough_data": pos >= min_positives,
            })
    return pd.DataFrame(rows)


def failure_modes(table: pd.DataFrame, margin: float = 0.05) -> list:
    """Sentences describing slices that are missed clearly more than average."""
    bad = table[(table.enough_data) & (table.fnr_vs_overall >= margin)].sort_values("fnr_vs_overall", ascending=False)
    out = []
    for _, r in bad.iterrows():
        out.append(
            f"{r['slice']} = {r['group']}: misses {r['fnr']:.0%} of readmissions "
            f"({r['fnr_vs_overall']:+.0%} vs overall), n={r['count']:,}, positives={r['positives']:,}, "
            f"mean predicted risk {r['mean_predicted_risk']:.3f} vs actual rate {r['readmission_rate']:.3f}."
        )
    return out


def hardest_misses(test_df, y, proba, threshold, n=20) -> pd.DataFrame:
    """The readmitted patients the model scored LOWEST (for SHAP review). No patient IDs kept."""
    y = np.asarray(y)
    idx = np.where((y == 1) & (proba < threshold))[0]
    order = idx[np.argsort(proba[idx])][:n]
    cols = ["age", "gender", "race", "time_in_hospital", "number_inpatient", "number_emergency",
            "num_medications", "diag_1_group", "A1Cresult", "discharge_disposition_id"]
    out = test_df.iloc[order][cols].copy()
    out.insert(0, "predicted_risk", proba[order])
    out.insert(0, "test_row", order)
    return out.reset_index(drop=True)


def run_error_analysis(test_df, y, proba, threshold, cfg):
    pred = (proba >= threshold).astype(int)
    slices = build_slices(test_df, cfg)
    table = slice_table(y, pred, proba, slices)
    modes = failure_modes(table)
    for s in modes:
        log.info("Failure mode | %s", s)
    return table, modes, hardest_misses(test_df, y, proba, threshold)
