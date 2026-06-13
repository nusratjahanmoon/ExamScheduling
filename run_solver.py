
from pathlib import Path
from scheduler.data_loader import load_data
from scheduler.backtracking_solver import BacktrackingCSP
from scheduler.exporter import export_solution

def main():
    base=Path(__file__).resolve().parent;data=load_data(base)
    solver=BacktrackingCSP(data);slots,rooms,invigilators,stats=solver.solve()
    report,summary=export_solution(data,slots,rooms,invigilators,base/"outputs","Backtracking + MRV + Forward Checking CSP",stats)
    print(report[["rule_id","rule_name","violations","status"]].to_string(index=False))
    print(f"\nAll constraints passed: {summary['all_constraints_passed']}")
if __name__=="__main__":main()
