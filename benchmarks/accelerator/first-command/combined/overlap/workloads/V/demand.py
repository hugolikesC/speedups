"""Read-only requests from warehouse terminals during a picking wave release.

Each ID is six times an immutable plan number plus the calculation number.
A revised plan gets its own number even if only one load changed. Dispatch
checks transfer work and pallet space for the first two plans. Pickers ask
about aisle travel and tote retrieval for one, while equipment staff check
patrol and conveyor routes for the other. The dock independently asks for
the first plan's pallet space again.

Later reports arrive singly or in departmental pairs. A terminal may follow
up on the current plan, and other terminals can return to any active plan.
The number of active plans varies by shift. No earlier packet is needed.
This synthetic model has no measured field distribution.
"""

from random import Random


def demand(seed, count):
    rng = Random(seed)
    plans = rng.sample(range(21), rng.randint(2, 21))
    first, second = plans[:2]
    dispatch, picking, equipment = (0, 5), (1, 4), (2, 3)
    opening = [
        (first, dispatch), (second, dispatch),
        (first, picking), (second, equipment),
    ]
    rng.shuffle(opening)
    opening.append((first, (5,)))
    jobs = [6 * plan + op for plan, report in opening for op in report]

    reports = (dispatch, picking, equipment, (0,), (3,), (4,), (5,))
    plan = first
    while len(jobs) < count:
        if rng.randrange(3):
            plan = rng.choice(plans)
        jobs.extend(6 * plan + op for op in rng.choice(reports))
    return tuple(jobs[:count])
