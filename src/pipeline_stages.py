"""The pipeline, split into stages. run_pipeline.py calls these in order.

Each stage saves its output to disk, so you can re-run a single stage, e.g.
    python run_pipeline.py --stages fairness
as long as the earlier stages have been run once.

Stage        Owner      Output
data         Aastha     data/interim/, data/processed/, results/metrics/cleaning_steps.csv, eda_summary.json
tune         Harikant   results/metrics/best_params.json, tuning_trials_<model>.csv
train        Harikant   models/result_<model>.joblib, results/metrics/cv_fold_scores.csv
evaluate     Harikant   results/metrics/test_metrics.csv, significance_tests.csv, figures
fairness     Aastha     results/metrics/fairness_*.csv, models/threshold_optimizer.joblib, figures
ablation     Harikant   results/metrics/ablation.csv, leakage_sensitivity.csv
errors       Aastha     results/metrics/error_slices.csv, failure_modes.txt, hardest_misses.csv
shap         Aastha     results/metrics/shap_*.csv, figures
report       Both       results/summary.md, models/final_model.joblib (bundle for the demo)
stability    Harikant   results/metrics/fairness_stability.csv (extra stage, run it by name)
"""
import logging
import os
import warnings

import numpy as np
import pandas as pd

from src.data.clean_data import clean, sensitive_frame
from src.data.load_data import load_raw
from src.data.split_data import make_splits
from src.evaluation import plots
from src.evaluation.ablation import run_ablations
from src.evaluation.error_analysis import run_error_analysis
from src.evaluation.leakage_test import run_leakage_test
from src.evaluation.metrics import calibration_table, classification_metrics
from src.evaluation.stability import run_stability
from src.evaluation.stats_tests import corrected_resampled_ttest, delong_test, holm_adjust
from src.explain.shap_explain import run_shap
from src.fairness.audit import audit
from src.fairness.mitigation import (
    cost_table,
    fit_group_thresholds,
    fit_threshold_optimizer,
    predict_group_thresholds,
    predict_threshold_optimizer,
    reweighing_weights,
)
from src.features.build_features import add_engineered_features, feature_lists, top_specialties
from src.models.registry import MODEL_LABELS
from src.models.threshold import threshold_table
from src.models.train import run_model
from src.models.tune import tune_model
from src.utils.io import load_json, load_pickle, save_json, save_pickle, save_table

log = logging.getLogger("pipeline")
warnings.filterwarnings("ignore", category=FutureWarning)
warnings.filterwarnings("ignore", category=UserWarning)
try:
    from sklearn.exceptions import ConvergenceWarning
    warnings.filterwarnings("ignore", category=ConvergenceWarning)
except ImportError:  # pragma: no cover
    pass

STAGES = ["data", "tune", "train", "evaluate", "fairness", "ablation", "errors", "shap", "report"]


# ---------------------------------------------------------------- helpers
def _p(cfg, key, name):
    return os.path.join(cfg["paths"][key], name)


def _models_to_run(cfg):
    m = list(cfg["models"]["core"])
    if cfg["models"]["run_optional"]:
        m += list(cfg["models"]["optional"])
    return m


def load_dataset(cfg):
    return load_pickle(_p(cfg, "processed", "dataset.joblib")), load_pickle(_p(cfg, "processed", "splits.joblib"))


def load_result(cfg, name):
    return load_pickle(_p(cfg, "models", f"result_{name}.joblib"))


# ---------------------------------------------------------------- 1. data
def stage_data(cfg):
    raw = load_raw(cfg)
    df, steps = clean(raw, cfg)
    save_pickle(df, _p(cfg, "interim", "clean.joblib"))
    save_table(steps, _p(cfg, "metrics", "cleaning_steps.csv"))

    splits = make_splits(df, cfg)
    specialties = top_specialties(df.iloc[splits["dev_idx"]], cfg)   # from dev data only
    df = add_engineered_features(df, cfg, specialties)
    save_pickle(df, _p(cfg, "processed", "dataset.joblib"))
    save_pickle(splits, _p(cfg, "processed", "splits.joblib"))
    save_json(specialties, _p(cfg, "processed", "top_specialties.json"))

    sens = sensitive_frame(df)
    summary = {
        "raw_rows": len(raw), "raw_patients": int(raw["patient_nbr"].nunique()),
        "clean_rows": len(df), "clean_patients": int(df["patient_nbr"].nunique()),
        "positive_rate_raw": float((raw["readmitted"] == "<30").mean()),
        "positive_rate_clean": float(df["target"].mean()),
        "dev_rows": len(splits["dev_idx"]), "test_rows": len(splits["test_idx"]),
        "missing_pct_raw": {c: round(float(v) * 100, 1) for c, v in raw.isna().mean().items() if v > 0},
        "group_sizes": {a: sens[a].value_counts().to_dict() for a in sens.columns},
        "group_readmission_rate": {a: df.groupby(sens[a])["target"].mean().round(4).to_dict() for a in sens.columns},
    }
    save_json(summary, _p(cfg, "metrics", "eda_summary.json"))


