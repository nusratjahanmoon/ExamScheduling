# CSP Exam Scheduler — Backtracking MRV/FC

This is a complete, runnable exam-timetabling project built from **Dataset_CSP_Updated.csv**.

## Solver

A classical CSP implementation using recursive backtracking, MRV, degree heuristic, least-constraining values, forward checking and exact branch-and-bound room optimization. It does not call OR-Tools.

## Verified constraints

The project validates **11 hard constraints and 5 soft constraints**. The supplied generated output has zero hard violations and zero soft optimality gaps.

Important dataset interpretation:
- The uploaded CSV has `cohort_id` but no student-enrollment table. Therefore HC01 uses **cohort-level conflict as the student-conflict proxy**.
- The uploaded combined CSV does not contain a teacher-availability matrix. The matching availability rows from the original project were retained for the same 36 teacher IDs and restricted to TS01–TS24.
- `required_invigilators` is read per course directly from the updated dataset (total 222 duties).

## Run on Windows / VS Code

```powershell
py -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python run_solver.py
```

Dashboard:

```powershell
streamlit run app.py
```

Tests:

```powershell
pytest -q
```

## Outputs

- `outputs/final_schedule.csv`
- `outputs/timetable.csv`
- `outputs/room_allocation.csv`
- `outputs/invigilation_roster.csv`
- `outputs/teacher_load.csv`
- `outputs/validation_report.csv`
- `outputs/summary.json`

Open `outputs/validation_report.csv` to see the PASS/FAIL result for every constraint.
