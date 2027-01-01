"""Reports from a scenic railway comparing a regular and a relief timetable.

Each plan has six read-only checks in order of job ID remainder modulo six.
They cover transfers, excursions, fleet rotation, route times, ticket desk
work and feeder queues. An ID names a plan and one check, so two desks
can request identical work. A revised plan gets a different ID group.

All reports belong to one packet. This model has no measured field distribution.
"""

from random import Random


def demand(seed, count):
    rng = Random(seed)
    plans = rng.sample(range(21), 21)
    regular, relief = plans.pop(), plans.pop()

    # Dispatch checks both rosters. The feeder and ticket desks independently
    # ask about regular transfers. The tour desk prices the relief excursion.
    opening = [(regular, (2, 3)), (relief, (2, 3)), (regular, (0, 5)),
               (regular, (0, 4)), (relief, (1, 4))]
    rng.shuffle(opening)

    # A changeable day brings more revisions. A delayed station feed can
    # resend an earlier report even after another plan has taken its place.
    revision_chance = rng.randint(1, 6)
    resend_chance = rng.randint(1, 3)
    reports = ((0, 5), (2, 3), (1, 4), (0, 4, 5), (3,), (5,), (0,), (2,))
    history = []
    jobs = []
    while len(jobs) < count:
        if opening:
            plan, checks = opening.pop()
        elif rng.randrange(10) < resend_chance:
            plan, checks = rng.choice(history[-8:])
        else:
            if plans and rng.randrange(10) < revision_chance:
                regular, relief = relief, plans.pop()
            plan = relief if rng.randrange(4) == 0 else regular
            checks = rng.choice(reports)
        history.append((plan, checks))
        jobs.extend(6 * plan + check for check in checks)
    return tuple(jobs[:count])
