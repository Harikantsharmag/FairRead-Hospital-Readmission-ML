# FairRead - Results Summary
_Generated 2026-12-02 22:35. Quick mode: False._

## 1. Data
- Raw: 101,766 encounters, 71,518 patients
- After cleaning: 99,340 encounters; positive rate 0.1139
- Dev / test rows: 79,473 / 19,867 (patient-grouped)

## 2. Design specification checklist
| ID | Specification | Met | Detail |
|---|---|---|---|
| SPEC-1 | ROC-AUC > baseline, p < 0.05 (Holm) | YES | CV AUC diff +0.0129, t-test p(Holm)=0.003112, DeLong p(Holm)=0.0007127 |
| SPEC-2 | Recall >= 0.60 | YES | test recall 0.622 at threshold 0.120 |
| SPEC-3 | PR-AUC, F1, precision, recall reported | YES | see test_metrics.csv |
| SPEC-4 | Recall gap <= 0.05 after mitigation (all attributes) | NO - explain in report | mitigated attribute 'race': ThresholdOptimizer gives 0.036 (no mitigation 0.188); other attributes with that method: gender 0.014, age_group 0.165 |
| SPEC-5 | Recall, precision, patients flagged change <= 5% | YES | within budget: ThresholdOptimizer, Group thresholds |
| SPEC-6 | Brier score + calibration curves overall and per group | YES | Brier 0.0960; max decile gap 0.011 |
| SPEC-7 | Pipeline re-runs from one command (fixed seeds) | YES | python run_pipeline.py (seed 42) |

## 3. Test-set performance
| label | cv_roc_auc_mean | roc_auc | pr_auc | recall | precision | f1 | brier | threshold | share_flagged |
|---|---|---|---|---|---|---|---|---|---|
| Logistic Regression (baseline) | 0.6643 | 0.6635 | 0.2111 | 0.6403 | 0.1677 | 0.2658 | 0.0967 | 0.1151 | 0.4348 |
| Random Forest | 0.6728 | 0.6668 | 0.2157 | 0.6929 | 0.1671 | 0.2693 | 0.0964 | 0.1123 | 0.4723 |
| XGBoost (proposed) | 0.6772 | 0.6728 | 0.222 | 0.6217 | 0.1788 | 0.2778 | 0.096 | 0.1196 | 0.396 |

## 4. Significance vs baseline (Holm-adjusted)
| model | vs | cv_mean_auc_diff | ttest_t | ttest_p | test_auc_model | test_auc_baseline | delong_z | delong_p | ttest_p_holm | delong_p_holm | significant_both_tests |
|---|---|---|---|---|---|---|---|---|---|---|---|
| random_forest | logistic_regression | 0.0085 | 7.6668 | 0.0016 | 0.6668 | 0.6635 | 1.057 | 0.2905 | 0.0031 | 0.2905 | False |
| xgboost | logistic_regression | 0.0129 | 7.6553 | 0.0016 | 0.6728 | 0.6635 | 3.5705 | 0.0004 | 0.0031 | 0.0007 | True |

## 5. Imbalance handling (dev, out-of-fold)
| method | cv_roc_auc | cv_pr_auc | recall | precision | share_flagged | train_seconds_per_fold |
|---|---|---|---|---|---|---|
| Class weights (primary) | 0.6772 | 0.2312 | 0.6151 | 0.1797 | 0.3899 | 6.12 |
| SMOTE-NC (comparison) | 0.6041 | 0.1568 | 0.6136 | 0.1461 | 0.4783 | 19.3 |
| No imbalance handling | 0.6771 | 0.2305 | 0.6094 | 0.1812 | 0.383 | 5.74 |

## 6. Ablation studies (dev, out-of-fold)
| id | change | cv_roc_auc | cv_pr_auc | threshold | recall | precision | share_flagged | eo_gap_race | eo_gap_gender | eo_gap_age_group | delta_cv_roc_auc |
|---|---|---|---|---|---|---|---|---|---|---|---|
| A0 | Full proposed system | 0.6772 | 0.2312 | 0.1196 | 0.6151 | 0.1797 | 0.3899 | 0.2528 | 0.0362 | 0.1522 | 0.0 |
| A1 | No imbalance handling | 0.6771 | 0.2305 | 0.1156 | 0.6094 | 0.1812 | 0.383 | 0.2493 | 0.0356 | 0.1608 | -0.0001 |
| A2 | No engineered features | 0.6784 | 0.2313 | 0.115 | 0.6223 | 0.1776 | 0.3991 | 0.2263 | 0.0342 | 0.1231 | 0.0012 |
| A3 | No demographic attributes | 0.6756 | 0.2294 | 0.1109 | 0.6466 | 0.1736 | 0.4241 | 0.2113 | 0.0456 | 0.1281 | -0.0016 |
| A5 | Default 0.5 threshold | 0.6772 | 0.2312 | 0.5 | 0.0119 | 0.5967 | 0.0023 | 0.0132 | 0.0081 | 0.1652 | 0.0 |
| A4 | No fairness mitigation (see fairness_mitigation_cost.csv; test set) |  |  |  | 0.6217 | 0.1788 | 0.396 | 0.1879 | 0.0081 | 0.1909 |  |

## 7. Leakage-sensitivity experiment
| split | cv_roc_auc | cv_roc_auc_sd | cv_pr_auc | val_rows_with_patient_in_train | roc_auc_inflation |
|---|---|---|---|---|---|
| Patient-grouped (correct) | 0.6772 | 0.008 | 0.2312 | 0.0 | 0.0 |
| Random row-level (leaky) | 0.6778 | 0.0024 | 0.2318 | 0.4128 | 0.0006 |

