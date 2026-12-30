"""Repair tickets for shared bicycle workshop tools."""

import random


TITLE = "Bicycle co-op tool repairs by bench and booking slack"
DESCRIPTION = (
    "The co-op groups its full tool repair list alphabetically by workbench. "
    "Each bench sees the smallest margin first, measured as minutes until the "
    "next booking minus estimated repair minutes, with ties in intake order."
)


def make(n, seed):
    rng = random.Random(seed)
    jobs = (
        ("Air", "Replace floor pump hose", 30),
        ("Air", "Renew pump chuck seal", 15),
        ("Cutting", "Replace cable cutter jaws", 45),
        ("Cutting", "Refit hacksaw blade", 15),
        ("Drivetrain", "Change chain breaker pin", 15),
        ("Drivetrain", "Rebuild crank puller", 45),
        ("Wheel", "Align truing stand arms", 60),
        ("Wheel", "Replace tension meter spring", 30),
    )
    tickets = []
    for number in range(1, n + 1):
        bench, task, minutes = rng.choice(jobs)
        # Tool reservations start on the half hour over a six-hour shift.
        due = 30 * rng.randint(1, 12)
        tickets.append((f"R-{number:04d}", bench, task, due, minutes))
    return tuple(tickets)


def primary(row):
    return row[1]


def secondary(row):
    return row[3] - row[4]


def limit(n):
    return None
