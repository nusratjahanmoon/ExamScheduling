
from pathlib import Path
import argparse
from scheduler.data_loader import load_data
from scheduler.cp_sat_solver import solve_cp_sat,optimize_rooms_cp_sat
from scheduler.exporter import export_solution

def main():
    parser=argparse.ArgumentParser(description="Solve the updated exam scheduling dataset with OR-Tools CP-SAT.")
    parser.add_argument("--time-limit",type=int,default=60)
    parser.add_argument("--workers",type=int,default=8)
    args=parser.parse_args()
    base=Path(__file__).resolve().parent;data=load_data(base)
    slots,invigilators,stats=solve_cp_sat(data,args.time_limit,args.workers)
    rooms,room_stats=optimize_rooms_cp_sat(data,slots,30,args.workers);stats.update(room_stats)
    report,summary=export_solution(data,slots,rooms,invigilators,base/"outputs","OR-Tools CP-SAT CSP",stats)
    print(report[["rule_id","rule_name","violations","status"]].to_string(index=False))
    print(f"\nAll constraints passed: {summary['all_constraints_passed']}")
if __name__=="__main__":main()
