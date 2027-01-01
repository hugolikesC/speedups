"""Count labels whose print volume increased.

Only labels printed today can have gained tags. Look up yesterday's count
for each of those labels and sum the comparisons directly. This avoids a
second pass over yesterday's labels and a dictionary of positive differences.
"""

from collections import Counter
from itertools import repeat
from operator import gt


def total(yesterday, today):
    if not today:
        return 0
    if not yesterday:
        return len(set(today))

    current = Counter(today)
    previous = Counter(yesterday)
    # Keys and values follow the same insertion order. New labels start at zero.
    prior_counts = map(previous.get, current, repeat(0))
    return sum(map(gt, current.values(), prior_counts))
