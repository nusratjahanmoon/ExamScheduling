
from pathlib import Path
import pandas as pd
from scheduler.data_loader import load_data
from scheduler.validator import validate_solution

def test_saved_solution_passes_every_constraint():
    base=Path(__file__).resolve().parents[1];data=load_data(base);out=base/"outputs"
    report,_=validate_solution(data,pd.read_csv(out/"timetable.csv"),pd.read_csv(out/"room_allocation.csv"),pd.read_csv(out/"invigilation_roster.csv"),pd.read_csv(out/"teacher_load.csv"))
    failed=report[report.status!="PASS"]
    assert failed.empty, failed.to_string(index=False)
