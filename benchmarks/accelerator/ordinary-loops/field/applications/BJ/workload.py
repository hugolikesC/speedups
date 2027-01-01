"""Find the largest change in a parcel backlog over three consecutive hours.

Each reading counts parcels received minus parcels sorted in one hour.
A negative answer means the backlog shrank in every three-hour window.
For a shorter log, report the change over all recorded hours, zero if empty.
"""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    changes = [rng.randint(40, 120) - rng.randint(40, 120) for _ in range(n)]
    return (changes,)


def total(changes):
    current = best = sum(changes[:3])
    for hour in range(3, len(changes)):
        current += changes[hour] - changes[hour - 3]
        if current > best:
            best = current
    return best


def check(changes):
    width = min(3, len(changes))
    return max(sum(changes[i:i + width]) for i in range(len(changes) - width + 1))
