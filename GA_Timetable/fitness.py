from typing import List, Dict, Tuple, Set
from data import DAYS, PERIODS, slot_to_day_period

def compute_fitness(
    chromosome: List[int],
    course_codes: List[str],
    global_forbidden: Set[int],
    course_forbidden: Dict[str, Set[int]],
    soft_weights: Dict[str, int],
    hard_penalty: int,
) -> Tuple[int, Dict[str, int]]:
    breakdown = {
        "hard_violations": 0,
        "duplicate_slots": 0,
        "global_forbidden": 0,
        "course_forbidden": 0,
        "soft_bonus": 0,
        "soft_penalty": 0,
        "distinct_days": 0,
        "morning_count": 0,
        "evening_count": 0,
        "consecutive_count": 0,
    }

    seen = set()
    for s in chromosome:
        if s in seen:
            breakdown["duplicate_slots"] += 1
        seen.add(s)

    for s in chromosome:
        if s in global_forbidden:
            breakdown["global_forbidden"] += 1

    for code, slot in zip(course_codes, chromosome):
        if slot in course_forbidden.get(code, set()):
            breakdown["course_forbidden"] += 1

    breakdown["hard_violations"] = breakdown["duplicate_slots"] + breakdown["global_forbidden"] + breakdown["course_forbidden"]

    soft_bonus = 0
    soft_penalty = 0
    day_used = set()
    day_to_periods = {d: [] for d in range(len(DAYS))}

    for slot in chromosome:
        day, period = slot_to_day_period(slot)
        day_used.add(day)
        day_to_periods[day].append(period)
        if period == 0:
            breakdown["morning_count"] += 1
            soft_bonus += int(soft_weights.get("prefer_morning", 0))
        if period == 2:
            breakdown["evening_count"] += 1
            soft_penalty += int(soft_weights.get("avoid_evening", 0))

    breakdown["distinct_days"] = len(day_used)
    soft_bonus += breakdown["distinct_days"] * int(soft_weights.get("spread_days", 0))

    consecutive = 0
    for periods in day_to_periods.values():
        ps = sorted(periods)
        for i in range(1, len(ps)):
            if ps[i] == ps[i-1] + 1:
                consecutive += 1
    breakdown["consecutive_count"] = consecutive
    soft_penalty += consecutive * int(soft_weights.get("avoid_consecutive", 0))

    breakdown["soft_bonus"] = int(soft_bonus)
    breakdown["soft_penalty"] = int(soft_penalty)

    fitness = (soft_bonus - soft_penalty) - (breakdown["hard_violations"] * int(hard_penalty))
    return int(fitness), breakdown
