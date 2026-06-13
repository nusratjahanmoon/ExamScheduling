
from functools import lru_cache
from math import ceil
import pandas as pd
from .data_loader import slot_duration_hours

def _optimal_room_score(data, courses):
    rooms=data.room_ids
    info=data.course_info
    score={}
    compatible={}
    for c in courses:
        compatible[c]=[]
        for r in rooms:
            capacity=data.room_capacity[r]
            exam_type=str(info.loc[c,"exam_type"]).lower()
            room_type=str(data.room_type[r]).lower()
            if capacity < int(info.loc[c,"student_count"]):
                continue
            if exam_type=="lab" and "lab" not in room_type:
                continue
            compatible[c].append(r)
            score[c,r]=round(1_000_000*int(info.loc[c,"student_count"])/capacity)
    ordered=sorted(courses,key=lambda c:(len(compatible[c]),-int(info.loc[c,"student_count"]),c))
    room_index={r:i for i,r in enumerate(rooms)}
    @lru_cache(None)
    def dp(i,mask):
        if i==len(ordered): return 0
        c=ordered[i]
        best=-10**18
        for r in compatible[c]:
            bit=1<<room_index[r]
            if mask & bit: continue
            best=max(best,score[c,r]+dp(i+1,mask|bit))
        return best
    return dp(0,0)

