"""SHAP explanations for the final XGBoost model.

Owner: Aastha Mistry

SHAP gives every feature a contribution for every patient: how much it pushed
the model's score up or down from the average. For one-hot encoded features we
ADD the contributions of all columns from the same original feature (e.g., all
'race_*' columns -> 'race'), which is valid because SHAP values are additive.

Note: TreeExplainer explains the model's raw score (log-odds), BEFORE
calibration. Calibration is monotonic, so the ranking of risk factors is the same.
"""
import logging
import os

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import shap

from src.features.build_features import original_feature_name

log = logging.getLogger("pipeline")

PRETTY = {
    "number_inpatient": "Prior inpatient visits", "number_emergency": "Prior emergency visits",
    "number_outpatient": "Prior outpatient visits", "service_utilization": "Total prior visits",
    "discharge_disposition_id": "Discharge destination", "admission_source_id": "Admission source",
    "admission_type_id": "Admission type", "time_in_hospital": "Days in hospital",
    "num_medications": "Number of medications", "num_lab_procedures": "Number of lab tests",
    "num_procedures": "Number of procedures", "number_diagnoses": "Number of diagnoses",
    "diag_1_group": "Primary diagnosis", "diag_2_group": "Secondary diagnosis",
    "diag_3_group": "Additional diagnosis", "specialty_grouped": "Admitting specialty",
    "age_years": "Age", "A1Cresult": "HbA1c result", "max_glu_serum": "Glucose serum test",
    "payer_code": "Payer (insurance) code", "n_med_changes": "Diabetes meds changed",
    "n_meds_used": "Diabetes meds prescribed", "diabetesMed": "On diabetes medication",
    "change": "Medication changed", "race": "Race", "gender": "Gender",
}


def pretty(name: str) -> str:
    return PRETTY.get(name, name.replace("_", " ").capitalize())


class ShapExplainer:
    """Wraps a fitted CalibratedModel (XGBoost or LightGBM inside) for SHAP."""

    def __init__(self, calibrated_model):
        self.model = calibrated_model
        self.prep = calibrated_model.pipeline.named_steps["prep"]
        self.clf = calibrated_model.pipeline.named_steps["clf"]
        self.encoded_names = list(self.prep.get_feature_names_out())
        self.original = [original_feature_name(n, calibrated_model.cat_cols) for n in self.encoded_names]
        self.explainer = shap.TreeExplainer(self.clf)

    def encoded_shap(self, X: pd.DataFrame):
        Xt = self.prep.transform(X[self.model.feature_columns])
        sv = self.explainer.shap_values(Xt)
        if isinstance(sv, list):
            sv = sv[1]
        base = self.explainer.expected_value
        base = float(np.ravel(base)[-1])
        return np.asarray(sv), Xt, base

    def aggregated_shap(self, X: pd.DataFrame) -> tuple[pd.DataFrame, float]:
        """SHAP per ORIGINAL feature (one-hot columns summed)."""
        sv, _, base = self.encoded_shap(X)
        df = pd.DataFrame(sv, columns=self.encoded_names)
        agg = df.T.groupby(self.original, sort=False).sum().T
        agg.index = X.index
        return agg, base

    def explain_one(self, row: pd.DataFrame, top_k: int = 10) -> pd.DataFrame:
        """Top contributions for one patient, with the patient's actual values."""
        agg, base = self.aggregated_shap(row)
        contrib = agg.iloc[0]
        order = contrib.abs().sort_values(ascending=False).index[:top_k]
        values = [str(row.iloc[0][f]) if f in row.columns else "" for f in order]
        out = pd.DataFrame({"feature": order, "label": [pretty(f) for f in order],
                            "value": values, "shap": contrib[order].values})
        out.attrs["base_value"] = base
        out.attrs["other_sum"] = float(contrib.drop(order).sum())
        out.attrs["total_logit"] = base + float(contrib.sum())
        return out