## 8. Fairness: equal-opportunity gaps (test)
| method | attribute | eo_gap | eo_gap_ci_low | eo_gap_ci_high | lowest_recall_group | highest_recall_group |
|---|---|---|---|---|---|---|
| No mitigation | race | 0.1879 | 0.0811 | 0.4103 | Unknown | Hispanic |
| No mitigation | gender | 0.0081 | 0.0008 | 0.0522 | Male | Female |
| No mitigation | age_group | 0.1909 | 0.0719 | 0.3284 | 30-60 | <=30 |
| Reweighing | race | 0.1411 | 0.0622 | 0.3593 | Other | Hispanic |
| Reweighing | gender | 0.0018 | 0.0006 | 0.0456 | Male | Female |
| Reweighing | age_group | 0.1781 | 0.0761 | 0.3121 | 30-60 | <=30 |
| ThresholdOptimizer | race | 0.0363 | 0.0499 | 0.2907 | Unknown | Caucasian |
| ThresholdOptimizer | gender | 0.0139 | 0.0009 | 0.0578 | Male | Female |
| ThresholdOptimizer | age_group | 0.1647 | 0.0674 | 0.3077 | 30-60 | <=30 |
| Group thresholds | race | 0.0798 | 0.0527 | 0.314 | Unknown | Hispanic |
| Group thresholds | gender | 0.0075 | 0.0009 | 0.0514 | Male | Female |
| Group thresholds | age_group | 0.1893 | 0.0731 | 0.3284 | 30-60 | <=30 |

_Note: the bootstrap gap (max - min of group recalls) is biased upwards when groups are small, so a confidence interval can sit above the point estimate. Read gaps together with group sizes (fairness_by_group.csv)._

## 9. Cost of mitigation (test)
| method | recall | precision | fpr | n_flagged | share_flagged | eo_gap_race | eo_gap_gender | eo_gap_age_group | rel_change_recall | rel_change_precision | rel_change_fpr | rel_change_n_flagged | spec5_cost_ok | spec4_all_gaps_ok | test_roc_auc |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| No mitigation | 0.6217 | 0.1788 | 0.367 | 7868 | 0.396 | 0.1879 | 0.0081 | 0.1909 | 0.0 | 0.0 | 0.0 | 0.0 | True | False | 0.6728 |
| Reweighing | 0.6421 | 0.1736 | 0.393 | 8372 | 0.4214 | 0.1411 | 0.0018 | 0.1781 | 0.0327 | -0.0295 | 0.0709 | 0.0641 | False | False | 0.6731 |
| ThresholdOptimizer | 0.6248 | 0.1772 | 0.373 | 7980 | 0.4017 | 0.0363 | 0.0139 | 0.1647 | 0.005 | -0.0091 | 0.0163 | 0.0142 | True | False |  |
| Group thresholds | 0.6262 | 0.1766 | 0.3753 | 8024 | 0.4039 | 0.0798 | 0.0075 | 0.1893 | 0.0071 | -0.0125 | 0.0226 | 0.0198 | True | False | 0.6728 |

## 10. Failure modes (error analysis)
- prior_inpatient_visits = 0: misses 67% of readmissions (+29% vs overall), n=13,177, positives=1,127, mean predicted risk 0.086 vs actual rate 0.086.
- discharged_home = Home: misses 57% of readmissions (+19% vs overall), n=11,991, positives=1,121, mean predicted risk 0.094 vs actual rate 0.093.
- race = Unknown: misses 51% of readmissions (+14% vs overall), n=463, positives=37, mean predicted risk 0.083 vs actual rate 0.080.
- length_of_stay = 1-3 days: misses 48% of readmissions (+10% vs overall), n=9,636, positives=931, mean predicted risk 0.100 vs actual rate 0.097.
- primary_diagnosis = Neoplasms: misses 47% of readmissions (+9% vs overall), n=611, positives=72, mean predicted risk 0.103 vs actual rate 0.118.
- hba1c_tested = Tested: misses 47% of readmissions (+9% vs overall), n=3,322, positives=312, mean predicted risk 0.102 vs actual rate 0.094.
- race = Other: misses 47% of readmissions (+9% vs overall), n=442, positives=45, mean predicted risk 0.098 vs actual rate 0.102.
- primary_diagnosis = Respiratory: misses 46% of readmissions (+8% vs overall), n=2,892, positives=287, mean predicted risk 0.105 vs actual rate 0.099.
- age_group = 30-60: misses 44% of readmissions (+6% vs overall), n=6,082, positives=626, mean predicted risk 0.104 vs actual rate 0.103.

## 11. Top SHAP features
| feature | label | mean_abs_shap |
|---|---|---|
| number_inpatient | Prior inpatient visits | 0.2168 |
| discharge_disposition_id | Discharge destination | 0.2125 |
| service_utilization | Total prior visits | 0.1112 |
| payer_code | Payer (insurance) code | 0.0608 |
| diag_1_group | Primary diagnosis | 0.059 |
| number_diagnoses | Number of diagnoses | 0.0537 |
| age_years | Age | 0.0513 |
| time_in_hospital | Days in hospital | 0.0403 |
| num_lab_procedures | Number of lab tests | 0.0391 |
| specialty_grouped | Admitting specialty | 0.037 |