def validate_solution(data,timetable,room_allocation,roster,teacher_load):
    rules=[]
    metrics={}
    course_info=data.course_info
    timetable=timetable.copy(); room_allocation=room_allocation.copy(); roster=roster.copy()
    merged=timetable.merge(room_allocation,on=["course_id","timeslot_id"],how="left",suffixes=("","_room"))

    def add(rule_id,rule_type,name,violations,target,details):
        rules.append({"rule_id":rule_id,"rule_type":rule_type,"rule_name":name,"violations":int(violations),"target":target,"status":"PASS" if violations==0 else "FAIL","details":details})

    # HC01
    dup=timetable.groupby(["cohort_id","timeslot_id"]).size()
    v=int((dup-1).clip(lower=0).sum())
    add("HC01","Hard","Cohort/Student Timeslot Conflict",v,"0","Cohort-level proxy because the uploaded CSV has no student enrollment table.")
    # HC02
    v=int((merged.student_count>merged.room_capacity).sum())
    add("HC02","Hard","Room Capacity",v,"0","Every assigned room must hold all registered students.")
    # HC03
    v=int(room_allocation.duplicated(["timeslot_id","room_id"]).sum())
    add("HC03","Hard","Room Clash",v,"0","No room may host two exams in one timeslot.")
    # HC04
    own=0
    for r in roster.itertuples():
        own += int(r.invigilator_id in data.course_teacher_set.get(r.course_id,set()))
    add("HC04","Hard","Own-course Invigilation",own,"0","Main and co-teachers are both checked.")
    # HC05
    teaching=[]
    for row in timetable.itertuples():
        for tid in data.course_teacher_set.get(row.course_id,{course_info.loc[row.course_id,"main_teacher_id"]}):
            teaching.append((tid,row.timeslot_id,row.course_id))
    teaching_df=pd.DataFrame(teaching,columns=["teacher_id","timeslot_id","course_id"])
    teach_dups=int(teaching_df.duplicated(["teacher_id","timeslot_id"]).sum())
    inv_dups=int(roster.duplicated(["invigilator_id","timeslot_id"]).sum())
    teach_keys=set(zip(teaching_df.teacher_id,teaching_df.timeslot_id))
    overlap=sum((r.invigilator_id,r.timeslot_id) in teach_keys for r in roster.itertuples())
    v=teach_dups+inv_dups+overlap
    add("HC05","Hard","Teacher Timeslot Clash",v,"0",f"teaching={teach_dups}, duplicate_invigilation={inv_dups}, teach_and_invigilate={overlap}")
    # HC06
    v=sum(not data.available.get((r.invigilator_id,r.timeslot_id),False) for r in roster.itertuples())
    add("HC06","Hard","Teacher Availability",v,"0","Availability matrix is checked for every roster row.")
    # HC07
    valid=set(data.slot_ids); invalid=int((~timetable.timeslot_id.isin(valid)).sum()); duration_errors=0
    slot_lookup=data.timeslots.set_index("timeslot_id")
    for r in timetable.itertuples():
        if r.timeslot_id in valid:
            s=slot_lookup.loc[r.timeslot_id]
            duration_errors += int(float(course_info.loc[r.course_id,"exam_duration_hours"]) > slot_duration_hours(s.start_time,s.end_time)+1e-9)
    v=invalid+duration_errors
    add("HC07","Hard","Valid Timeslot and Duration",v,"0",f"invalid_slots={invalid}, duration_errors={duration_errors}")
    # HC08
    counts=timetable.groupby("course_id").size(); expected=set(data.courses)
    missing=len(expected-set(counts.index)); extras=int((counts-1).clip(lower=0).sum()); unknown=len(set(counts.index)-expected)
    v=missing+extras+unknown
    add("HC08","Hard","Exactly-once Scheduling",v,"0",f"missing={missing}, duplicate_rows={extras}, unknown={unknown}")
    # HC09
    roster_counts=roster.groupby("course_id").size(); wrong=0; duplicate_teacher=0
    for c in data.courses:
        wrong += int(int(roster_counts.get(c,0)) != int(course_info.loc[c,"required_invigilators"]))
    duplicate_teacher=int(roster.duplicated(["course_id","invigilator_id"]).sum())
    v=wrong+duplicate_teacher
    add("HC09","Hard","Required Invigilator Count",v,"0",f"wrong_course_counts={wrong}, repeated_teacher_same_course={duplicate_teacher}")
    # HC10
    v=int((teacher_load.assigned_duties>teacher_load.max_duties).sum())
    add("HC10","Hard","Maximum Teacher Duty",v,"0","All teacher duty totals are compared with max_duties.")
    # HC11
    v=0
    for r in merged.itertuples():
        if str(course_info.loc[r.course_id,"exam_type"]).lower()=="lab" and "lab" not in str(r.room_type).lower(): v+=1
    add("HC11","Hard","Room Type Compatibility",v,"0","Theory exams are unrestricted; lab exams require lab-type rooms.")

    # SC01
    loads=teacher_load.assigned_duties.astype(int)
    gap=int(loads.max()-loads.min()) if len(loads) else 0
    v=max(0,gap-1)
    add("SC01","Soft","Teacher Load Balance",v,"load gap <= 1",f"minimum={loads.min()}, maximum={loads.max()}, gap={gap}")
    metrics["teacher_load_min"]=int(loads.min());metrics["teacher_load_max"]=int(loads.max());metrics["teacher_load_gap"]=gap
    # SC02 and SC03
    dates=timetable.groupby(["cohort_id","date"]).size()
    same_day=int((dates-1).clip(lower=0).sum())
    add("SC02","Soft","Back-to-back Exam Minimization",same_day,"0","Morning+afternoon on the same date is impossible when same-day extras are zero.")
    add("SC03","Soft","Same-day Exam Minimization",same_day,"0","At most one exam is allowed per cohort per date.")
    metrics["same_day_extra_exams"]=same_day;metrics["back_to_back_conflicts"]=same_day
    # SC04 exact room optimum
    actual=0;optimal=0
    for slot,group in room_allocation.groupby("timeslot_id"):
        courses=group.course_id.tolist()
        for r in group.itertuples(): actual += round(1_000_000*int(r.student_count)/int(r.room_capacity))
        optimal += _optimal_room_score(data,tuple(courses))
    room_gap=max(0,optimal-actual)
    add("SC04","Soft","Room Utilization Optimization",room_gap,"optimality gap = 0",f"actual_score={actual}, exact_optimum={optimal}")
    metrics["average_room_utilization_percent"]=round(float(room_allocation.room_utilization_percent.mean()),2)
    metrics["room_objective_gap"]=int(room_gap)
    # SC05 compactness lower bound
    used_slots=timetable.timeslot_id.nunique(); used_days=timetable.date.nunique()
    min_slots=ceil(len(data.courses)/len(data.room_ids))
    slots_per_day=max(data.timeslots.groupby("date").size())
    min_days=ceil(min_slots/slots_per_day)
    compact_gap=max(0,used_slots-min_slots)+max(0,used_days-min_days)
    add("SC05","Soft","Schedule Compactness",compact_gap,"minimum slots and days",f"used_slots={used_slots}, lower_bound_slots={min_slots}, used_days={used_days}, lower_bound_days={min_days}")
    metrics["used_timeslots"]=int(used_slots);metrics["minimum_timeslots"]=int(min_slots);metrics["used_days"]=int(used_days);metrics["minimum_days"]=int(min_days)
    metrics["courses"]=len(data.courses);metrics["rooms"]=len(data.room_ids);metrics["timeslots_available"]=len(data.slot_ids);metrics["invigilation_duties"]=len(roster)
    report=pd.DataFrame(rules)
    metrics["hard_violations"]=int(report.loc[report.rule_type=="Hard","violations"].sum())
    metrics["soft_violations_or_gaps"]=int(report.loc[report.rule_type=="Soft","violations"].sum())
    return report,metrics