def plot_local_waterfall(expl: pd.DataFrame, path: str | None = None, ax=None, title=None):
    """Simple horizontal waterfall: base -> each feature -> final score (log-odds)."""
    base = expl.attrs["base_value"]
    other = expl.attrs["other_sum"]
    items = list(zip([f"{label} = {value}" for label, value in zip(expl.label, expl.value)], expl.shap))[::-1]
    items = [("All other features", other)] + items
    own = ax is None
    if own:
        _, ax = plt.subplots(figsize=(8, 0.42 * len(items) + 1.2))
    start = base
    for i, (_, val) in enumerate(items):
        color = "#C62828" if val > 0 else "#2E75B6"
        ax.barh(i, val, left=start, color=color, alpha=0.85, height=0.6)
        ax.text(start + val + (0.01 if val >= 0 else -0.01), i, f"{val:+.2f}", va="center",
                ha="left" if val >= 0 else "right", fontsize=8)
        start += val
    ax.axvline(base, color="#7F7F7F", ls="--", lw=1)
    ax.set_yticks(range(len(items)), [lab for lab, _ in items], fontsize=8)
    ax.set_xlabel("Model score (log-odds). Red pushes risk UP, blue pushes it DOWN")
    ax.set_title(title or f"Why this score? (average = {base:.2f}, this patient = {start:.2f})", fontsize=10)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    if own and path:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        plt.savefig(path, bbox_inches="tight", dpi=150)
        plt.close()
    return ax


def run_shap(calibrated_model, test_df: pd.DataFrame, sens: pd.DataFrame, cfg: dict, fig_dir: str):
    """Global, local and group-comparison SHAP outputs."""
    scfg = cfg["shap"]
    rng = np.random.default_rng(cfg["project"]["random_seed"])
    n = min(scfg["n_samples"], len(test_df))
    pick = np.sort(rng.choice(len(test_df), n, replace=False))
    sample = test_df.iloc[pick]
    se = ShapExplainer(calibrated_model)
    agg, base = se.aggregated_shap(sample)

    # 1) global importance (mean |SHAP|) per original feature
    imp = agg.abs().mean().sort_values(ascending=False)
    importance = pd.DataFrame({"feature": imp.index, "label": [pretty(f) for f in imp.index],
                               "mean_abs_shap": imp.values})
    top = importance.head(scfg["top_k"])[::-1]
    fig, ax = plt.subplots(figsize=(7.5, 0.35 * len(top) + 1))
    ax.barh(top.label, top.mean_abs_shap, color="#2E75B6")
    ax.set(xlabel="Mean |SHAP value| (impact on log-odds)", title="Global feature importance (SHAP, test sample)")
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    fig.savefig(os.path.join(fig_dir, "shap_global_importance.png"), bbox_inches="tight", dpi=150)
    plt.close(fig)

    # 2) beeswarm on encoded features (shows direction of effects)
    sv, Xt, _ = se.encoded_shap(sample)
    expl = shap.Explanation(values=sv, base_values=np.full(len(sv), base), data=Xt,
                            feature_names=[n.split("__", 1)[1] for n in se.encoded_names])
    plt.figure()
    shap.plots.beeswarm(expl, max_display=scfg["top_k"], show=False)
    plt.title("SHAP summary (encoded features, test sample)")
    plt.savefig(os.path.join(fig_dir, "shap_beeswarm.png"), bbox_inches="tight", dpi=150)
    plt.close("all")

    # 3) local example: the highest-risk patient in the sample
    proba = calibrated_model.predict_proba(sample)
    hi = int(np.argmax(proba))
    local = se.explain_one(sample.iloc[[hi]], top_k=10)
    plot_local_waterfall(local, os.path.join(fig_dir, "shap_local_example.png"),
                         title=f"Example patient: calibrated risk {proba[hi]:.0%}")

    # 4) do explanations differ between groups?
    group_rows = []
    sens_s = sens.iloc[pick]
    top_feats = list(importance.feature.head(10))
    for attr in sens_s.columns:
        for g in sens_s[attr].unique():
            m = (sens_s[attr] == g).values
            if m.sum() < 30:
                continue
            row = {"attribute": attr, "group": g, "n": int(m.sum())}
            row.update({pretty(f): agg.loc[m, f].abs().mean() for f in top_feats})
            group_rows.append(row)
    by_group = pd.DataFrame(group_rows)
    sensitive_in_top = [f for f in ("race", "gender", "age_years") if f in list(importance.feature.head(scfg["top_k"]))]
    log.info("SHAP | top features: %s", ", ".join(importance.label.head(8)))
    log.info("SHAP | sensitive attributes in top-%d: %s", scfg["top_k"], sensitive_in_top or "none")
    return importance, by_group, local, sensitive_in_top
