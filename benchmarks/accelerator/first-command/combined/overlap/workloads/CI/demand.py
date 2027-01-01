"""Reports for a museum display handover, in arrival order.

Each gallery plan has six job IDs. Fitters check mount space and backdrop
prices, attendants check paired reading times and inspection routes, and
conservators check light exposure and humidity probe wiring. Each desk files
both checks for one gallery and a single open item for another. A supervisor
forwards one of these reports unchanged. The reports can arrive in any order.

Later requests mix new checks on the active plans with copies sent to other
staff. A copy refers to the exact same plan and calculation within this
packet. The number of active galleries and the forwarding rate vary by
handover. This is a synthetic model with no measured field distribution.
"""

from random import Random


def demand(seed, count):
    rng = Random(seed)
    galleries = rng.sample(range(21), rng.randint(4, 21))
    desks = ((0, 4), (1, 3), (2, 5))
    reports = []
    for pair in desks:
        first, second = rng.sample(galleries, 2)
        reports.append(tuple(6*first + op for op in pair))
        reports.append((6*second + rng.choice(pair),))
    reports.append(rng.choice(reports))
    rng.shuffle(reports)
    jobs = [job for report in reports for job in report]

    forward = rng.randint(1, 4)
    while len(jobs) < count:
        if rng.randrange(10) < forward:
            jobs.append(jobs[-rng.randint(1, min(16, len(jobs)))])
        else:
            base = 6*rng.choice(galleries)
            pair = rng.choice(desks)
            if rng.randrange(3):
                jobs.append(base + rng.choice(pair))
            else:
                jobs.extend(base + op for op in pair)
    return tuple(jobs[:count])
