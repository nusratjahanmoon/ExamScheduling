
from collections import Counter,defaultdict

class BacktrackingCSP:
    def __init__(self,data):
        self.data=data
        self.stats={"exam_nodes":0,"exam_backtracks":0,"room_nodes":0,"invigilator_nodes":0,"invigilator_backtracks":0}

    def solve_exams(self):
        d=self.data; courses=d.courses; slots=d.slot_ids; capacity=len(d.room_ids)
        original=d.course_info["timeslot_id"].to_dict(); slot_index={s:i for i,s in enumerate(slots)}
        teacher_frequency=Counter(t for tids in d.course_teacher_set.values() for t in tids)
        unassigned=set(courses); assignment={}; occupancy=Counter(); cohort_dates=defaultdict(set); teacher_slots=defaultdict(set)
        base_domains={c:[original[c]]+[s for s in slots if s!=original[c]] for c in courses}

        def legal(c,s):
            if occupancy[s]>=capacity: return False
            if d.slot_date[s] in cohort_dates[d.course_info.loc[c,"cohort_id"]]: return False
            if any(s in teacher_slots[t] for t in d.course_teacher_set.get(c,{d.course_info.loc[c,"main_teacher_id"]})): return False
            return True
        def domain(c):
            values=[s for s in base_domains[c] if legal(c,s)]
            values.sort(key=lambda s:(0 if s==original[c] else 1,occupancy[s],abs(slot_index[s]-slot_index[original[c]])))
            return values
        def select_var():
            best=None;best_domain=None;best_key=None
            for c in unassigned:
                dom=domain(c)
                degree=sum(teacher_frequency[t] for t in d.course_teacher_set.get(c,set()))
                key=(len(dom),-degree,c)
                if best_key is None or key<best_key:
                    best,best_domain,best_key=c,dom,key
                    if not dom: break
            return best,best_domain
        def forward_ok():
            remaining=len(unassigned)
            if sum(capacity-occupancy[s] for s in slots)<remaining: return False
            if remaining<45:
                for s in slots:
                    need=capacity-occupancy[s]
                    if need<=0: continue
                    possible=sum(1 for c in unassigned if legal(c,s))
                    if possible<need: return False
            return True
        def recurse():
            self.stats["exam_nodes"]+=1
            if not unassigned: return True
            c,dom=select_var()
            if not dom:
                self.stats["exam_backtracks"]+=1;return False
            unassigned.remove(c);cohort=d.course_info.loc[c,"cohort_id"];teachers=d.course_teacher_set.get(c,{d.course_info.loc[c,"main_teacher_id"]})
            for s in dom:
                assignment[c]=s;occupancy[s]+=1;cohort_dates[cohort].add(d.slot_date[s])
                for t in teachers: teacher_slots[t].add(s)
                if forward_ok() and recurse(): return True
                for t in teachers: teacher_slots[t].remove(s)
                cohort_dates[cohort].remove(d.slot_date[s]);occupancy[s]-=1;del assignment[c]
            unassigned.add(c);self.stats["exam_backtracks"]+=1;return False
        if not recurse(): raise RuntimeError("Backtracking exam CSP found no solution")
        return assignment

    def solve_rooms(self,slot_assignment):
        d=self.data;result={}
        by_slot=defaultdict(list)
        for c,s in slot_assignment.items(): by_slot[s].append(c)
        for slot,courses in by_slot.items():
            compatible={};score={}
            for c in courses:
                students=int(d.course_info.loc[c,"student_count"]);etype=str(d.course_info.loc[c,"exam_type"]).lower();compatible[c]=[]
                for r in d.room_ids:
                    if d.room_capacity[r]<students: continue
                    if etype=="lab" and "lab" not in str(d.room_type[r]).lower(): continue
                    compatible[c].append(r);score[c,r]=round(1_000_000*students/d.room_capacity[r])
            ordered=sorted(courses,key=lambda c:(len(compatible[c]),-int(d.course_info.loc[c,"student_count"]),c))
            best_score=-1;best=None;current={};used=set()
            def recurse(i,total):
                nonlocal best_score,best
                self.stats["room_nodes"]+=1
                if i==len(ordered):
                    if total>best_score:best_score=total;best=current.copy()
                    return
                c=ordered[i]
                for r in sorted(compatible[c],key=lambda r:(-score[c,r],r)):
                    if r in used:continue
                    used.add(r);current[c]=r;recurse(i+1,total+score[c,r]);del current[c];used.remove(r)
            recurse(0,0)
            if best is None: raise RuntimeError(f"No room CSP solution for {slot}")
            result.update(best)
        return result

    def solve_invigilators(self,slot_assignment):
        d=self.data; duties=[]
        for c in d.courses:
            for k in range(int(d.course_info.loc[c,"required_invigilators"])):duties.append((c,k))
        teaching=defaultdict(set)
        for c,s in slot_assignment.items():
            for t in d.course_teacher_set.get(c,{d.course_info.loc[c,"main_teacher_id"]}): teaching[s].add(t)
        domains={}
        original=d.course_info["invigilator_1"].to_dict()
        for v in duties:
            c,k=v;s=slot_assignment[c];own=d.course_teacher_set.get(c,set())
            domains[v]=[t for t in d.teacher_ids if d.available.get((t,s),False) and t not in own and t not in teaching[s]]
            if not domains[v]: raise RuntimeError(f"Empty invigilator domain for {c}")
        total=len(duties);low=total//len(d.teacher_ids);high=(total+len(d.teacher_ids)-1)//len(d.teacher_ids)
        unassigned=set(duties);assignment={};load=Counter();used_slot=defaultdict(set);used_course=defaultdict(set)
        def legal_domain(v):
            c,k=v;s=slot_assignment[c]
            values=[t for t in domains[v] if load[t]<min(high,d.max_duties[t]) and t not in used_slot[s] and t not in used_course[c]]
            values.sort(key=lambda t:(load[t],0 if k==0 and t==original.get(c) else 1,t))
            return values
        def select_var():
            best=None;best_domain=None;best_key=None
            for v in unassigned:
                dom=legal_domain(v);c,k=v
                key=(len(dom),-int(d.course_info.loc[c,"required_invigilators"]),c,k)
                if best_key is None or key<best_key:
                    best,best_domain,best_key=v,dom,key
                    if not dom:break
            return best,best_domain
        def forward_ok():
            remaining=len(unassigned)
            if sum(max(0,min(high,d.max_duties[t])-load[t]) for t in d.teacher_ids)<remaining:return False
            if sum(max(0,low-load[t]) for t in d.teacher_ids)>remaining:return False
            by_slot=defaultdict(list)
            for v in unassigned:by_slot[slot_assignment[v[0]]].append(v)
            for s,vars_ in by_slot.items():
                candidates=set()
                for v in vars_:
                    c,_=v;candidates.update(t for t in domains[v] if load[t]<min(high,d.max_duties[t]) and t not in used_slot[s] and t not in used_course[c])
                if len(candidates)<len(vars_):return False
            if remaining<100:
                for t in d.teacher_ids:
                    need=max(0,low-load[t])
                    if need:
                        possible_slots=set()
                        for v in unassigned:
                            c,_=v;s=slot_assignment[c]
                            if t in domains[v] and t not in used_slot[s] and t not in used_course[c]:possible_slots.add(s)
                        if len(possible_slots)<need:return False
            return True
        def recurse():
            self.stats["invigilator_nodes"]+=1
            if not unassigned:return all(low<=load[t]<=high and load[t]<=d.max_duties[t] for t in d.teacher_ids)
            v,dom=select_var()
            if not dom:self.stats["invigilator_backtracks"]+=1;return False
            unassigned.remove(v);c,k=v;s=slot_assignment[c]
            for t in dom:
                assignment[v]=t;load[t]+=1;used_slot[s].add(t);used_course[c].add(t)
                if forward_ok() and recurse():return True
                used_course[c].remove(t);used_slot[s].remove(t);load[t]-=1;del assignment[v]
            unassigned.add(v);self.stats["invigilator_backtracks"]+=1;return False
        if not recurse():raise RuntimeError("Backtracking invigilator CSP found no solution")
        roster={c:[] for c in d.courses}
        for c,k in duties:roster[c].append(assignment[c,k])
        self.stats["balanced_load_lower"]=low;self.stats["balanced_load_upper"]=high
        return roster

    def solve(self):
        slots=self.solve_exams();rooms=self.solve_rooms(slots);invigilators=self.solve_invigilators(slots)
        return slots,rooms,invigilators,self.stats
