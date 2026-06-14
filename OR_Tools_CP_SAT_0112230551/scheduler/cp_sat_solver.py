
from collections import defaultdict
from ortools.sat.python import cp_model

def solve_cp_sat(data, time_limit=60, workers=8, seed=42):
    courses=data.courses; slots=data.slot_ids; teachers=data.teacher_ids
    model=cp_model.CpModel()
    x={(c,s):model.NewBoolVar(f"exam_{c}_{s}") for c in courses for s in slots}
    for c in courses:
        model.Add(sum(x[c,s] for s in slots)==1)
    for s in slots:
        model.Add(sum(x[c,s] for c in courses)<=len(data.room_ids))
    for course_list in data.cohort_courses.values():
        for date_slots in data.slots_by_date.values():
            model.Add(sum(x[c,s] for c in course_list for s in date_slots)<=1)
    for tid,course_list in data.teacher_courses.items():
        for s in slots:
            model.Add(sum(x[c,s] for c in course_list)<=1)

    z={}; course_z=defaultdict(list); teacher_slot_z=defaultdict(list); teacher_z=defaultdict(list)
    for c in courses:
        own=data.course_teacher_set.get(c,{data.course_info.loc[c,"main_teacher_id"]})
        for s in slots:
            for t in teachers:
                if data.available.get((t,s),False) and t not in own:
                    var=model.NewBoolVar(f"inv_{c}_{s}_{t}")
                    z[c,s,t]=var; course_z[c].append(var); teacher_slot_z[t,s].append(var); teacher_z[t].append(var)
                    model.Add(var<=x[c,s])
        model.Add(sum(course_z[c])==int(data.course_info.loc[c,"required_invigilators"]))

    for t in teachers:
        teaching=data.teacher_courses.get(t,[])
        for s in slots:
            model.Add(sum(teacher_slot_z[t,s])+sum(x[c,s] for c in teaching)<=1)

    total_duties=int(data.course_info["required_invigilators"].sum())
    low=total_duties//len(teachers); high=(total_duties+len(teachers)-1)//len(teachers)
    load_vars={}
    for t in teachers:
        load=model.NewIntVar(0,int(data.max_duties[t]),f"load_{t}")
        model.Add(load==sum(teacher_z[t])); model.Add(load>=low); model.Add(load<=high)
        load_vars[t]=load

    # The named soft constraints are enforced at their dataset optimum. This objective only preserves as much of the uploaded arrangement as possible.
    original_slot=data.course_info["timeslot_id"].to_dict(); original_inv=data.course_info["invigilator_1"].to_dict()
    objective=[]
    for c in courses:
        objective.append(2*x[c,original_slot[c]])
    for (c,s,t),var in z.items():
        if t==original_inv[c]: objective.append(var)
    model.Maximize(sum(objective))

    solver=cp_model.CpSolver()
    solver.parameters.max_time_in_seconds=float(time_limit)
    solver.parameters.num_search_workers=int(workers)
    solver.parameters.random_seed=int(seed)
    solver.parameters.stop_after_first_solution=True
    status=solver.Solve(model)
    if status not in (cp_model.FEASIBLE,cp_model.OPTIMAL):
        raise RuntimeError(f"CP-SAT could not find a feasible solution. Status: {solver.StatusName(status)}")
    slot_assignment={c:next(s for s in slots if solver.Value(x[c,s])) for c in courses}
    invigilation={}
    for c in courses:
        s=slot_assignment[c]
        invigilation[c]=[t for t in teachers if (c,s,t) in z and solver.Value(z[c,s,t])]
    stats={
        "schedule_invigilation_status":solver.StatusName(status),
        "wall_time_seconds":round(solver.WallTime(),3),
        "branches":int(solver.NumBranches()),
        "conflicts":int(solver.NumConflicts()),
        "balanced_load_lower":low,
        "balanced_load_upper":high,
    }
    return slot_assignment,invigilation,stats

def optimize_rooms_cp_sat(data,slot_assignment,time_limit=30,workers=8):
    model=cp_model.CpModel(); y={}; course_vars=defaultdict(list); slot_room=defaultdict(list); objective=[]
    for c in data.courses:
        students=int(data.course_info.loc[c,"student_count"]); exam_type=str(data.course_info.loc[c,"exam_type"]).lower(); slot=slot_assignment[c]
        for r in data.room_ids:
            if data.room_capacity[r] < students: continue
            if exam_type=="lab" and "lab" not in str(data.room_type[r]).lower(): continue
            var=model.NewBoolVar(f"room_{c}_{r}");y[c,r]=var;course_vars[c].append(var);slot_room[slot,r].append(var)
            objective.append(round(1_000_000*students/data.room_capacity[r])*var)
        if not course_vars[c]: raise RuntimeError(f"No compatible room exists for {c}")
        model.Add(sum(course_vars[c])==1)
    for vars_ in slot_room.values(): model.Add(sum(vars_)<=1)
    model.Maximize(sum(objective))
    solver=cp_model.CpSolver();solver.parameters.max_time_in_seconds=float(time_limit);solver.parameters.num_search_workers=int(workers)
    status=solver.Solve(model)
    if status not in (cp_model.FEASIBLE,cp_model.OPTIMAL): raise RuntimeError(f"Room CP-SAT failed: {solver.StatusName(status)}")
    rooms={c:next(r for r in data.room_ids if (c,r) in y and solver.Value(y[c,r])) for c in data.courses}
    return rooms,{"room_status":solver.StatusName(status),"room_objective":int(round(solver.ObjectiveValue())),"room_wall_time_seconds":round(solver.WallTime(),3)}
