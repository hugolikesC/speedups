"""Morning handover at a flower market cooperative.

Each of 21 stall plans has six reports. Order clerks check rebates and
assembly wages, display crews check sampler costs and watering time, and
dispatchers check rentals and routes. A desk may request one report or
both. Each ID is six times the plan number plus the report number. Staff
confirming an unchanged plan repeat an ID. A revision gets its own plan.

The opening queue compares alternatives. Later requests favor a few plans
under discussion, with delayed repeats when supervisors confirm figures.
All requests belong to this packet.

This is a synthetic model with no measured field distribution.
"""

from random import Random


def demand(seed, count):
    rng = Random(seed)
    desks = [(0, 4), (1, 5), (2, 3)]
    plans = [6 * plan for plan in range(21)]
    rng.shuffle(desks)
    rng.shuffle(plans)

    # Each desk reviews one plan and checks one figure on an alternative.
    jobs = []
    for i, pair in enumerate(desks):
        first, second = rng.sample(pair, 2)
        jobs.extend((plans[i] + first, plans[i] + second, plans[i + 3] + second))
    jobs.append(rng.choice(jobs[:3]))  # Confirm an early figure at handover.

    # One desk has a heavier queue. A busy morning may concentrate on
    # just three plans or spread across the cooperative.
    desks.append(desks[0])
    featured = plans[:rng.randint(3, 8)]
    focus = rng.randint(2, 8)
    while len(jobs) < count:
        if rng.randrange(6) == 0:
            jobs.append(jobs[-rng.randint(4, 10)])
            continue
        plan = rng.choice(featured if rng.randrange(10) < focus else plans)
        first, second = rng.sample(rng.choice(desks), 2)
        jobs.append(plan + first)
        if rng.randrange(3):
            jobs.append(plan + second)
    return tuple(jobs[:count])
