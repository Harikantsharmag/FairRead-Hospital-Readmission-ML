"""Figures for the report and slides (saved to results/figures/).

Owner: Harikant Sharma
"""
import os

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from sklearn.calibration import calibration_curve
from sklearn.metrics import precision_recall_curve, roc_curve

from src.models.registry import MODEL_LABELS

COLORS = ["#2E75B6", "#C55A11", "#1F3864", "#2E7D32", "#6A3FA0", "#7F7F7F"]
plt.rcParams.update({"figure.dpi": 150, "savefig.bbox": "tight", "axes.spines.top": False,
                     "axes.spines.right": False, "font.size": 10})


def _save(fig, path):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    fig.savefig(path)
    plt.close(fig)


def plot_roc_pr(y_true, probas: dict, path: str):
    """ROC and precision-recall curves for several models on the test set."""
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.6))
    base_rate = np.mean(y_true)
    for i, (name, p) in enumerate(probas.items()):
        fpr, tpr, _ = roc_curve(y_true, p)
        prec, rec, _ = precision_recall_curve(y_true, p)
        label = MODEL_LABELS.get(name, name)
        axes[0].plot(fpr, tpr, color=COLORS[i % 6], lw=1.8, label=label)
        axes[1].plot(rec, prec, color=COLORS[i % 6], lw=1.8, label=label)
    axes[0].plot([0, 1], [0, 1], ls="--", color="#999999", lw=1, label="Random guessing")
    axes[0].set(xlabel="False positive rate", ylabel="True positive rate (recall)", title="ROC curve (test set)")
    axes[1].axhline(base_rate, ls="--", color="#999999", lw=1, label=f"Base rate ({base_rate:.3f})")
    axes[1].set(xlabel="Recall", ylabel="Precision", title="Precision-recall curve (test set)")
    for ax in axes:
        ax.legend(fontsize=8, frameon=False)
    _save(fig, path)


def plot_calibration(y_true, probas: dict, path: str, n_bins: int = 10, title="Calibration (test set)"):
    fig, ax = plt.subplots(figsize=(5.4, 5))
    for i, (name, p) in enumerate(probas.items()):
        frac, mean = calibration_curve(y_true, p, n_bins=n_bins, strategy="quantile")
        ax.plot(mean, frac, marker="o", ms=4, color=COLORS[i % 6], label=MODEL_LABELS.get(name, name))
    hi = max(0.5, max(float(np.max(p)) for p in probas.values()) * 0.8)
    ax.plot([0, hi], [0, hi], ls="--", color="#999999", lw=1, label="Perfect calibration")
    ax.set(xlabel="Mean predicted risk", ylabel="Observed readmission rate", title=title)
    ax.legend(fontsize=8, frameon=False)
    _save(fig, path)


def plot_cv_scores(fold_scores, path: str):
    """Box plot of per-fold ROC-AUC for every model."""
    models = list(fold_scores["model"].unique())
    data = [fold_scores.loc[fold_scores.model == m, "roc_auc"].values for m in models]
    fig, ax = plt.subplots(figsize=(7.5, 4))
    bp = ax.boxplot(data, patch_artist=True, widths=0.5)
    for patch, c in zip(bp["boxes"], COLORS):
        patch.set_facecolor(c)
        patch.set_alpha(0.35)
    for i, d in enumerate(data, start=1):
        ax.scatter(np.full(len(d), i), d, color="#333333", s=12, zorder=3)
    ax.set_xticks(range(1, len(models) + 1), [MODEL_LABELS.get(m, m) for m in models], rotation=12)
    ax.set(ylabel="ROC-AUC", title="Cross-validation ROC-AUC per fold (patient-grouped folds)")
    _save(fig, path)


def plot_threshold_tradeoff(table, chosen: float, target_recall: float, path: str):
    fig, ax = plt.subplots(figsize=(7, 4))
    ax.plot(table.threshold, table.recall, marker="o", ms=3, color=COLORS[0], label="Recall")
    ax.plot(table.threshold, table.precision, marker="o", ms=3, color=COLORS[1], label="Precision")
    ax.plot(table.threshold, table.share_flagged, ls=":", color=COLORS[2], label="Share of patients flagged")
    ax.axvline(chosen, color="#C00000", ls="--", lw=1)
    ax.axhline(target_recall, color="#999999", ls="--", lw=1)
    ax.text(chosen, 0.95, f" chosen = {chosen:.3f}", color="#C00000", fontsize=8, va="top")
    ax.set(xlabel="Decision threshold (calibrated probability)", ylabel="Value", ylim=(0, 1),
           title="Threshold trade-off (out-of-fold, dev set)")
    ax.legend(fontsize=8, frameon=False)
    _save(fig, path)


def plot_group_bars(table, attribute: str, path: str, metric="recall", ci=True, title=None):
    """Bar chart of one metric per group, with bootstrap 95% CI whiskers."""
    t = table[table.attribute == attribute]
    fig, ax = plt.subplots(figsize=(6.5, 3.6))
    x = np.arange(len(t))
    ax.bar(x, t[metric], color=COLORS[0], alpha=0.8)
    if ci and f"{metric}_ci_low" in t:
        err = np.vstack([t[metric] - t[f"{metric}_ci_low"], t[f"{metric}_ci_high"] - t[metric]])
        ax.errorbar(x, t[metric], yerr=err, fmt="none", ecolor="#333333", capsize=4, lw=1)
    ax.set_xticks(x, [f"{g}\n(n={n:,})" for g, n in zip(t.group, t["count"])], fontsize=8)
    ax.set(ylabel=metric.upper() if len(metric) < 5 else metric.capitalize(),
           title=title or f"{metric.capitalize()} by {attribute} (test set, 95% CI)")
    ax.set_ylim(0, 1)
    _save(fig, path)


def plot_mitigation_comparison(cost_table, path: str):
    """Equal-opportunity gap (per attribute) before and after each mitigation."""
    gap_cols = [c for c in cost_table.columns if c.startswith("eo_gap_")]
    methods = list(cost_table["method"])
    fig, ax = plt.subplots(figsize=(7.5, 4))
    width = 0.8 / len(methods)
    x = np.arange(len(gap_cols))
    for i, m in enumerate(methods):
        vals = cost_table.loc[cost_table.method == m, gap_cols].values.ravel()
        ax.bar(x + i * width, vals, width, color=COLORS[i % 6], label=m)
    ax.axhline(0.05, ls="--", color="#C00000", lw=1, label="SPEC-4 target (0.05)")
    ax.set_xticks(x + width * (len(methods) - 1) / 2, [c.replace("eo_gap_", "") for c in gap_cols])
    ax.set(ylabel="Recall gap (max - min)", title="Equal-opportunity gap before and after mitigation (test set)")
    ax.legend(fontsize=8, frameon=False)
    _save(fig, path)
