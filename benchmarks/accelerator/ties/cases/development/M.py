import json
import random


TITLE = "Commuter arrivals on paired station platforms"
DESCRIPTION = (
    "Shuffled train records from two commuter lines at one station sort by scheduled "
    "arrival minute across service days, then by signed delay in seconds from each JSON report."
)


def make(n, seed):
    rng = random.Random(seed)
    rows = []
    for i in range(n):
        slot, branch = divmod(i, 2)
        # Both lines arrive every five minutes from 05:00 through 23:55.
        day, within_day = divmod(slot, 19 * 12)
        minute = day * 1440 + 5 * 60 + within_day * 5
        delay = rng.choice((-30, -15, 0, 0, 0, 0, 15, 30, 45, 60, 90, 120, 180))
        report = json.dumps({"platform": branch + 1, "delay_s": delay})
        rows.append((minute, ("North", "West")[branch], report))
    rng.shuffle(rows)
    return tuple(rows)


def primary(row):
    return row[0]


def secondary(row):
    return json.loads(row[2])["delay_s"]


def limit(n):
    return min(n, 64)
