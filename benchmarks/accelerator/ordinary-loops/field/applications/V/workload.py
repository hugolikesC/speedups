"""Count complete monitoring intervals with fewer than k missing readings.

A network monitor records one round-trip time in milliseconds per minute.
A timeout is recorded as -1. Each minute can start a new interval of the
requested duration in minutes. Overlapping intervals count separately.
"""

from random import Random


def generate(seed, n):
    """Simulate isolated timeouts and occasional short outages."""
    rng = Random(seed)
    durations = [d for d in (5, 15, 30, 60, 120) if d <= n]
    duration = rng.choice(durations or [1])
    allowed_percent = rng.choice((0, 5, 10))
    k = duration * allowed_percent // 100 + 1

    readings = []
    outage = 0
    for _ in range(n):
        if not outage and rng.randrange(180) == 0:
            outage = rng.randint(2, 10)
        if outage:
            readings.append(-1)
            outage -= 1
        elif rng.randrange(100) == 0:
            readings.append(-1)
        else:
            readings.append(rng.randint(8, 95))
    return readings, duration, k


def total(readings, duration, k):
    """Slide the interval by one minute, updating the number of timeouts."""
    if len(readings) < duration:
        return 0
    missing = readings[:duration].count(-1)
    count = int(missing < k)
    for end in range(duration, len(readings)):
        missing -= readings[end - duration] == -1
        missing += readings[end] == -1
        count += missing < k
    return count


def check(readings, duration, k):
    """Count successful measurements independently in each full interval."""
    required = duration - k + 1
    count = 0
    for start in range(len(readings) - duration + 1):
        window = readings[start:start + duration]
        if sum(delay >= 0 for delay in window) >= required:
            count += 1
    return count