# ---------------------------------------------------------------- 2. tune
def stage_tune(cfg):
    df, splits = load_dataset(cfg)
    num, cat = feature_lists(cfg)
    best = {}
    for name in _models_to_run(cfg):
        defaults = dict(cfg["default_params"][name])
        if cfg["tuning"]["enabled"]:
            best[name], trials = tune_model(name, df, splits, cfg, num, cat, defaults)
            save_table(trials, _p(cfg, "metrics", f"tuning_trials_{name}.csv"))
        else:
            best[name] = defaults
    save_json(best, _p(cfg, "metrics", "best_params.json"))


def _best_params(cfg):
    path = _p(cfg, "metrics", "best_params.json")
    if os.path.exists(path):
        return load_json(path)
    log.info("No tuned parameters found - using defaults from config.yaml")
    return {m: dict(cfg["default_params"][m]) for m in _models_to_run(cfg)}


# ---------------------------------------------------------------- 3. train
def stage_train(cfg):
    df, splits = load_dataset(cfg)
    num, cat = feature_lists(cfg)
    params = _best_params(cfg)
    all_scores = []
    for name in _models_to_run(cfg):
        res = run_model(name, params.get(name, cfg["default_params"][name]), df, splits, cfg, num, cat)
        save_pickle(res, _p(cfg, "models", f"result_{name}.joblib"))
        all_scores.append(res.fold_scores)
        log.info("Train | %-20s threshold=%.4f", name, res.threshold)

    # Imbalance comparison on the proposed model: class weights vs SMOTE-NC vs nothing
    prop = cfg["models"]["proposed"]
    p = params.get(prop, cfg["default_params"][prop])
    comp = []
    if cfg["models"]["run_smotenc_comparison"]:
        r = run_model(prop, p, df, splits, cfg, num, cat, smotenc=True, fit_final=False)
        comp.append(("SMOTE-NC (comparison)", r))
    r_none = run_model(prop, p, df, splits, cfg, num, cat, imbalance=False, fit_final=False)
    comp.append(("No imbalance handling", r_none))
    base = load_result(cfg, prop)
    rows = []
    y_dev = df["target"].values[splits["dev_idx"]]
    for label, r in [("Class weights (primary)", base)] + comp:
        m = classification_metrics(y_dev, r.oof_cal, r.threshold)
        rows.append({"method": label, "cv_roc_auc": r.fold_scores.roc_auc.mean(),
                     "cv_pr_auc": r.fold_scores.pr_auc.mean(), "recall": m["recall"],
                     "precision": m["precision"], "share_flagged": m["share_flagged"],
                     "train_seconds_per_fold": r.fold_scores.seconds.mean()})
    save_table(pd.DataFrame(rows), _p(cfg, "metrics", "imbalance_comparison.csv"))
    save_table(pd.concat(all_scores, ignore_index=True), _p(cfg, "metrics", "cv_fold_scores.csv"))


