<p align="center">
  <img src="assets/banner.png" alt="FairRead: fair and explainable machine learning for 30-day hospital readmission prediction in diabetic patients" width="100%">
</p>

<h1 align="center">FairRead: Fair &amp; Explainable Hospital Readmission Prediction</h1>

<p align="center">
  <a href="https://harikantsharmag.github.io/FairRead-Hospital-Readmission-ML/"><img alt="Live preview" src="https://img.shields.io/badge/Live_preview-Open_the_project_site-2ea44f?style=for-the-badge"></a>
</p>

<p align="center">
  A machine learning engineering project by <b>Harikant Sharma</b> and <b>Aastha Mistry</b>
</p>

<p align="center">
  <b>A fairness-aware machine learning system that predicts 30-day hospital readmission for diabetic patients,<br>
  explains every prediction with SHAP, and audits and reduces bias across race, gender and age.</b>
</p>

<p align="center">
  <img alt="Python" src="https://img.shields.io/badge/Python-3.13-3776AB?logo=python&logoColor=white">
  <img alt="scikit-learn" src="https://img.shields.io/badge/scikit--learn-ML%20pipeline-F7931E?logo=scikitlearn&logoColor=white">
  <img alt="XGBoost" src="https://img.shields.io/badge/XGBoost-proposed%20model-1F7A70">
  <img alt="SHAP" src="https://img.shields.io/badge/SHAP-explainability-B9531A">
  <img alt="Fairlearn" src="https://img.shields.io/badge/Fairlearn-fairness%20audit-14233A">
  <img alt="Streamlit" src="https://img.shields.io/badge/Streamlit-demo%20app-FF4B4B?logo=streamlit&logoColor=white">
  <img alt="Tests" src="https://img.shields.io/badge/tests-19%20passing-2EA44F">
  <img alt="License" src="https://img.shields.io/badge/license-MIT-lightgrey">
</p>

<p align="center">
  <a href="#overview">Overview</a> ·
  <a href="#results-at-a-glance">Results</a> ·
  <a href="#system-pipeline">Pipeline</a> ·
  <a href="#fairness-audit-and-mitigation">Fairness</a> ·
  <a href="#explainability-shap">Explainability</a> ·
  <a href="#streamlit-demo-app">Demo app</a> ·
  <a href="#quick-start">Quick start</a> ·
  <a href="#project-structure">Structure</a> ·
  <a href="#team">Team</a>
</p>

> **⚠️ Educational research prototype.** FairRead is a course project built on a public, de-identified research dataset.
> It is **not** a clinically validated tool and must not be used for real patient care decisions.

---

## Overview

When a patient with diabetes returns to hospital within 30 days of discharge, it often means something in their care or follow-up was missed. If hospitals could tell **at discharge** which patients are most likely to come back, they could plan extra follow-up for those patients.

**FairRead** is an end-to-end machine learning project that does this on the **UCI Diabetes 130-US Hospitals dataset (1999–2008)**, with three goals that go beyond plain accuracy:

| Goal | What FairRead does |
|---|---|
| **Predict well** | Compares Logistic Regression (baseline), Random Forest and **XGBoost (proposed)** with patient-grouped cross-validation, Optuna tuning, isotonic calibration and a recall-targeted decision threshold. |
| **Explain itself** | Uses SHAP to show which factors drive the risk score: overall, for each patient, and for each demographic group. |
| **Treat groups fairly** | Measures recall (equal opportunity) across race, gender and age with bootstrap confidence intervals, then tests three bias-mitigation methods and reports what each one costs. |

### Key features

- 🧹 **Leakage-safe data pipeline**: removes expired and hospice discharges, and splits by **patient** (not by row), so the same person never appears in both training and test data.
- 🧠 **Three core models plus two optional ones**: Logistic Regression, Random Forest, XGBoost, MLP and LightGBM, all in one configurable registry.
- 📈 **Rigorous evaluation**: ROC-AUC, PR-AUC, recall, precision, F1, Brier score and calibration curves, with a **Nadeau–Bengio corrected t-test**, a **DeLong test** and **Holm correction** for statistical significance.
- ⚖️ **Fairness module**: Fairlearn audit, Kamiran–Calders reweighing, Fairlearn ThresholdOptimizer and group-specific thresholds, plus a cost-of-mitigation table.
- 🔍 **Explainability**: SHAP TreeExplainer, with one-hot features summed back to the original clinical variables.
- 🧪 **Ablation studies, a leakage-sensitivity experiment and error analysis**: shows which parts of the system matter and where the model fails.
- 🖥️ **Interactive Streamlit app**: patient risk prediction with an explanation, a fairness dashboard and stress tests.
- ♻️ **Reproducible**: one command runs the whole pipeline with fixed seeds, and 19 automated tests check it.

