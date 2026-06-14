
from dataclasses import dataclass
from pathlib import Path
from collections import defaultdict
import pandas as pd

@dataclass
class ProjectData:
    base_dir: Path
    raw: pd.DataFrame
    teachers: pd.DataFrame
    course_teachers: pd.DataFrame
    availability: pd.DataFrame
    constraints: pd.DataFrame

    def __post_init__(self):
        self.raw = self.raw.copy()
        self.raw["date"] = pd.to_datetime(self.raw["date"]).dt.strftime("%Y-%m-%d")
        self.courses = self.raw["course_id"].tolist()
        self.course_info = self.raw.set_index("course_id")
        self.rooms = (self.raw[["room_id","room_name","room_capacity","building","room_type"]]
                      .drop_duplicates("room_id").rename(columns={"room_capacity":"capacity"})
                      .sort_values("room_id").reset_index(drop=True))
        self.timeslots = self.raw[["timeslot_id","date","start_time","end_time","slot_name"]].drop_duplicates("timeslot_id").copy()
        self.timeslots["_n"] = self.timeslots["timeslot_id"].str.extract(r"(\d+)").astype(int)
        self.timeslots = self.timeslots.sort_values("_n").drop(columns="_n").reset_index(drop=True)
        self.teacher_ids = self.teachers["teacher_id"].tolist()
        self.slot_ids = self.timeslots["timeslot_id"].tolist()
        self.room_ids = self.rooms["room_id"].tolist()
        self.slot_date = self.timeslots.set_index("timeslot_id")["date"].to_dict()
        self.room_capacity = self.rooms.set_index("room_id")["capacity"].astype(int).to_dict()
        self.room_type = self.rooms.set_index("room_id")["room_type"].to_dict()
        self.max_duties = self.teachers.set_index("teacher_id")["max_duties"].astype(int).to_dict()
        self.teacher_name = self.teachers.set_index("teacher_id")["teacher_name"].to_dict()
        self.available = {(r.teacher_id, r.timeslot_id): bool(r.available) for r in self.availability.itertuples()}
        grouped = self.course_teachers.groupby("course_id")["teacher_id"].apply(set)
        self.course_teacher_set = grouped.to_dict()
        self.teacher_courses = defaultdict(list)
        for course, tids in self.course_teacher_set.items():
            for tid in tids:
                self.teacher_courses[tid].append(course)
        self.cohort_courses = self.raw.groupby("cohort_id")["course_id"].apply(list).to_dict()
        self.slots_by_date = defaultdict(list)
        for slot, date in self.slot_date.items():
            self.slots_by_date[date].append(slot)
        required = {
            "course_id","cohort_id","student_count","exam_duration_hours","exam_type",
            "timeslot_id","room_id","main_teacher_id","required_invigilators"
        }
        missing = required - set(self.raw.columns)
        if missing:
            raise ValueError(f"Dataset is missing columns: {sorted(missing)}")
        if self.raw["course_id"].duplicated().any():
            raise ValueError("course_id must be unique in the updated dataset")

def load_data(base_dir: Path | str) -> ProjectData:
    base = Path(base_dir)
    data = base / "data"
    return ProjectData(
        base_dir=base,
        raw=pd.read_csv(data / "Dataset_CSP_Updated.csv"),
        teachers=pd.read_csv(data / "teachers.csv"),
        course_teachers=pd.read_csv(data / "course_teachers.csv"),
        availability=pd.read_csv(data / "teacher_availability.csv"),
        constraints=pd.read_csv(data / "constraint_rules.csv"),
    )

def slot_duration_hours(start: str, end: str) -> float:
    a = pd.to_datetime(start, format="%H:%M")
    b = pd.to_datetime(end, format="%H:%M")
    return (b-a).total_seconds()/3600
