
from pathlib import Path
import json
import pandas as pd
from .validator import validate_solution

def export_solution(data, slot_assignment, room_assignment, invigilator_assignment, output_dir, solver_name, statistics):
    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)
    raw = data.raw.copy().set_index("course_id")
    slots = data.timeslots.set_index("timeslot_id")
    rooms = data.rooms.set_index("room_id")

    timetable_rows=[]
    room_rows=[]
    roster_rows=[]
    final_rows=[]
    for course in data.courses:
        slot=slot_assignment[course]
        room=room_assignment[course]
        s=slots.loc[slot]
        r=rooms.loc[room]
        info=raw.loc[course]
        timetable_rows.append({
            "course_id":course,"course_code":info.course_code,"course_name":info.course_name,
            "dept_code":info.dept_code,"cohort_id":info.cohort_id,"student_count":int(info.student_count),
            "main_teacher_id":info.main_teacher_id,"timeslot_id":slot,"date":s.date,
            "start_time":s.start_time,"end_time":s.end_time,"slot_name":s.slot_name,
        })
        util=round(100.0*int(info.student_count)/int(r.capacity),2)
        room_rows.append({
            "course_id":course,"timeslot_id":slot,"room_id":room,"room_name":r.room_name,
            "room_capacity":int(r.capacity),"student_count":int(info.student_count),
            "unused_seats":int(r.capacity)-int(info.student_count),"room_utilization_percent":util,
            "building":r.building,"room_type":r.room_type,
        })
        invs=invigilator_assignment[course]
        for index,tid in enumerate(invs,1):
            roster_rows.append({
                "course_id":course,"timeslot_id":slot,"date":s.date,"room_id":room,
                "duty_index":index,"invigilator_id":tid,"invigilator_name":data.teacher_name[tid],
            })
        final_rows.append({
            "course_id":course,"course_code":info.course_code,"course_name":info.course_name,
            "cohort_id":info.cohort_id,"student_count":int(info.student_count),
            "timeslot_id":slot,"date":s.date,"start_time":s.start_time,"end_time":s.end_time,
            "room_id":room,"room_name":r.room_name,
            "invigilators":"; ".join(invs),"solver":solver_name,
        })

    timetable=pd.DataFrame(timetable_rows).sort_values(["date","start_time","course_id"])
    room_allocation=pd.DataFrame(room_rows).sort_values(["timeslot_id","room_id"])
    roster=pd.DataFrame(roster_rows).sort_values(["timeslot_id","room_id","duty_index"])
    final_schedule=pd.DataFrame(final_rows).sort_values(["date","start_time","room_id"])
    loads=roster.groupby("invigilator_id").size().reindex(data.teacher_ids,fill_value=0)
    teacher_load=pd.DataFrame({
        "teacher_id":data.teacher_ids,
        "teacher_name":[data.teacher_name[t] for t in data.teacher_ids],
        "assigned_duties":[int(loads[t]) for t in data.teacher_ids],
        "max_duties":[int(data.max_duties[t]) for t in data.teacher_ids],
    })
    teacher_load["within_limit"] = teacher_load.assigned_duties <= teacher_load.max_duties

    timetable.to_csv(out/"timetable.csv",index=False)
    room_allocation.to_csv(out/"room_allocation.csv",index=False)
    roster.to_csv(out/"invigilation_roster.csv",index=False)
    teacher_load.to_csv(out/"teacher_load.csv",index=False)
    final_schedule.to_csv(out/"final_schedule.csv",index=False)

    report,metrics=validate_solution(data,timetable,room_allocation,roster,teacher_load)
    report.to_csv(out/"validation_report.csv",index=False)
    summary={"solver":solver_name,"all_constraints_passed":bool((report.status=="PASS").all()),"metrics":metrics,"solver_statistics":statistics}
    (out/"summary.json").write_text(json.dumps(summary,indent=2,default=str),encoding="utf-8")
    return report,summary
