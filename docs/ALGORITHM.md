# Classical CSP algorithm

1. Exam CSP uses recursive backtracking with MRV, degree tie-breaking, least-constraining value ordering and forward checking.
2. Room CSP performs exact branch-and-bound assignment within each timeslot and retains the maximum utilization score.
3. Invigilator CSP expands each required duty into a variable and uses MRV, load-aware value ordering and forward checking while enforcing availability, teacher activity clashes, distinct duties, max load and floor/ceil global balance.
4. The independent validator recomputes every hard constraint and soft optimum.