# ---------------------------------------------------------------- 4. evaluate (test set, once)
def stage_evaluate(cfg):
    df, splits = load_dataset(cfg)
    y_test = df["target"].values[splits["test_idx"]]
    y_dev = df["target"].values[splits["dev_idx"]]
    names = _models_to_run(cfg)
    results = {n: load_result(cfg, n) for n in names}
    base_name = cfg["models"]["baseline"]
    prop = cfg["models"]["proposed"]

    rows = []
    for n, r in results.items():
        m = classification_metrics(y_test, r.test_proba, r.threshold)
        rows.append({"model": n, "label": MODEL_LABELS.get(n, n),
                     "cv_roc_auc_mean": r.fold_scores.roc_auc.mean(), "cv_roc_auc_sd": r.fold_scores.roc_auc.std(),
                     "cv_pr_auc_mean": r.fold_scores.pr_auc.mean(), **m})
    test_table = pd.DataFrame(rows)
    save_table(test_table, _p(cfg, "metrics", "test_metrics.csv"))

    # significance vs baseline
    n_train = int(np.mean([len(tr) for tr, _ in splits["folds"]]))
    n_val = int(np.mean([len(va) for _, va in splits["folds"]]))
    base = results[base_name]
    stats_rows = []
    for n, r in results.items():
        if n == base_name:
            continue
        tt = corrected_resampled_ttest(r.fold_scores.roc_auc.values, base.fold_scores.roc_auc.values, n_train, n_val)
        dl = delong_test(y_test, r.test_proba, base.test_proba)
        stats_rows.append({"model": n, "vs": base_name, "cv_mean_auc_diff": tt["mean_diff"], "ttest_t": tt["t"],
                           "ttest_p": tt["p_value"], "test_auc_model": dl["auc_a"], "test_auc_baseline": dl["auc_b"],
                           "delong_z": dl["z"], "delong_p": dl["p_value"]})
    st = pd.DataFrame(stats_rows)
    if len(st):
        alpha = cfg["stats"]["alpha"]
        _, st["ttest_p_holm"] = holm_adjust(st["ttest_p"], alpha)
        _, st["delong_p_holm"] = holm_adjust(st["delong_p"], alpha)
        st["significant_both_tests"] = (st["ttest_p_holm"] < alpha) & (st["delong_p_holm"] < alpha) & (st["cv_mean_auc_diff"] > 0)
    save_table(st, _p(cfg, "metrics", "significance_tests.csv"))
    log.info("Stats |\n%s", st.round(5).to_string(index=False) if len(st) else "no comparisons")

    # threshold table + calibration for the proposed model
    rp = results[prop]
    tt_table = threshold_table(y_dev, rp.oof_cal)
    save_table(tt_table, _p(cfg, "metrics", "threshold_tradeoff_dev.csv"))
    save_table(calibration_table(y_test, rp.test_proba, cfg["calibration"]["n_bins"]),
               _p(cfg, "metrics", "calibration_test_proposed.csv"))

    fig = cfg["paths"]["figures"]
    probas = {n: r.test_proba for n, r in results.items()}
    plots.plot_roc_pr(y_test, probas, os.path.join(fig, "roc_pr_curves.png"))
    plots.plot_calibration(y_test, probas, os.path.join(fig, "calibration_all_models.png"))
    plots.plot_cv_scores(pd.concat([r.fold_scores for r in results.values()]), os.path.join(fig, "cv_auc_boxplot.png"))
    plots.plot_threshold_tradeoff(tt_table, rp.threshold, cfg["threshold"]["target_recall"],
                                  os.path.join(fig, "threshold_tradeoff.png"))


