"""Net phone support demand during a product rollout."""

from collections import Counter
from itertools import accumulate
from random import Random


def generate(seed, n, horizon):
    rng = Random(seed)
    events = []
    day = max(480, horizon)

    def record(start, stop, demand):
        # A short observation compresses the launch day into coarser ticks.
        if horizon < 480:
            start = start * horizon // 480
            stop = (stop * horizon + 479) // 480
        events.append((start, min(stop, horizon), demand))

    # Announcement, demonstration, setup guide and closing reminder.
    # Each has a nominal minute, audience weight and technical call share.
    waves = ((45, 8, 15), (140, 5, 45), (255, 4, 30), (350, 3, 15))
    waves = waves[:1 + n // 24]
    mass = sum(w for _, w, _ in waves)
    covered = assigned = 0
    for minute, weight, technical in waves:
        covered += weight
        quota = n * covered // mass
        pending = quota - assigned
        assigned = quota
        while pending:
            # Releases roll out to successive audience groups. Each has a
            # staffed support team that can be shared across the launch.
            group = rng.randint(55, 145)
            if pending - group < 16:
                group = pending
            pending -= group
            release = minute * day // 480 + rng.randrange(13)
            if group > 1:
                group -= 1
                contacts = rng.randint(4, 7)
                seats = (group + contacts - 1) // contacts
                record(release - rng.randint(7, 22), release + rng.randint(65, 105), -seats)

            while group:
                response = rng.randrange(20)
                if response < 4:
                    delay = rng.randrange(4)
                elif response < 17:
                    delay = min(rng.randrange(46), rng.randrange(46), rng.randrange(46))
                else:
                    delay = rng.randint(30, 87)

                start = release + delay
                complex_call = rng.randrange(100) < technical
                length = rng.randint(8, 22) if complex_call else rng.randint(2, 7)
                end = start + length
                record(start, end, 1)
                group -= 1
                if group and complex_call and rng.randrange(3) == 0:
                    # A second agent joins briefly before the transfer ends.
                    record(end - rng.randint(1, 4), end, 1)
                    group -= 1

    return horizon, tuple(events)


def direct(horizon, events):
    """Dense reference for short observation windows."""
    changes = [0] * (horizon + 1)
    for start, stop, demand in events:
        changes[start] += demand
        changes[stop] -= demand
    changes.pop()
    return tuple(sorted(Counter(accumulate(changes)).items()))
