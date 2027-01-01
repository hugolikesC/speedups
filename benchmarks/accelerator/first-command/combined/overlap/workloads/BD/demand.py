"""Staffing reports from four desks at a science museum.

Each block of six IDs describes a plan in the order shows, tours, rotations,
relief routes, entrance queues and workshop staffing. At opening, admissions
and education compare two attendance forecasts. Show and floor supervisors
both request the same rotation, and the floor supervisor checks the queue.

Later reports cluster around school arrivals or demonstrations. Desks share
the active plan until an update. A coordinator sometimes confirms a recent
figure from an earlier report. All repeats originate inside this packet.
This is a synthetic model with no measured field distribution.
"""

from random import Random


def demand(seed, count):
    rng = Random(seed)
    # There are 21 complete plans among the 128 available identifiers.
    plans = range(0, 126, 6)
    current, alternate = rng.sample(plans, 2)
    opening = [
        (current + 4, alternate + 4),
        (current + 1, current + 5, alternate + 5),
        (current, current + 2),
        (current + 2, current + 3, current + 4),
    ]
    rng.shuffle(opening)
    jobs = [job for report in opening for job in report]

    school = ((4, 1, 5), (1, 5), (4,))
    shows = ((0, 2), (0,), (2, 3))
    reports = school + shows + rng.choice((school, shows))
    update_interval = rng.randint(2, 9)
    while len(jobs) < count:
        if rng.randrange(update_interval) == 0:
            current = rng.choice(plans)
        for operation in rng.choice(reports):
            jobs.append(current + operation)
        if rng.randrange(4) == 0:
            lag = rng.randint(4, min(18, len(jobs)))
            jobs.append(jobs[-lag])
    return tuple(jobs[:count])
