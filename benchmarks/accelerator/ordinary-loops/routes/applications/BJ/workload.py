"""How many seconds of timetable slack does a trainset have over n legs?

A depot runs several shuttle services. A trainset may cover a few feeder
legs before repeating one to four round trips. Each leg's margin is the
scheduled time to the next departure less expected running and turnaround
time. A busy stop can use more than its allowance. The other terminus
provides recovery time. The sum measures net slack across the schedule,
so it allows a surplus on one leg to offset a deficit on another.
"""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    starts = []
    margins = []
    links = []
    for _ in range(rng.randint(3, 8)):
        starts.append(len(margins))
        for _ in range(rng.randrange(5)):
            margins.append(15 * rng.randint(-4, 6))

        first_shuttle = len(margins)
        for _ in range(rng.randint(1, 4)):
            margins.append(-15 * rng.randint(1, 8))
            margins.append(15 * rng.randint(1, 12))
        links.extend(range(starts[-1] + 1, len(margins)))
        links.append(first_shuttle)

    # Timetable identifiers interleave legs from different services.
    ids = list(range(len(links)))
    rng.shuffle(ids)
    next_leg = [0] * len(ids)
    slack = [0] * len(ids)
    for leg, number in enumerate(ids):
        next_leg[number] = ids[links[leg]]
        slack[number] = margins[leg]
    return n, ids[rng.choice(starts)], next_leg, slack


def total(n, initial_leg, next_leg, slack):
    seconds = 0
    leg = initial_leg
    for i in range(n):
        seconds += slack[leg]
        leg = next_leg[leg]
    return seconds


def check(n, initial_leg, next_leg, slack):
    """Count complete shuttle rotations and read the remainder from a prefix."""
    first_visit = {}
    prefix = [0]
    leg = initial_leg
    while leg not in first_visit:
        first_visit[leg] = len(prefix) - 1
        prefix.append(prefix[-1] + slack[leg])
        leg = next_leg[leg]

    start = first_visit[leg]
    if n < start:
        return prefix[n]
    turns, tail = divmod(n - start, len(prefix) - 1 - start)
    return turns * (prefix[-1] - prefix[start]) + prefix[start + tail]
