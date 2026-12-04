import json, joblib, numpy as np, pandas as pd
M='results/metrics/'
x=joblib.load('models/result_xgboost.joblib'); s=joblib.load('data/processed/splits.joblib'); d=joblib.load('data/processed/dataset.joblib')
yt=d['target'].values[s['test_idx']]; pt=x.test_proba
ths=np.round(np.linspace(0.02,0.40,39),3)
sweep=[[float(t), float((pt[yt==1]>=t).mean()), float(yt[pt>=t].mean()) if (pt>=t).any() else None, float((pt>=t).mean())] for t in ths]
tm=pd.read_csv(M+'test_metrics.csv'); cv=pd.read_csv(M+'cv_fold_scores.csv'); cal=pd.read_csv(M+'calibration_test_proposed.csv')
tr=pd.read_csv(M+'tuning_trials_xgboost.csv'); eda=json.load(open(M+'eda_summary.json')); st=json.load(open('/home/claude/web2/data/stats.json'))
fg=pd.read_csv(M+'fairness_gaps.csv'); cost=pd.read_csv(M+'fairness_mitigation_cost.csv'); ab=pd.read_csv(M+'ablation.csv'); imb=pd.read_csv(M+'imbalance_comparison.csv'); lk=pd.read_csv(M+'leakage_sensitivity.csv'); sig=pd.read_csv(M+'significance_tests.csv')
out={
 'eda':{k:eda[k] for k in ['raw_rows','raw_patients','clean_rows','clean_patients','positive_rate_clean','dev_rows','test_rows','missing_pct_raw']},
 'clean':pd.read_csv(M+'cleaning_steps.csv').to_dict('records'),
 'models':tm[['model','label','cv_roc_auc_mean','cv_roc_auc_sd','roc_auc','pr_auc','precision','recall','f1','brier','threshold','share_flagged','tp','fp','fn','tn']].to_dict('records'),
 'folds':{m:cv[cv.model==m].roc_auc.round(4).tolist() for m in ['logistic_regression','random_forest','xgboost']},
 'sig':sig.to_dict('records'),
 'cal':cal.round(4).values.tolist(),
 'trials':tr.value.round(4).tolist(),
 'sweep':sweep,
 'fair':fg.round(4).to_dict('records'),
 'cost':cost[['method','recall','precision','share_flagged','eo_gap_race','rel_change_recall','rel_change_n_flagged']].round(4).to_dict('records'),
 'ablation':ab[['id','change','cv_roc_auc','recall','share_flagged','delta_cv_roc_auc']].round(4).to_dict('records'),
 'imbalance':imb.round(4).to_dict('records'),
 'leak':lk.round(6).to_dict('records'),
 'diag':st['diag'],'race':st['race'],'shap':st['shap'],'fnr_inp':st['fnr_by_inpatient'],'pos_inp':st['pos_by_inpatient'],
 'dev_patients':st['dev_patients'],'test_patients':st['test_patients'],'roc':st['roc']
}
import math
def clean(o):
    if isinstance(o,float): return None if math.isnan(o) else o
    if isinstance(o,dict): return {k:clean(v) for k,v in o.items()}
    if isinstance(o,list): return [clean(v) for v in o]
    return o
json.dump(clean(out), open('/home/claude/web3/hud.json','w'), separators=(',',':'))
print(len(open('/home/claude/web3/hud.json').read()), 'bytes'); print(sweep[::6]); print(out['trials'][:5], max(out['trials']))
