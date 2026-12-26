"""
FairRead demo - main page: enter a patient, get a calibrated 30-day readmission
risk, a HIGH/LOW flag and a SHAP explanation of why.

Run from the project folder:   streamlit run app/streamlit_app.py
Owner: Harikant Sharma
"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
os.chdir(ROOT)

import joblib
import matplotlib.pyplot as plt
import streamlit as st

from src.explain.shap_explain import ShapExplainer, plot_local_waterfall
from src.inference import predict_patient, risk_band

st.set_page_config(page_title="FairRead", page_icon=None, layout="wide")
BUNDLE_PATH = os.path.join(ROOT, "models", "final_model.joblib")


@st.cache_resource
def load_bundle():
    return joblib.load(BUNDLE_PATH)


@st.cache_resource
def load_explainer(_bundle):
    return ShapExplainer(_bundle["model"])


st.title("FairRead: 30-Day Readmission Risk")
st.warning("Educational research prototype. Not a clinically validated tool. "
           "Do not use for real patient decisions.")

if not os.path.exists(BUNDLE_PATH):
    st.error("No trained model found. Run `python run_pipeline.py` first.")
    st.stop()

bundle = load_bundle()
explainer = load_explainer(bundle)
D, C = bundle["defaults"], bundle["choices"]
thr = bundle["threshold"]

# ---------------- sidebar: preset patients
st.sidebar.header("Start from")
preset = st.sidebar.radio("Patient profile", ["Typical (most common values)"] + list(bundle["examples"].keys()))
base = dict(D) if preset.startswith("Typical") else {**D, **bundle["examples"][preset]}
st.sidebar.caption(f"Decision threshold: {thr:.3f} (chosen for recall >= "
                   f"{bundle['config']['threshold']['target_recall']:.2f})")
tm = bundle["test_metrics"]
st.sidebar.caption(f"Test set: ROC-AUC {tm['roc_auc']:.3f} | recall {tm['recall']:.2f} | precision {tm['precision']:.2f}")


def sel(label, col, key):
    opts = list(C.get(col, [base[col]]))
    if base[col] not in opts:
        opts = [base[col]] + opts
    return st.selectbox(label, opts, index=opts.index(base[col]), key=f"{key}_{preset}")


def num(label, col, lo, hi, key):
    return st.number_input(label, min_value=lo, max_value=hi, value=int(base[col]), step=1, key=f"{key}_{preset}")


with st.form("patient"):
    st.subheader("Patient details at discharge")
    c1, c2, c3 = st.columns(3)
    with c1:
        st.markdown("**Demographics**")
        age_opts = [f"[{a}-{a + 10})" for a in range(0, 100, 10)]
        age = st.selectbox("Age band", age_opts, index=age_opts.index(base["age"]), key=f"age_{preset}")
        gender = sel("Gender", "gender", "g")
        race = sel("Race", "race", "r")
        payer = sel("Payer code", "payer_code", "p")
    with c2:
        st.markdown("**This hospital stay**")
        los = num("Days in hospital", "time_in_hospital", 1, 14, "los")
        labs = num("Number of lab tests", "num_lab_procedures", 0, 150, "lab")
        procs = num("Number of procedures", "num_procedures", 0, 10, "proc")
        meds = num("Number of medications", "num_medications", 0, 100, "med")
        ndiag = num("Number of diagnoses", "number_diagnoses", 1, 16, "nd")
        a1c = sel("HbA1c result", "A1Cresult", "a1c")
        glu = sel("Glucose serum test", "max_glu_serum", "glu")
    with c3:
        st.markdown("**History and discharge**")
        inp = num("Inpatient visits (past year)", "number_inpatient", 0, 25, "inp")
        emer = num("Emergency visits (past year)", "number_emergency", 0, 80, "em")
        outp = num("Outpatient visits (past year)", "number_outpatient", 0, 50, "out")
        disch = sel("Discharge disposition ID", "discharge_disposition_id", "dis")
        adm_src = sel("Admission source ID", "admission_source_id", "src")
        adm_type = sel("Admission type ID", "admission_type_id", "typ")
    c4, c5, c6 = st.columns(3)
    with c4:
        d1 = st.text_input("Primary diagnosis (ICD-9 code)", value=str(base["diag_1"]), key=f"d1_{preset}")
        d2 = st.text_input("Secondary diagnosis (ICD-9)", value=str(base["diag_2"]), key=f"d2_{preset}")
        d3 = st.text_input("Additional diagnosis (ICD-9)", value=str(base["diag_3"]), key=f"d3_{preset}")
    with c5:
        spec = sel("Admitting specialty", "medical_specialty", "sp")
        insulin = sel("Insulin", "insulin", "ins")
        metformin = sel("Metformin", "metformin", "met")
    with c6:
        change = sel("Diabetes medication changed?", "change", "chg")
        dmed = sel("On diabetes medication?", "diabetesMed", "dm")
    submitted = st.form_submit_button("Predict readmission risk", type="primary")

patient = {**base, "age": age, "gender": gender, "race": race, "payer_code": payer, "time_in_hospital": los,
           "num_lab_procedures": labs, "num_procedures": procs, "num_medications": meds, "number_diagnoses": ndiag,
           "A1Cresult": a1c, "max_glu_serum": glu, "number_inpatient": inp, "number_emergency": emer,
           "number_outpatient": outp, "discharge_disposition_id": disch, "admission_source_id": adm_src,
           "admission_type_id": adm_type, "diag_1": d1, "diag_2": d2, "diag_3": d3, "medical_specialty": spec,
           "insulin": insulin, "metformin": metformin, "change": change, "diabetesMed": dmed}

res = predict_patient(patient, bundle)
st.divider()
m1, m2, m3 = st.columns(3)
m1.metric("Calibrated 30-day readmission risk", "under 1%" if res["risk"] < 0.01 else f"{res['risk']:.1%}")
m2.metric("Decision", "HIGH RISK - plan follow-up" if res["high_risk"] else "Low risk")
m3.metric("Risk band", risk_band(res["risk"], thr))
base_rate = (tm["tp"] + tm["fn"]) / (tm["tp"] + tm["fn"] + tm["fp"] + tm["tn"])
st.caption(f"Average 30-day readmission rate in the test set is {base_rate:.1%}. "
           f"Patients at or above {thr:.1%} are flagged.")

st.subheader("Why this score? (SHAP explanation)")
expl = explainer.explain_one(res["frame"], top_k=10)
fig, ax = plt.subplots(figsize=(9, 5))
plot_local_waterfall(expl, ax=ax)
st.pyplot(fig, clear_figure=True)
st.caption("Bars show how each feature pushed the model's score up (red) or down (blue) from the average "
           "patient. Values are in log-odds, before calibration; calibration keeps the same order of risk.")
with st.expander("Contribution table"):
    st.dataframe(expl[["label", "value", "shap"]].rename(columns={"label": "Feature", "value": "Patient value",
                                                                   "shap": "SHAP (log-odds)"}), hide_index=True)