# ---------------------------------------------------------------- 5. fairness
def stage_fairness(cfg):
    df, splits = load_dataset(cfg)
    prop = cfg["models"]["proposed"]
    r = load_result(cfg, prop)
    dev_idx, test_idx = splits["dev_idx"], splits["test_idx"]
    y_dev, y_test = df["target"].values[dev_idx], df["target"].values[test_idx]
    sens_dev, sens_test = sensitive_frame(df.iloc[dev_idx]), sensitive_frame(df.iloc[test_idx])
    fcfg = cfg["fairness"]
    seed = cfg["project"]["random_seed"]
    attr = fcfg["mitigation_attribute"]
    n_boot = fcfg["bootstrap_iterations"]

    pred_base = (r.test_proba >= r.threshold).astype(int)
    groups_base, summary_base = audit(y_test, pred_base, r.test_proba, sens_test, n_boot, seed)
    groups_base.insert(0, "method", "No mitigation")
    summary_base.insert(0, "method", "No mitigation")

    # Mitigation 1: reweighing (retrain with Kamiran-Calders weights on the dev set)
    weights = np.ones(len(df))
    weights[dev_idx] = reweighing_weights(y_dev, sens_dev[attr].values)
    num, cat = feature_lists(cfg)
    r_rw = run_model(prop, r.params, df, splits, cfg, num, cat, sample_weight=weights)
    pred_rw = (r_rw.test_proba >= r_rw.threshold).astype(int)
    groups_rw, summary_rw = audit(y_test, pred_rw, r_rw.test_proba, sens_test, n_boot, seed)
    groups_rw.insert(0, "method", "Reweighing")
    summary_rw.insert(0, "method", "Reweighing")
    save_pickle(r_rw, _p(cfg, "models", f"result_{prop}_reweighed.joblib"))

    # Mitigation 2: ThresholdOptimizer (equal opportunity), fitted on dev OOF probabilities
    to = fit_threshold_optimizer(r.oof_cal, y_dev, sens_dev[attr].values, seed)
    pred_to = predict_threshold_optimizer(to, r.test_proba, sens_test[attr].values, seed)
    groups_to, summary_to = audit(y_test, pred_to, None, sens_test, n_boot, seed, proba_available=False)
    groups_to.insert(0, "method", "ThresholdOptimizer")
    summary_to.insert(0, "method", "ThresholdOptimizer")
    save_pickle(to, _p(cfg, "models", "threshold_optimizer.joblib"))

    # Mitigation 2b: group-specific thresholds at the target recall (fitted on dev OOF)
    gth = fit_group_thresholds(r.oof_cal, y_dev, sens_dev[attr].values, cfg["threshold"]["target_recall"], r.threshold)
    pred_gt = predict_group_thresholds(gth, r.test_proba, sens_test[attr].values)
    groups_gt, summary_gt = audit(y_test, pred_gt, r.test_proba, sens_test, n_boot, seed)
    groups_gt.insert(0, "method", "Group thresholds")
    summary_gt.insert(0, "method", "Group thresholds")
    save_json({str(k): float(v) for k, v in gth.items()}, _p(cfg, "metrics", "group_thresholds.json"))

    groups = pd.concat([groups_base, groups_rw, groups_to, groups_gt], ignore_index=True)
    summary = pd.concat([summary_base, summary_rw, summary_to, summary_gt], ignore_index=True)
    cost = cost_table(y_test, {"No mitigation": pred_base, "Reweighing": pred_rw, "ThresholdOptimizer": pred_to,
                               "Group thresholds": pred_gt},
                      sens_test, fcfg["max_cost_change"], fcfg["max_recall_gap"])
    cost["test_roc_auc"] = [classification_metrics(y_test, r.test_proba, r.threshold)["roc_auc"],
                            classification_metrics(y_test, r_rw.test_proba, r_rw.threshold)["roc_auc"], np.nan,
                            classification_metrics(y_test, r.test_proba, r.threshold)["roc_auc"]]
    save_table(groups, _p(cfg, "metrics", "fairness_by_group.csv"))
    save_table(summary, _p(cfg, "metrics", "fairness_gaps.csv"))
    save_table(cost, _p(cfg, "metrics", "fairness_mitigation_cost.csv"))

    fig = cfg["paths"]["figures"]
    for a in sens_test.columns:
        plots.plot_group_bars(groups_base, a, os.path.join(fig, f"fairness_recall_{a}.png"))
        cal = {f"{a}={g}": r.test_proba[(sens_test[a] == g).values] for g in sens_test[a].unique()
               if (sens_test[a] == g).sum() >= 300}
        ys = {k: y_test[(sens_test[a] == k.split("=", 1)[1]).values] for k in cal}
        _plot_group_calibration(ys, cal, os.path.join(fig, f"calibration_by_{a}.png"), a, cfg)
    plots.plot_mitigation_comparison(cost, os.path.join(fig, "fairness_mitigation.png"))


def _plot_group_calibration(ys, probas, path, attr, cfg):
    import matplotlib.pyplot as plt
    from sklearn.calibration import calibration_curve
    fig, ax = plt.subplots(figsize=(5.4, 5))
    for i, (k, p) in enumerate(probas.items()):
        frac, mean = calibration_curve(ys[k], p, n_bins=8, strategy="quantile")
        ax.plot(mean, frac, marker="o", ms=4, color=plots.COLORS[i % 6], label=k.split("=", 1)[1])
    ax.plot([0, 0.45], [0, 0.45], ls="--", color="#999999", lw=1, label="Perfect calibration")
    ax.set(xlabel="Mean predicted risk", ylabel="Observed readmission rate", title=f"Calibration by {attr} (test set)")
    ax.legend(fontsize=8, frameon=False)
    plots._save(fig, path)


# ---------------------------------------------------------------- 6. ablation + leakage
def stage_ablation(cfg):
    df, splits = load_dataset(cfg)
    prop = cfg["models"]["proposed"]
    r = load_result(cfg, prop)
    cost_path = _p(cfg, "metrics", "fairness_mitigation_cost.csv")
    cost = pd.read_csv(cost_path) if os.path.exists(cost_path) else None
    abl = run_ablations(df, splits, cfg, prop, r.params, r, cost)
    save_table(abl, _p(cfg, "metrics", "ablation.csv"))
    leak = run_leakage_test(df, splits, cfg, prop, r.params, r.fold_scores)
    save_table(leak, _p(cfg, "metrics", "leakage_sensitivity.csv"))


