"""Stress tests: edge cases and counterfactual probes of the model's decision boundary."""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)
os.chdir(ROOT)

import joblib
import pandas as pd
import streamlit as st

from src.inference import predict_patient

st.set_page_config(page_title="FairRead - Stress tests", layout="wide")
st.title("Stress Tests")
st.caption("Probe the model with unusual patients and 'what if' changes. Educational prototype only.")

path = os.path.join(ROOT, "models", "final_model.joblib")
if not os.path.exists(path):
    st.error("No trained model found. Run `python run_pipeline.py` first.")
    st.stop()


@st.cache_resource
def load():
    return joblib.load(path)


bundle = load()
D, C, thr = bundle["defaults"], bundle["choices"], bundle["threshold"]

st.subheader("1. Edge cases")
cases = {
    "Typical patient": {},
    "Very long stay (14 days)": {"time_in_hospital": 14},
    "Many prior inpatient visits (10)": {"number_inpatient": 10},
    "Frequent emergency visitor (15)": {"number_emergency": 15},
    "HbA1c not tested": {"A1Cresult": "None"},
    "HbA1c > 8 and medication changed": {"A1Cresult": ">8", "change": "Ch"},
    "Very young (age 10-20)": {"age": "[10-20)"},
    "Very old (age 90-100)": {"age": "[90-100)"},
    "Discharged to another facility (ID 3)": {"discharge_disposition_id": "3"},
    "Unknown diagnosis code": {"diag_1": "XYZ"},
    "Extreme: 25 inpatient + 14 days + 80 medications": {"number_inpatient": 25, "time_in_hospital": 14, "num_medications": 80},
}
rows = []
for name, change in cases.items():
    r = predict_patient({**D, **change}, bundle)
    rows.append({"Case": name, "Risk": r["risk"], "Flagged high-risk": "YES" if r["high_risk"] else "no"})
t = pd.DataFrame(rows)
st.dataframe(t.style.format({"Risk": "{:.1%}"}), hide_index=True, width="stretch")
st.caption(f"Threshold = {thr:.1%}. Look for cases where the risk does not change when you would expect it to "
           "(e.g., an unknown diagnosis code is treated as 'Other').")

st.subheader("2. Counterfactual: change ONLY a sensitive attribute")
start = st.selectbox("Start from", ["Typical patient"] + list(bundle["examples"].keys()))
base = dict(D) if start == "Typical patient" else {**D, **bundle["examples"][start]}
attr = st.radio("Attribute to vary", ["race", "gender", "age"], horizontal=True)
values = C.get(attr, []) if attr != "age" else [f"[{a}-{a + 10})" for a in range(0, 100, 10)]
values = [v for v in values if v not in ("Unknown/Invalid",)]
cf = []
for v in values:
    r = predict_patient({**base, attr: v}, bundle)
    cf.append({attr: v, "Risk": r["risk"], "Flagged": "YES" if r["high_risk"] else "no"})
cf = pd.DataFrame(cf)
st.dataframe(cf.style.format({"Risk": "{:.1%}"}), hide_index=True, width="stretch")
spread = cf["Risk"].max() - cf["Risk"].min()
st.metric(f"Risk spread when only {attr} changes", f"{spread:.1%}")
st.caption("If the decision flips when only race or gender changes, the model treats otherwise-identical "
           "patients differently - discuss this in the ethics section.")
