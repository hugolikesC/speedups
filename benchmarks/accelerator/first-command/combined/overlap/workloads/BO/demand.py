"""Shift handover at a workshop that makes stepped shelving.

Each plan is a frozen order revision. A quantity edit gets a new plan ID.
The six offsets within a plan request hardware cost, tape length, shift
output, trolley time, film area and packing cost.
At handover, stores and scheduling both need the rush build's trolley time.
Estimating and packing both need film for a separate quote. Each desk sends
its own small report, so their arrival order varies.

Later reports can revisit a plan at another desk or repeat an earlier report
when a second station receives a copy. The number of active revisions and
the share of forwarded reports vary by shift. All reports belong to this
packet. This is a synthetic model with no measured field distribution.
"""

from random import Random


def demand(seed, count):
    rng = Random(seed)
    active = rng.sample(range(21), rng.randint(5, 21))
    rush, quote = active[:2]
    stores = (0, 3)
    schedule = (3, 2)
    dispatch = (2, 5)
    materials = (0, 1, 4)
    packing = (4, 5)
    opening = [
        (rush, stores), (rush, schedule), (rush, dispatch),
        (quote, materials), (quote, packing),
    ]
    rng.shuffle(opening)

    # A single desk can also ask for just a tape, output or crate update.
    requests = (stores, schedule, dispatch, materials, packing, (1,), (2,), (5,))
    forwarded = rng.randint(1, 6)
    reports = []
    jobs = []
    while len(jobs) < count:
        if opening:
            plan, needs = opening.pop()
        elif rng.randrange(10) < forwarded:
            plan, needs = rng.choice(reports)
        else:
            plan, needs = rng.choice(active), rng.choice(requests)
        reports.append((plan, needs))
        jobs.extend(6 * plan + kind for kind in needs)
    return tuple(jobs[:count])
