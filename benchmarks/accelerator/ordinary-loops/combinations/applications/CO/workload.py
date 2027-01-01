"""Count river survey samples a field lab can process on collection day.

The weekly schedule gives the number of bottles delivered each day from
Monday through Sunday. A staffing rotation changes the daily limit after
the first third of the survey, rounded down to whole days. Excess bottles
expire that day. The weekday cycle continues across the rotation, even if
the first crew has no days to work.
"""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    requests = [rng.randint(18, 72) for _ in range(5)]
    requests.extend([rng.randint(8, 30), rng.choice((0, 6, 12))])
    start = rng.randrange(7)
    old, new = rng.sample(range(20, 65, 4), 2)
    return n, requests, start, old, new


def total(n, requests, start, old, new):
    pivot = n // 3
    processed = 0
    for day in range(n):
        cap = old if day < pivot else new
        index = (start + day) % 7
        processed += min(requests[index], cap)
    return processed


def check(n, requests, start, old, new):
    # Count each weekday's appearances in the whole survey and the first
    # rotation. Their difference gives its appearances under the new limit.
    weeks, tail = divmod(n, 7)
    early_weeks, early_tail = divmod(n // 3, 7)
    processed = 0
    for weekday, bottles in enumerate(requests):
        offset = (weekday - start) % 7
        days = weeks + (offset < tail)
        early = early_weeks + (offset < early_tail)
        processed += early * min(bottles, old)
        processed += (days - early) * min(bottles, new)
    return processed
