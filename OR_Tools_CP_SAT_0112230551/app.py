from pathlib import Path
import json, subprocess, sys
import pandas as pd
import streamlit as st

BASE = Path(__file__).resolve().parent

st.set_page_config(
    page_title="UIU Exam Scheduler",
    page_icon="📅",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ── Custom CSS ──────────────────────────────────────────────────────────────
st.markdown("""
<style>
/* Import fonts */
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&family=JetBrains+Mono:wght@400;500&display=swap');

/* Global */
html, body, [class*="css"] {
    font-family: 'Inter', sans-serif;
}

/* Hide default streamlit elements */
#MainMenu, footer, header { visibility: hidden; }
.block-container { padding-top: 1.5rem; padding-bottom: 2rem; }

/* Sidebar styling */
[data-testid="stSidebar"] {
    background: linear-gradient(180deg, #0f172a 0%, #1e293b 100%);
    border-right: 1px solid #334155;
}
[data-testid="stSidebar"] * { color: #cbd5e1 !important; }
[data-testid="stSidebar"] .sidebar-logo {
    font-size: 1.15rem;
    font-weight: 700;
    color: #f8fafc !important;
    letter-spacing: -0.02em;
}
[data-testid="stSidebar"] hr { border-color: #334155 !important; }

/* Page header */
.page-header {
    display: flex;
    align-items: center;
    gap: 0.75rem;
    margin-bottom: 1.5rem;
    padding-bottom: 1rem;
    border-bottom: 2px solid #e2e8f0;
}
.page-header h1 {
    font-size: 1.6rem;
    font-weight: 700;
    color: #0f172a;
    margin: 0;
    letter-spacing: -0.03em;
}
.page-header .subtitle {
    font-size: 0.82rem;
    color: #64748b;
    margin: 0;
    font-weight: 400;
}

/* Metric cards */
.metric-card {
    background: #ffffff;
    border: 1px solid #e2e8f0;
    border-radius: 10px;
    padding: 1.1rem 1.25rem;
    position: relative;
    overflow: hidden;
}
.metric-card::before {
    content: '';
    position: absolute;
    top: 0; left: 0; right: 0;
    height: 3px;
}
.metric-card.blue::before { background: #3b82f6; }
.metric-card.green::before { background: #10b981; }
.metric-card.purple::before { background: #8b5cf6; }
.metric-card.amber::before { background: #f59e0b; }

.metric-label {
    font-size: 0.72rem;
    font-weight: 600;
    color: #64748b;
    text-transform: uppercase;
    letter-spacing: 0.07em;
    margin-bottom: 0.4rem;
}
.metric-value {
    font-size: 2rem;
    font-weight: 700;
    color: #0f172a;
    line-height: 1;
    font-family: 'JetBrains Mono', monospace;
}
.metric-sub {
    font-size: 0.73rem;
    color: #94a3b8;
    margin-top: 0.3rem;
}

/* Status badge */
.badge {
    display: inline-block;
    padding: 0.2rem 0.65rem;
    border-radius: 999px;
    font-size: 0.72rem;
    font-weight: 600;
    letter-spacing: 0.04em;
}
.badge-success { background: #d1fae5; color: #065f46; }
.badge-error   { background: #fee2e2; color: #991b1b; }
.badge-warn    { background: #fef3c7; color: #92400e; }

/* Section title */
.section-title {
    font-size: 0.95rem;
    font-weight: 600;
    color: #1e293b;
    margin-bottom: 0.6rem;
    padding-left: 0.1rem;
    display: flex;
    align-items: center;
    gap: 0.45rem;
}

/* Info strip */
.info-strip {
    background: #f0f9ff;
    border: 1px solid #bae6fd;
    border-radius: 8px;
    padding: 0.75rem 1rem;
    font-size: 0.82rem;
    color: #0369a1;
    margin-bottom: 1rem;
}

/* Solver stats row */
.stats-grid {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(140px, 1fr));
    gap: 0.75rem;
    margin-bottom: 1.25rem;
}
.stat-chip {
    background: #f8fafc;
    border: 1px solid #e2e8f0;
    border-radius: 8px;
    padding: 0.6rem 0.85rem;
}
.stat-chip-label {
    font-size: 0.67rem;
    color: #94a3b8;
    text-transform: uppercase;
    letter-spacing: 0.06em;
    font-weight: 600;
}
.stat-chip-val {
    font-size: 1rem;
    font-weight: 700;
    color: #1e293b;
    font-family: 'JetBrains Mono', monospace;
    margin-top: 0.15rem;
}

/* Run button override */
div[data-testid="stButton"] > button[kind="primary"] {
    background: #1e40af;
    border: none;
    border-radius: 8px;
    font-weight: 600;
    font-size: 0.88rem;
    padding: 0.55rem 1.4rem;
    letter-spacing: 0.01em;
    transition: background 0.15s;
}
div[data-testid="stButton"] > button[kind="primary"]:hover {
    background: #1d4ed8;
}

/* Table styling */
[data-testid="stDataFrame"] {
    border-radius: 8px;
    overflow: hidden;
    border: 1px solid #e2e8f0;
}

/* Validation PASS/FAIL color coding */
.pass-cell { color: #065f46; font-weight: 600; }
.fail-cell { color: #991b1b; font-weight: 600; }
</style>
""", unsafe_allow_html=True)


# ── Sidebar ─────────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown('<p class="sidebar-logo">📅 UIU Exam Scheduler</p>', unsafe_allow_html=True)
    st.markdown('<hr/>', unsafe_allow_html=True)

    st.markdown("**Solver**")
    st.markdown("OR-Tools CP-SAT")
    st.markdown('<hr/>', unsafe_allow_html=True)

    summary_path = BASE / "outputs/summary.json"
    if summary_path.exists():
        s = json.loads(summary_path.read_text())
        m = s["metrics"]
        st.markdown("**Quick stats**")
        st.markdown(f"🏫 **{m['courses']}** courses")
        st.markdown(f"📆 **{m['used_days']}** exam days")
        st.markdown(f"🕐 **{m['used_timeslots']}** timeslots used")
        st.markdown(f"🚪 **{m['rooms']}** rooms")
        st.markdown(f"👥 **{m['invigilation_duties']}** invigilator duties")
        st.markdown('<hr/>', unsafe_allow_html=True)
        all_ok = s["all_constraints_passed"]
        badge_cls = "badge-success" if all_ok else "badge-error"
        badge_txt = "✓ All constraints passed" if all_ok else "✗ Violations found"
        st.markdown(f'<span class="badge {badge_cls}">{badge_txt}</span>', unsafe_allow_html=True)
    else:
        st.caption("No outputs yet — run the solver first.")

    st.markdown('<hr/>', unsafe_allow_html=True)
    st.caption("CSP • Constraint Satisfaction Problem")
    st.caption("CP-SAT • OR-Tools Solver")


# ── Main ─────────────────────────────────────────────────────────────────────
st.markdown("""
<div class="page-header">
  <div>
    <h1>Exam Scheduling Dashboard</h1>
    <p class="subtitle">Multi-constraint CP-SAT optimization · Hard &amp; soft constraint validation</p>
  </div>
</div>
""", unsafe_allow_html=True)

# Run solver button
col_btn, col_note = st.columns([1, 4])
with col_btn:
    run_clicked = st.button("▶ Run Solver", type="primary", use_container_width=True)
with col_note:
    st.markdown('<div class="info-strip">Regenerates all output files: schedule, room allocation, invigilation roster, and validation report.</div>', unsafe_allow_html=True)

if run_clicked:
    with st.spinner("Solving… this may take up to 60 seconds"):
        result = subprocess.run(
            [sys.executable, str(BASE / "run_solver.py")],
            cwd=BASE, capture_output=True, text=True
        )
    if result.returncode == 0:
        st.success("Solver completed successfully. Outputs refreshed.")
        st.rerun()
    else:
        st.error(result.stderr or result.stdout)

# Guard
if not summary_path.exists():
    st.warning("No outputs found. Click **Run Solver** to generate the schedule.")
    st.stop()

summary = json.loads(summary_path.read_text())
metrics = summary["metrics"]
solver_stats = summary.get("solver_statistics", {})

# ── KPI cards ────────────────────────────────────────────────────────────────
st.markdown('<p class="section-title">📊 Key Metrics</p>', unsafe_allow_html=True)
c1, c2, c3, c4 = st.columns(4)

cards = [
    (c1, "blue",   "Courses Scheduled",   metrics["courses"],              "Total exam slots"),
    (c2, "green",  "Hard Violations",      metrics["hard_violations"],      "Must be 0 to pass"),
    (c3, "purple", "Soft Gaps / Warnings", metrics["soft_violations_or_gaps"], "Optimisation target"),
    (c4, "amber",  "Room Utilisation",     f"{metrics['average_room_utilization_percent']:.1f}%", f"{metrics['rooms']} rooms used"),
]
for col, color, label, value, sub in cards:
    with col:
        st.markdown(f"""
        <div class="metric-card {color}">
            <div class="metric-label">{label}</div>
            <div class="metric-value">{value}</div>
            <div class="metric-sub">{sub}</div>
        </div>
        """, unsafe_allow_html=True)

st.markdown("<br/>", unsafe_allow_html=True)

# ── Solver stats chips ────────────────────────────────────────────────────────
st.markdown('<p class="section-title">⚙️ Solver Statistics</p>', unsafe_allow_html=True)

chips = [
    ("Status",       solver_stats.get("schedule_invigilation_status", "—")),
    ("Wall Time",    f"{solver_stats.get('wall_time_seconds', 0):.2f}s"),
    ("Branches",     f"{solver_stats.get('branches', 0):,}"),
    ("Conflicts",    str(solver_stats.get("conflicts", 0))),
    ("Room Status",  solver_stats.get("room_status", "—")),
    ("Min Days",     str(metrics.get("minimum_days", "—"))),
    ("Min Timeslots",str(metrics.get("minimum_timeslots", "—"))),
    ("Load Range",   f"{metrics.get('teacher_load_min', '—')}–{metrics.get('teacher_load_max', '—')}"),
]
chip_html = '<div class="stats-grid">'
for label, val in chips:
    chip_html += f'<div class="stat-chip"><div class="stat-chip-label">{label}</div><div class="stat-chip-val">{val}</div></div>'
chip_html += '</div>'
st.markdown(chip_html, unsafe_allow_html=True)

st.markdown("---")

# ── Tabs ──────────────────────────────────────────────────────────────────────
tab1, tab2, tab3 = st.tabs(["📋 Validation Report", "📆 Final Schedule", "👩‍🏫 Teacher Load"])

with tab1:
    st.markdown('<p class="section-title">Constraint Validation — Hard &amp; Soft Rules</p>', unsafe_allow_html=True)
    vdf = pd.read_csv(BASE / "outputs/validation_report.csv")
    st.dataframe(
        vdf,
        use_container_width=True,
        hide_index=True,
        column_config={
            "status": st.column_config.TextColumn("Status", width="small"),
            "violations": st.column_config.NumberColumn("Violations", width="small"),
            "rule_id": st.column_config.TextColumn("Rule ID", width="small"),
        }
    )
    total_pass = (vdf["status"] == "PASS").sum() if "status" in vdf.columns else "—"
    total_fail = (vdf["status"] != "PASS").sum() if "status" in vdf.columns else "—"
    st.markdown(f'<span class="badge badge-success">✓ {total_pass} rules passed</span> &nbsp; <span class="badge {"badge-error" if total_fail else "badge-success"}">{"✗" if total_fail else "✓"} {total_fail} failed</span>', unsafe_allow_html=True)

with tab2:
    st.markdown('<p class="section-title">Full Exam Schedule — All 120 Courses</p>', unsafe_allow_html=True)

    fdf = pd.read_csv(BASE / "outputs/final_schedule.csv")

    # Filter controls
    fcol1, fcol2, fcol3 = st.columns(3)
    departments = ["All"] + sorted(fdf["course_code"].str.extract(r'^([A-Z]+)')[0].dropna().unique().tolist())
    with fcol1:
        dept_filter = st.selectbox("Department", departments, key="dept")
    with fcol2:
        date_opts = ["All dates"] + sorted(fdf["date"].dropna().unique().tolist())
        date_filter = st.selectbox("Date", date_opts, key="date")
    with fcol3:
        room_opts = ["All rooms"] + sorted(fdf["room_name"].dropna().unique().tolist())
        room_filter = st.selectbox("Room", room_opts, key="room")

    filtered = fdf.copy()
    if dept_filter != "All":
        filtered = filtered[filtered["course_code"].str.startswith(dept_filter)]
    if date_filter != "All dates":
        filtered = filtered[filtered["date"] == date_filter]
    if room_filter != "All rooms":
        filtered = filtered[filtered["room_name"] == room_filter]

    st.caption(f"Showing {len(filtered)} of {len(fdf)} exams")
    st.dataframe(
        filtered[["course_code", "course_name", "date", "start_time", "end_time",
                  "room_name", "student_count", "invigilators"]],
        use_container_width=True,
        hide_index=True,
        column_config={
            "course_code":   st.column_config.TextColumn("Code",    width="small"),
            "course_name":   st.column_config.TextColumn("Course",  width="large"),
            "date":          st.column_config.TextColumn("Date",    width="small"),
            "start_time":    st.column_config.TextColumn("Start",   width="small"),
            "end_time":      st.column_config.TextColumn("End",     width="small"),
            "room_name":     st.column_config.TextColumn("Room",    width="medium"),
            "student_count": st.column_config.NumberColumn("Students", width="small"),
            "invigilators":  st.column_config.TextColumn("Invigilators", width="medium"),
        }
    )

with tab3:
    st.markdown('<p class="section-title">Teacher Invigilation Load — Balance Check</p>', unsafe_allow_html=True)
    tdf = pd.read_csv(BASE / "outputs/teacher_load.csv")

    # Summary numbers
    l1, l2, l3 = st.columns(3)
    with l1:
        st.markdown(f'<div class="stat-chip"><div class="stat-chip-label">Total Teachers</div><div class="stat-chip-val">{len(tdf)}</div></div>', unsafe_allow_html=True)
    with l2:
        ok = tdf["within_limit"].sum() if "within_limit" in tdf.columns else "—"
        st.markdown(f'<div class="stat-chip"><div class="stat-chip-label">Within Limit</div><div class="stat-chip-val">{ok}</div></div>', unsafe_allow_html=True)
    with l3:
        avg = tdf["assigned_duties"].mean() if "assigned_duties" in tdf.columns else 0
        st.markdown(f'<div class="stat-chip"><div class="stat-chip-label">Avg Duties</div><div class="stat-chip-val">{avg:.1f}</div></div>', unsafe_allow_html=True)

    st.markdown("<br/>", unsafe_allow_html=True)
    st.dataframe(
        tdf,
        use_container_width=True,
        hide_index=True,
        column_config={
            "teacher_id":      st.column_config.TextColumn("ID",           width="small"),
            "teacher_name":    st.column_config.TextColumn("Name",         width="medium"),
            "assigned_duties": st.column_config.NumberColumn("Assigned",   width="small"),
            "max_duties":      st.column_config.NumberColumn("Max Allowed", width="small"),
            "within_limit":    st.column_config.CheckboxColumn("✓ OK",     width="small"),
        }
    )