---

## Results at a glance

All results below come from a **20% patient-level hold-out test set** (19,867 encounters, 13,951 patients, 2,263 readmissions) that was never used to train or tune a model or to choose a threshold. Every number is in [`results/`](results/summary.md), so you can check it.

<table>
<tr>
<td align="center"><h3>0.673</h3>Test ROC-AUC<br><sub>XGBoost</sub></td>
<td align="center"><h3>0.622</h3>Recall at chosen threshold<br><sub>target ≥ 0.60</sub></td>
<td align="center"><h3>0.18 → 0.08</h3>Race recall gap<br><sub>typical of 10 training runs</sub></td>
<td align="center"><h3>0.011</h3>Max calibration error<br><sub>per risk decile</sub></td>
</tr>
</table>

### Model comparison (test set)

| Model | CV ROC-AUC | Test ROC-AUC | PR-AUC | Recall | Precision | F1 | Brier | Patients flagged |
|---|---|---|---|---|---|---|---|---|
| Logistic Regression (baseline) | 0.664 | 0.664 | 0.211 | 0.640 | 0.168 | 0.266 | 0.0967 | 43.5% |
| Random Forest | 0.673 | 0.667 | 0.216 | 0.693 | 0.167 | 0.269 | 0.0964 | 47.2% |
| **XGBoost (proposed)** | **0.677** | **0.673** | **0.222** | 0.622 | **0.179** | **0.278** | **0.0960** | **39.6%** |

**Is XGBoost really better than the baseline?** Yes. Its improvement over Logistic Regression is statistically significant on both tests: corrected resampled t-test p = 0.003 and DeLong p < 0.001, after Holm correction. Random Forest's improvement does **not** pass the DeLong test (p = 0.29).

The positive class is only **11.4%** of encounters, so precision is naturally low. The threshold is set to catch at least 60% of readmissions; the default 0.5 threshold would catch only 1.2% (see ablation A5).

<p align="center">
  <img src="results/figures/roc_pr_curves.png" alt="ROC and precision-recall curves for Logistic Regression, Random Forest and XGBoost on the hospital readmission test set" width="100%">
</p>

<p align="center">
  <img src="results/figures/calibration_all_models.png" alt="Calibration curves showing predicted versus observed readmission rates for each model" width="49%">
  <img src="results/figures/threshold_tradeoff.png" alt="Recall, precision and share of patients flagged at different decision thresholds" width="49%">
</p>

### Design specifications

