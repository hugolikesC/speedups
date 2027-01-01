"""Count how many seconds the desk at a shared workshop needs staffing.

Each reservation covers a workstation from its start second up to, but
excluding, its end second. Times are measured from opening. If several
stations are booked at once, that time counts only once for the desk.
"""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    # Each hour has 45 minutes for bookings, then a break for cleanup.
    # Reservations arrive out of order and use 15-second increments.
    hours = (n + 23) // 24
    slots = 45 * 60 // 15
    starts = []
    ends = []
    for _ in range(n):
        hour = rng.randrange(hours)
        duration = rng.randint(4, 24)
        first_slot = rng.randint(0, slots - duration)
        start = hour * 3600 + first_slot * 15
        starts.append(start)
        ends.append(start + duration * 15)
    return starts, ends


def total(starts, ends):
    seconds = 0
    covered_until = None
    for start, end in sorted(zip(starts, ends, strict=True)):
        if covered_until is not None and start < covered_until:
            start = covered_until
        if end > start:
            seconds += end - start
            covered_until = end
    return seconds


def check(starts, ends):
    occupied = set()
    for start, end in zip(starts, ends, strict=True):
        occupied.update(range(start, end))
    return len(occupied)
