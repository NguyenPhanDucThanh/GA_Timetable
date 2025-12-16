from dataclasses import dataclass
from typing import List, Tuple

DAYS = ["Mon", "Tue", "Wed", "Thu", "Fri"]
PERIODS = ["Morning", "Afternoon", "Evening"]

def slot_to_day_period(slot_idx: int) -> Tuple[int, int]:
    day = slot_idx // len(PERIODS)
    period = slot_idx % len(PERIODS)
    return day, period

def slot_label(slot_idx: int) -> str:
    d, p = slot_to_day_period(slot_idx)
    return f"{DAYS[d]} {PERIODS[p]}"

def all_slots() -> List[int]:
    return list(range(len(DAYS) * len(PERIODS)))

@dataclass(frozen=True)
class Course:
    code: str
    name: str
