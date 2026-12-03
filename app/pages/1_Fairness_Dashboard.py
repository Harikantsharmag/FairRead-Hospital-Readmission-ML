"""Fairness dashboard: per-group metrics before and after mitigation (test set)."""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)
os.chdir(ROOT)

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import streamlit as st

st.set_page_config(page_title="FairRead - Fairness", layout="wide")
st.title("Fairness Dashboard")
st.caption("Test-set results. Equal opportunity = equal recall (share of readmitted patients the model catches) "
           "across groups. Whiskers are bootstrap 95% confidence intervals.")

M = os.path.join(ROOT, "results", "metrics")
need = ["fairness_by_group.csv", "fairness_mitigation_cost.csv", "fairness_gaps.csv"]
if not all(os.path.exists(os.path.join(M, f)) for f in need):
    st.error("Fairness results not found. Run `python run_pipeline.py` (stage: fairness).")
    st.stop()

groups = pd.read_csv(os.path.join(M, "fairness_by_group.csv"))
cost = pd.read_csv(os.path.join(M, "fairness_mitigation_cost.csv"))
gaps = pd.read_csv(os.path.join(M, "fairness_gaps.csv"))

c1, c2 = st.columns(2)
method = c1.selectbox("Method", list(groups["method"].unique()))
attr = c2.selectbox("Attribute", list(groups["attribute"].unique()))
metric = st.radio("Metric", ["recall", "fnr", "fpr", "selection_rate", "precision"], horizontal=True)

t = groups[(groups.method == method) & (groups.attribute == attr)]
fig, ax = plt.subplots(figsize=(8, 3.6))
x = np.arange(len(t))
ax.bar(x, t[metric], color="#2E75B6", alpha=0.85)
if metric == "recall":
    err = np.vstack([t["recall"] - t["recall_ci_low"], t["recall_ci_high"] - t["recall"]])
    ax.errorbar(x, t["recall"], yerr=err, fmt="none", ecolor="#333", capsize=4)
ax.set_xticks(x, [f"{g}\n(n={n:,}, readmitted={p:,})" for g, n, p in zip(t.group, t["count"], t["positives"])], fontsize=8)
ax.set_ylim(0, 1)
ax.set_ylabel(metric)
for s in ("top", "right"):
    ax.spines[s].set_visible(False)
st.pyplot(fig, clear_figure=True)

g = gaps[(gaps.method == method) & (gaps.attribute == attr)].iloc[0]
st.metric("Equal-opportunity gap (max - min recall)", f"{g['eo_gap']:.3f}",
          help=f"95% CI {g['eo_gap_ci_low']:.3f} - {g['eo_gap_ci_high']:.3f}. Target (SPEC-4): <= 0.05")
st.caption(f"95% CI: {g['eo_gap_ci_low']:.3f} to {g['eo_gap_ci_high']:.3f}. Small groups give wide intervals - "
           "read gaps together with group sizes.")

st.subheader("What does each mitigation cost?")
show = cost[["method", "recall", "precision", "fpr", "n_flagged"] + [c for c in cost.columns if c.startswith("eo_gap_")]
            + ["spec4_all_gaps_ok", "spec5_cost_ok"]]
st.dataframe(show.round(4), hide_index=True, width="stretch")
st.info("ThresholdOptimizer and group thresholds need the patient's race at prediction time and apply different "
        "cut-offs to different groups (a disparate-treatment concern). Reweighing only uses race during training.")
