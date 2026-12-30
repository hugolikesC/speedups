import random


TITLE = "Volunteer shift timetable by reporting point"
DESCRIPTION = (
    "A weekly volunteer timetable groups shifts by reporting point code, "
    "with the central depot first, and orders each group by day and start time."
)


def make(n, seed):
    rng = random.Random(seed)
    depot_slots = (3 * n + 4) // 5
    rows = []
    for slot in range(1, n + 1):
        # Point zero is the depot. Every tenth local slot shares the preceding site.
        local = max(0, slot - depot_slots)
        point = local - local // 10
        day = rng.randint(1, 7)
        hour = rng.randint(7, 17)
        minute = rng.choice((0, 30))
        duration = rng.choice((90, 120, 180, 240))
        record = f"{day}|{hour:02d}:{minute:02d}|{duration}"
        rows.append((point, record, slot))
    rng.shuffle(rows)
    return tuple(rows)


def primary(row):
    return row[0]


def secondary(row):
    day, start, _duration_minutes = row[1].split("|")
    hour, minute = start.split(":")
    return (int(day) - 1) * 1440 + int(hour) * 60 + int(minute)


def limit(n):
    return None
