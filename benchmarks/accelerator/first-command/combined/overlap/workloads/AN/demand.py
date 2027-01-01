"""Reports from a theatre rehearsal where crews compare prop change plans.

Each block of six identifiers holds one plan's handling work, drill time,
cart stock, cue timing, pay and return time, in that order. Direction and
production both request cue timing when comparing two versions. Props also
checks the carts for the leading version. Later reports follow revisions,
with occasional late questions about the previous version. Repeated requests
arise within this packet. This model has no measured field distribution.
"""

from random import Random


def demand(seed, count):
    rng = Random(seed)
    # Use complete plans only. Each department sends its own small report.
    plans = list(range(0, 126, 6))
    rng.shuffle(plans)
    current, previous = plans.pop(), plans.pop()
    direction = (1, 3)
    production = (3, 4)
    props = (0, 2, 5)
    opening = [(current, props), (current, direction), (previous, direction),
               (current, production), (previous, production)]
    rng.shuffle(opening)
    jobs = [plan + op for plan, report in opening for op in report]

    # A technical run can settle quickly or keep changing between retakes.
    revision = rng.choice((8, 18, 35, 50))
    followups = (direction, production, props, (3,), (2, 5), (1,), (4, 5))
    while len(jobs) < count:
        event = rng.randrange(100)
        if plans and event < revision:
            current, previous = plans.pop(), current
        plan = previous if event >= 80 else current
        jobs.extend(plan + op for op in rng.choice(followups))
    return tuple(jobs[:count])
