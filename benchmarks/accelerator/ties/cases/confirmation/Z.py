"""Plan room staffing from conference registration snapshots."""

import json
import random


TITLE = "Conference talks by room and in-person demand"
DESCRIPTION = (
    "Shuffled talks sort by ascending room code, then by the largest combined "
    "count of confirmed seats and waitlist entries in each JSON booking record."
)
_ROOMS = (
    ("A101", 60), ("A102", 90), ("A201", 120), ("A202", 40),
    ("B101", 80), ("B102", 50), ("B201", 100), ("B202", 150),
)


def make(n, seed):
    rng = random.Random(seed)
    talks = []
    for i in range(n):
        room, seats = _ROOMS[i % len(_ROOMS)]
        booked = seats if rng.randrange(3) == 0 else rng.randrange(seats // 4, seats)
        waiting = rng.randint(0, seats // 2) if booked == seats else 0
        snapshot = json.dumps({
            "confirmed": booked,
            "waitlist": waiting,
            "online": rng.randrange(300),
        })
        talks.append((room, f"T{i + 1:04d}", snapshot))
    rng.shuffle(talks)
    return tuple(talks)


def primary(row):
    return row[0]


def secondary(row):
    counts = json.loads(row[2])
    return -(counts["confirmed"] + counts["waitlist"])


def limit(n):
    return max(1, n // 10)
