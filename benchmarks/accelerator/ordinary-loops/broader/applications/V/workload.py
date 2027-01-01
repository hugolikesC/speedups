"""Find the largest five-minute increase in a support desk's backlog.

Each minute's reading counts tickets opened minus tickets closed. Windows
start one minute apart. If the backlog shrinks in every complete window,
the answer is negative. Return zero when there is no complete window.
"""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    changes = []
    # Incoming traffic varies from one quarter hour to the next.
    for start in range(0, n, 15):
        arrival_limit = rng.randint(4, 16)
        for _ in range(min(15, n - start)):
            opened = rng.randint(0, arrival_limit)
            closed = rng.randint(0, 10)
            changes.append(opened - closed)
    return changes, 5


def total(changes, minutes):
    if len(changes) < minutes:
        return 0

    window = sum(changes[:minutes])
    largest = window
    for end in range(minutes, len(changes)):
        window += changes[end] - changes[end - minutes]
        if window > largest:
            largest = window
    return largest


def check(changes, minutes):
    starts = range(len(changes) - minutes + 1)
    return max((sum(changes[i:i + minutes]) for i in starts), default=0)