| ID | Specification | Result |
|---|---|---|
| SPEC‑1 | ROC-AUC above baseline, p < 0.05 (Holm) | ✅ Met (+0.0129 CV AUC; both tests significant) |
| SPEC‑2 | Recall ≥ 0.60 at the selected threshold | ✅ Met (0.622 at threshold 0.120) |
| SPEC‑3 | PR-AUC, F1, precision and recall reported for all models | ✅ Met |
| SPEC‑4 | Recall gap ≤ 0.05 after mitigation, with bootstrap CIs | ❌ Not met for every group (gender ✅; race narrows to about 0.08 but only sometimes reaches 0.05; age does not improve) |
| SPEC‑5 | Recall, precision and patients flagged change ≤ 5% after mitigation | ✅ Met (group thresholds: within 2%) |
| SPEC‑6 | Brier score and calibration curves, overall and per group | ✅ Met (Brier 0.0960) |
| SPEC‑7 | Whole pipeline re-runs from one command with identical results | ✅ On the same computer. A different computer moves the main scores by less than 0.001 and the race gap by more (see [How stable is the race gap?](#how-stable-is-the-race-gap)) |

---

## System pipeline

<p align="center">
  <img src="assets/pipeline.png" alt="FairRead machine learning pipeline: data source, preprocessing, feature engineering, model training, decision layer, evaluation, fairness module, explainability and demo interface" width="100%">
</p>

| Stage | What happens | Code |
|---|---|---|
| `data` | Load the CSV, remove expired and hospice discharges, build the target (`readmitted < 30 days` = 1), patient-grouped split | `src/data/` |
| `tune` | Optuna TPE search on 3 patient-grouped folds of the development set | `src/models/tune.py` |
| `train` | 5-fold out-of-fold predictions, isotonic calibration, threshold for recall ≥ 0.60, final fit | `src/models/train.py`, `threshold.py` |
| `evaluate` | Test metrics, corrected t-test, DeLong, Holm, ROC/PR and calibration plots | `src/evaluation/` |
| `fairness` | Per-group metrics with bootstrap CIs; reweighing, ThresholdOptimizer, group thresholds | `src/fairness/` |
| `ablation` | A0–A5 ablations, imbalance comparison (class weights vs SMOTE-NC), leakage experiment | `src/evaluation/ablation.py`, `leakage_test.py` |
| `errors` | Miss rate by diagnosis, age, length of stay, prior visits and more | `src/evaluation/error_analysis.py` |
| `shap` | Global, per-patient and per-group SHAP explanations | `src/explain/` |
| `report` | Writes `results/summary.md` and the model bundle used by the demo | `src/report.py` |

### Feature engineering

- **ICD-9 diagnosis grouping** into 9 clinical categories (Circulatory, Respiratory, Digestive, Diabetes, Injury, Musculoskeletal, Genitourinary, Neoplasms, Other), following Strack et al. (2014).
- **Service utilisation**: outpatient + emergency + inpatient visits in the previous year.
- **Medication activity**: the number of diabetes medications used and changed during the stay.
- **Admitting specialty**: the most common specialties kept, and the rest grouped as "Other".

### Engineering decisions we tested, not assumed

| Question | Experiment | Finding |
|---|---|---|
| Class weights or SMOTE-NC for imbalance? | Same model, out-of-fold | Class weights: CV AUC **0.677** vs SMOTE-NC **0.604**, and SMOTE-NC was 3× slower. Weights and no weights score the same (0.677) once the threshold is chosen for recall |
| Do engineered features help? | Ablation A2 | No gain (AUC is 0.0012 higher without them), so kept for interpretability |
| Do demographic features drive accuracy? | Ablation A3 | Removing them costs only 0.0016 AUC |
| What if we use the default 0.5 threshold? | Ablation A5 | Recall falls to **0.012**: the model would miss almost every readmission |
| Does row-level splitting leak information? | Leakage-sensitivity experiment | 41% of validation rows shared a patient with training, yet AUC rose by only 0.0006: little inflation here, but grouped splitting is still the correct design |

---

## Fairness audit and mitigation

We measure **equal opportunity**: among patients who really were readmitted, does the model catch them at the same rate in every group? The **gap** is the highest group recall minus the lowest.

One full run (the one saved in `results/`):

| Attribute | Gap before | After reweighing | After ThresholdOptimizer | After group thresholds |
|---|---|---|---|---|
| Race | 0.188 | 0.141 | **0.036** | 0.080 |
| Gender | 0.008 | 0.002 | 0.014 | 0.008 |
| Age group | 0.191 | 0.178 | 0.165 | 0.189 |

**Cost:** ThresholdOptimizer and group thresholds each changed recall, precision and patients flagged by 2% or less. Reweighing flagged 6.4% more patients, which is over the 5% budget.

### How stable is the race gap?

The three smallest race groups have only 37 to 45 readmitted patients in the test set. If a few of them cross the cut-off, the gap moves a lot. So we trained the same model 10 times, changing only the random seed:

| Race recall gap over 10 runs | Lowest | Middle | Highest | Runs at or under 0.05 |
|---|---|---|---|---|
| No mitigation | 0.119 | **0.184** | 0.242 | 0 of 10 |
| ThresholdOptimizer | 0.008 | **0.079** | 0.160 | 3 of 10 |
| Group thresholds | 0.057 | **0.078** | 0.134 | 0 of 10 |

Both methods narrowed the race gap in **every** run, but neither reliably reached the 0.05 target. One run is not enough to pick a winner. The course report was written before this check and quotes an earlier run (0.140 to 0.044); its Section 5.11 explains why single runs differ.

Repeat it with `python run_pipeline.py --stages stability` (about 10 minutes, after a full run).

<p align="center">
  <img src="results/figures/fairness_mitigation.png" alt="Equal-opportunity recall gaps before and after bias mitigation by race, gender and age group" width="80%">
</p>

> **Honest limitation:** the methods above only target race, and none of them closed the age gap. Small groups also make the bootstrap intervals wide (race: 0.081 to 0.410 before mitigation), so read the gaps together with group sizes.

---

## Explainability (SHAP)

The top five drivers of predicted readmission risk:

| Rank | Feature | Mean \|SHAP\| |
|---|---|---|
| 1 | Prior inpatient visits | 0.217 |
| 2 | Discharge destination | 0.212 |
| 3 | Total prior visits (service utilisation) | 0.111 |
| 4 | Payer (insurance) code | 0.061 |
| 5 | Primary diagnosis group | 0.059 |

<p align="center">
  <img src="results/figures/shap_global_importance.png" alt="SHAP global feature importance for the XGBoost readmission model" width="80%">
</p>

<p align="center">
  <img src="results/figures/shap_local_example.png" alt="SHAP waterfall explanation for a single patient's readmission risk" width="80%">
</p>

### Where the model fails

The model depends heavily on a patient's history. It misses **67% of readmissions among patients with no prior inpatient visits**, compared with **13%** for patients with 1–2 prior visits and none of the 357 readmissions among those with 3 or more. First-time patients are therefore the main blind spot, and the most important target for future work.

---

## Streamlit demo app

The [project site](https://harikantsharmag.github.io/FairRead-Hospital-Readmission-ML/) shows the results online. The Streamlit app runs on your own computer (see [Quick start](#quick-start)) and has three pages: **Patient risk** (prediction with a SHAP explanation), **Fairness dashboard** and **Stress tests** (missing values, extreme inputs, unseen categories).

<p align="center">
  <img src="assets/demo_prediction.png" alt="FairRead Streamlit demo showing a patient's readmission risk score and SHAP explanation" width="75%">
</p>

<p align="center">
  <img src="assets/demo_fairness.png" alt="FairRead fairness dashboard comparing recall across demographic groups" width="49%">
  <img src="assets/demo_stress.png" alt="FairRead stress-test page checking model behaviour on edge cases" width="49%">
</p>

---

## Quick start

**1. Clone the repository and install the requirements**

```bash
git clone https://github.com/Harikantsharmag/FairRead-Hospital-Readmission-ML.git
cd FairRead-Hospital-Readmission-ML
python -m venv .venv
# Windows:        .venv\Scripts\activate
# macOS / Linux:  source .venv/bin/activate
pip install -r requirements.txt
```

**2. Get the data:** download `diabetic_data.csv` from the [UCI Machine Learning Repository](https://archive.ics.uci.edu/dataset/296/diabetes-130-us-hospitals-for-years-1999-2008) and put it in `data/raw/`.

**3. Run the pipeline**

```bash
pytest                                   # 19 automated checks (~10 s)
python run_pipeline.py --quick           # fast check run (~5 min), saved to results/quick/
python run_pipeline.py                   # full run with tuning (~30–90 min)
streamlit run app/streamlit_app.py       # launch the demo
```

**Useful options:**

```bash
python run_pipeline.py --stages fairness,shap    # re-run selected stages
python run_pipeline.py --from-stage evaluate     # re-run from a stage onwards
python run_pipeline.py --skip-tuning             # use default hyperparameters
```

Every setting (seed, thresholds, group sizes, tuning budget) is in [`configs/config.yaml`](configs/config.yaml). All key numbers and the SPEC checklist are written to `results/summary.md`.

---

## Project structure

```
FairRead-Hospital-Readmission-ML/
├── run_pipeline.py          # one command runs all 9 main stages
├── configs/config.yaml      # every setting in one place
├── src/
│   ├── data/                # load, clean, patient-grouped split
│   ├── features/            # ICD-9 grouping, engineered features, preprocessing
│   ├── models/              # LR, RF, XGBoost, MLP, LightGBM, tuning, calibration, threshold
│   ├── evaluation/          # metrics, significance tests, plots, ablation, leakage, error analysis
│   ├── fairness/            # audit and mitigation
│   ├── explain/             # SHAP
│   ├── inference.py         # single-patient prediction for the demo
│   ├── pipeline_stages.py   # the 9 pipeline stages
│   └── report.py            # writes results/summary.md
├── app/                     # Streamlit demo (3 pages)
├── notebooks/               # EDA and results review
├── tests/                   # pytest suite (synthetic data)
├── results/                 # metrics tables and figures
├── assets/                  # README images
└── docs/                    # proposal, report, presentation
```

---

## Dataset

**Diabetes 130-US Hospitals for Years 1999–2008** (Strack et al., 2014), from the UCI Machine Learning Repository under a CC BY 4.0 licence. It covers 101,766 de-identified inpatient encounters with diabetic patients across 130 US hospitals and about 50 attributes.

After cleaning, **99,340 encounters** remain, with an **11.4%** 30-day readmission rate. The raw data is not stored in this repository.

## Ethics and limitations

- **Not for clinical use.** The data is from 1999–2008, from US hospitals only, and the model's AUC (0.67) is moderate.
- **Bias can come from the data.** Recorded race, missing values and payer codes reflect historical care patterns. Payer code is a top-5 feature, which may act as a proxy for socioeconomic status.
- **Fairness is a trade-off.** Separate thresholds narrow the race gap but treat groups with different cut-offs, which needs clinical and ethical review before any real use.
- **Blind spot.** First-time patients with no history are poorly predicted.

---

## Team

Built by **Harikant Sharma** ([GitHub](https://github.com/Harikantsharmag), [LinkedIn](https://www.linkedin.com/in/harikant-sharma-a05b2a240/), [portfolio](https://harikant.net)) and **Aastha Mistry** for **Machine Learning (IENG-4020)** at **Humber Polytechnic**, Toronto, Canada. Supervised by Prof. Weijing Ma, Ph.D., P.Eng. Fall 2026.

## References

1. B. Strack et al., "Impact of HbA1c measurement on hospital readmission rates: Analysis of 70,000 clinical database patient records," *BioMed Research International*, 2014, Art. 781670.
2. T. Chen and C. Guestrin, "XGBoost: A scalable tree boosting system," in *Proc. KDD*, 2016.
3. M. Hardt, E. Price and N. Srebro, "Equality of opportunity in supervised learning," in *Proc. NeurIPS*, 2016.
4. F. Kamiran and T. Calders, "Data preprocessing techniques for classification without discrimination," *Knowledge and Information Systems*, 33(1), 2012.
5. S. Lundberg and S.-I. Lee, "A unified approach to interpreting model predictions," in *Proc. NeurIPS*, 2017.
6. C. Nadeau and Y. Bengio, "Inference for the generalization error," *Machine Learning*, 52(3), 2003.
7. E. DeLong, D. DeLong and D. Clarke-Pearson, "Comparing the areas under two or more correlated ROC curves," *Biometrics*, 44(3), 1988.
8. H. Weerts et al., "Fairlearn: Assessing and improving fairness of AI systems," *JMLR*, 24(257), 2023.

## Citation

If this project helps your work, please cite it using the **"Cite this repository"** button on the right (from [`CITATION.cff`](CITATION.cff)).

## License

The code is released under the [MIT License](LICENSE). The dataset belongs to its original authors (CC BY 4.0).

<!-- If your course AI-tool policy requires a disclosure, add it here, for example:
## Acknowledgements
Parts of the code and documentation were drafted with help from an AI assistant and were reviewed, run and tested by the team.
-->

<p align="center"><sub><b>Keywords:</b> machine learning project · hospital readmission prediction · diabetes · healthcare AI · fairness in machine learning · explainable AI · XGBoost · SHAP · Fairlearn · Streamlit · scikit-learn · responsible AI · Humber Polytechnic student project</sub></p>