# ---------------------------------------------------------------- 7. error analysis
def stage_errors(cfg):
    df, splits = load_dataset(cfg)
    r = load_result(cfg, cfg["models"]["proposed"])
    test_df = df.iloc[splits["test_idx"]]
    y = test_df["target"].values
    table, modes, misses = run_error_analysis(test_df, y, r.test_proba, r.threshold, cfg)
    save_table(table, _p(cfg, "metrics", "error_slices.csv"))
    save_table(misses, _p(cfg, "metrics", "hardest_misses.csv"))
    with open(_p(cfg, "metrics", "failure_modes.txt"), "w", encoding="utf-8") as f:
        f.write("\n".join(modes) if modes else "No slice is missed more than 5 percentage points above average.")


# ---------------------------------------------------------------- 8. SHAP
def stage_shap(cfg):
    df, splits = load_dataset(cfg)
    r = load_result(cfg, cfg["models"]["proposed"])
    test_df = df.iloc[splits["test_idx"]]
    importance, by_group, local, sens_top = run_shap(r.model, test_df, sensitive_frame(test_df), cfg,
                                                     cfg["paths"]["figures"])
    save_table(importance, _p(cfg, "metrics", "shap_global_importance.csv"))
    save_table(by_group, _p(cfg, "metrics", "shap_by_group.csv"))
    save_table(local, _p(cfg, "metrics", "shap_local_example.csv"))
    save_json({"sensitive_attributes_in_top_features": sens_top}, _p(cfg, "metrics", "shap_sensitive_check.json"))


# ---------------------------------------------------------------- 9. report + demo bundle
def stage_report(cfg):
    from src.report import write_summary
    df, splits = load_dataset(cfg)
    prop = cfg["models"]["proposed"]
    r = load_result(cfg, prop)
    test_df = df.iloc[splits["test_idx"]]
    dev_df = df.iloc[splits["dev_idx"]]
    feature_cols = r.model.feature_columns
    # defaults and choices for the demo form come from the DEV data only
    defaults, choices = {}, {}
    raw_inputs = ["age", "gender", "race", "time_in_hospital", "num_lab_procedures", "num_procedures",
                  "num_medications", "number_outpatient", "number_emergency", "number_inpatient",
                  "number_diagnoses", "admission_type_id", "discharge_disposition_id", "admission_source_id",
                  "payer_code", "medical_specialty", "max_glu_serum", "A1Cresult", "change", "diabetesMed",
                  "diag_1", "diag_2", "diag_3"]
    from src.features.build_features import MEDICATIONS
    for c in raw_inputs + MEDICATIONS:
        col = dev_df[c]
        if pd.api.types.is_numeric_dtype(col):
            defaults[c] = int(col.median())
        else:
            defaults[c] = col.mode().iloc[0]
            choices[c] = list(col.value_counts().index[:40])
    # example patients for the live demo: highest, median and lowest predicted risk in the test set
    p = r.test_proba
    order = np.argsort(p)
    picks = {"High-risk example": order[-1], "Typical example": order[len(order) // 2], "Low-risk example": order[0]}
    examples = {k: test_df.iloc[i][raw_inputs + MEDICATIONS].to_dict() for k, i in picks.items()}
    bundle = {
        "model": r.model, "threshold": r.threshold, "feature_columns": feature_cols,
        "top_specialties": load_json(_p(cfg, "processed", "top_specialties.json")),
        "defaults": defaults, "choices": choices, "examples": examples, "raw_inputs": raw_inputs,
        "test_metrics": classification_metrics(test_df["target"].values, p, r.threshold),
        "config": cfg,
    }
    save_pickle(bundle, _p(cfg, "models", "final_model.joblib"))
    write_summary(cfg)
    log.info("Report | wrote results/summary.md and models/final_model.joblib")


# ---------------------------------------------------------------- extra: stability
def stage_stability(cfg):
    df, splits = load_dataset(cfg)
    table = run_stability(df, splits, cfg, _best_params(cfg))
    save_table(table, _p(cfg, "metrics", "fairness_stability.csv"))


STAGE_FUNCS = {
    "data": stage_data, "tune": stage_tune, "train": stage_train, "evaluate": stage_evaluate,
    "fairness": stage_fairness, "ablation": stage_ablation, "errors": stage_errors,
    "shap": stage_shap, "report": stage_report, "stability": stage_stability,
}
