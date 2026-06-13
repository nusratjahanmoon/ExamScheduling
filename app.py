
from pathlib import Path
import json,subprocess,sys
import pandas as pd
import streamlit as st

BASE=Path(__file__).resolve().parent
st.set_page_config(page_title="CSP Exam Scheduler",layout="wide")
st.title("CSP Exam Scheduling Dashboard")
st.caption("Updated dataset • exact hard-constraint validation • soft-constraint optimum checks")
if st.button("Run solver and regenerate outputs",type="primary"):
    with st.spinner("Solving and validating..."):
        result=subprocess.run([sys.executable,str(BASE/"run_solver.py")],cwd=BASE,capture_output=True,text=True)
    if result.returncode==0:st.success("Solver completed successfully.")
    else:st.error(result.stderr or result.stdout)
summary_path=BASE/"outputs/summary.json"
if not summary_path.exists():st.warning("Run python run_solver.py first.");st.stop()
summary=json.loads(summary_path.read_text())
metrics=summary["metrics"]
c1,c2,c3,c4=st.columns(4)
c1.metric("Courses",metrics["courses"]);c2.metric("Hard violations",metrics["hard_violations"]);c3.metric("Soft gaps",metrics["soft_violations_or_gaps"]);c4.metric("All passed",str(summary["all_constraints_passed"]))
st.subheader("Validation")
st.dataframe(pd.read_csv(BASE/"outputs/validation_report.csv"),use_container_width=True,hide_index=True)
st.subheader("Final schedule")
st.dataframe(pd.read_csv(BASE/"outputs/final_schedule.csv"),use_container_width=True,hide_index=True)
st.subheader("Teacher load")
st.dataframe(pd.read_csv(BASE/"outputs/teacher_load.csv"),use_container_width=True,hide_index=True)
