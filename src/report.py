"""Write results/summary.md: every key number in one place, plus the SPEC checklist.

Owner: Both. Use this file when writing the Results section of the report.
"""
import json
import os
from datetime import datetime

import pandas as pd


def _read(cfg, name):
    p = os.path.join(cfg["paths"]["metrics"], name)
    return pd.read_csv(p) if os.path.exists(p) else None


def _md(df, cols=None, digits=4):
    if df is None or len(df) == 0:
        return "_not available - run the stage first_\n"
    d = df[cols] if cols else df
    d = d.copy()
    for c in d.columns:
        if pd.api.types.is_float_dtype(d[c]):
            d[c] = d[c].round(digits)
    header = "| " + " | ".join(map(str, d.columns)) + " |"
    sep = "|" + "|".join("---" for _ in d.columns) + "|"
    rows = ["| " + " | ".join("" if pd.isna(v) else str(v) for v in r) + " |" for r in d.itertuples(index=False)]
    return "\n".join([header, sep] + rows) + "\n"


def write_summary(cfg):
    m = cfg["paths"]["metrics"]
    eda_path = os.path.join(m, "eda_summary.json")
    eda = {}
    if os.path.exists(eda_path):
        with open(eda_path, encoding="utf-8") as f:
            eda = json.load(f)
    test = _read(cfg, "test_metrics.csv")
    sig = _read(cfg, "significance_tests.csv")
    cost = _read(cfg, "fairness_mitigation_cost.csv")
    gaps = _read(cfg, "fairness_gaps.csv")
    abl = _read(cfg, "ablation.csv")
    leak = _read(cfg, "leakage_sensitivity.csv")
    imb = _read(cfg, "imbalance_comparison.csv")
    shap_imp = _read(cfg, "shap_global_importance.csv")
    calib = _read(cfg, "calibration_test_proposed.csv")
    prop = cfg["models"]["proposed"]
    fcfg = cfg["fairness"]

    # ---------------- SPEC checklist
    specs = []
    if sig is not None and len(sig):
        s = sig[sig.model == prop]
        ok = bool(s["significant_both_tests"].iloc[0]) if len(s) else False
        detail = (f"CV AUC diff {s['cv_mean_auc_diff'].iloc[0]:+.4f}, t-test p(Holm)={s['ttest_p_holm'].iloc[0]:.4g}, "
                  f"DeLong p(Holm)={s['delong_p_holm'].iloc[0]:.4g}") if len(s) else ""
        specs.append(("SPEC-1", "ROC-AUC > baseline, p < 0.05 (Holm)", ok, detail))
    if test is not None:
        t = test[test.model == prop].iloc[0]
        specs.append(("SPEC-2", f"Recall >= {cfg['threshold']['target_recall']:.2f}",
                      t["recall"] >= cfg["threshold"]["target_recall"], f"test recall {t['recall']:.3f} at threshold {t['threshold']:.3f}"))
        specs.append(("SPEC-3", "PR-AUC, F1, precision, recall reported", True, "see test_metrics.csv"))
    if gaps is not None:
        attr = fcfg["mitigation_attribute"]
        best = gaps.groupby("method")["eo_gap"].max().sort_values()
        g_attr = gaps[gaps.attribute == attr].set_index("method")["eo_gap"].sort_values()
        others = gaps[(gaps.method == g_attr.index[0]) & (gaps.attribute != attr)]
        detail = (f"mitigated attribute '{attr}': {g_attr.index[0]} gives {g_attr.iloc[0]:.3f} "
                  f"(no mitigation {g_attr.get('No mitigation', float('nan')):.3f}); other attributes with that method: "
                  + ", ".join(f"{r.attribute} {r.eo_gap:.3f}" for r in others.itertuples()))
        specs.append(("SPEC-4", f"Recall gap <= {fcfg['max_recall_gap']} after mitigation (all attributes)",
                      best.iloc[0] <= fcfg["max_recall_gap"], detail))
    if cost is not None:
        ok_methods = list(cost.loc[(cost.method != "No mitigation") & cost.spec5_cost_ok, "method"])
        specs.append(("SPEC-5", f"Recall, precision, patients flagged change <= {fcfg['max_cost_change']:.0%}",
                      len(ok_methods) > 0, "within budget: " + (", ".join(ok_methods) or "none")))
    if calib is not None and test is not None:
        specs.append(("SPEC-6", "Brier score + calibration curves overall and per group", True,
                      f"Brier {test[test.model == prop]['brier'].iloc[0]:.4f}; max decile gap {calib['abs_gap'].max():.3f}"))
    specs.append(("SPEC-7", "Pipeline re-runs from one command (fixed seeds)", True,
                  f"python run_pipeline.py (seed {cfg['project']['random_seed']})"))
    spec_df = pd.DataFrame(specs, columns=["ID", "Specification", "Met", "Detail"])
    spec_df["Met"] = spec_df["Met"].map({True: "YES", False: "NO - explain in report"})

    lines = [
        "# FairRead - Results Summary",
        f"_Generated {datetime.now():%Y-%m-%d %H:%M}. Quick mode: {cfg['project'].get('quick', False)}._\n",
        "## 1. Data",
        f"- Raw: {eda.get('raw_rows', '?'):,} encounters, {eda.get('raw_patients', '?'):,} patients" if eda else "",
        f"- After cleaning: {eda.get('clean_rows', '?'):,} encounters; positive rate {eda.get('positive_rate_clean', 0):.4f}" if eda else "",
        f"- Dev / test rows: {eda.get('dev_rows', '?'):,} / {eda.get('test_rows', '?'):,} (patient-grouped)\n" if eda else "",
        "## 2. Design specification checklist", _md(spec_df),
        "## 3. Test-set performance", _md(test, ["label", "cv_roc_auc_mean", "roc_auc", "pr_auc", "recall", "precision",
                                                "f1", "brier", "threshold", "share_flagged"]),
        "## 4. Significance vs baseline (Holm-adjusted)", _md(sig),
        "## 5. Imbalance handling (dev, out-of-fold)", _md(imb),
        "## 6. Ablation studies (dev, out-of-fold)", _md(abl, [c for c in (abl.columns if abl is not None else [])
                                                               if not c.startswith("delta_") or c == "delta_cv_roc_auc"]),
        "## 7. Leakage-sensitivity experiment", _md(leak),
        "## 8. Fairness: equal-opportunity gaps (test)", _md(gaps, ["method", "attribute", "eo_gap", "eo_gap_ci_low",
                                                                    "eo_gap_ci_high", "lowest_recall_group", "highest_recall_group"]),
        ("_Note: the bootstrap gap (max - min of group recalls) is biased upwards when groups are small, so a "
         "confidence interval can sit above the point estimate. Read gaps together with group sizes "
         "(fairness_by_group.csv)._\n"),
        "## 9. Cost of mitigation (test)", _md(cost),
        "## 10. Failure modes (error analysis)",
    ]
    fm = os.path.join(m, "failure_modes.txt")
    if os.path.exists(fm):
        with open(fm, encoding="utf-8") as f:
            lines += [f"- {line}" for line in f.read().splitlines()]
    lines += ["", "## 11. Top SHAP features", _md(shap_imp.head(10) if shap_imp is not None else None)]
    out = os.path.join(os.path.dirname(m.rstrip("/")), "summary.md")
    with open(out, "w", encoding="utf-8") as f:
        f.write("\n".join(line for line in lines if line is not None))
    return out
