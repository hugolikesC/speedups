from datetime import datetime, timezone
from random import Random


TITLE = "Telescope targets by survey field and follow-up deadline"
DESCRIPTION = (
    "Sort the shuffled telescope catalogue by survey field number, then by "
    "follow-up deadline after converting local observatory times to UTC."
)


def make(n, seed):
    rng = Random(seed)
    rows = []
    for i in range(n):
        field = 1 + i // 4
        hour = rng.randrange(24)
        offset = rng.choice(("-07:00", "+00:00", "+02:00", "+08:00"))
        deadline = f"2031-04-12T{hour:02d}:00:00{offset}"
        rows.append((field, deadline, f"OBJ-{i + 1:05d}"))
    rng.shuffle(rows)
    return tuple(rows)


def primary(row):
    return row[0]


def secondary(row):
    return datetime.fromisoformat(row[1]).astimezone(timezone.utc).isoformat()


def limit(n):
    return min(20, n)
