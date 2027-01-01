"""Find the longest streak of clear days on a production line.

Each entry represents one calendar day in chronological order. A 1 means
the line met its production target and a 0 means it missed that day's
target. The answer is the largest number of consecutive days meeting the
target, or zero if there were no clear days.
"""

from random import Random


def generate(seed, n):
    """Simulate occasional delays that can carry over into the next day."""
    rng = Random(seed)
    days = []
    for _ in range(n):
        miss_percent = 30 if days and days[-1] == 0 else 5
        days.append(int(rng.randrange(100) >= miss_percent))
    return (days,)


def total(days):
    longest = current = 0
    for clear in days:
        if clear:
            current += 1
            if current > longest:
                longest = current
        else:
            current = 0
    return longest


def check(days):
    # Virtual misses just outside the schedule include both edge streaks.
    misses = [-1]
    misses.extend(i for i, clear in enumerate(days) if not clear)
    misses.append(len(days))
    return max(right - left - 1 for left, right in zip(misses, misses[1:]))
