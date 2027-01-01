"""A publisher collects report requests before the weekly production meeting.

Each six-job group represents one frozen plan. Its reports cover order
margins, storage, accounts, press scheduling, print quotes and postage, in
that order. A revision gets a separate group. An unchanged quote requested
by two desks is identical even when their other reports differ. The final
two jobs cover margins and storage for backlist orders.

The opening requests cover a launch, a reprint and a bulletin. Later
requests concentrate on those three plans as the deadline approaches.
Everything starts within this packet. This synthetic model has no measured
field distribution.
"""

from random import Random


def demand(seed, count):
    """Return job identifiers in arrival order, keeping separate desk requests."""
    rng = Random(seed)
    plans = rng.sample(range(21), 21)
    launch, reprint, bulletin = plans[:3]
    opening = [
        (launch, (4, 3)),      # Production checks quote and press schedule.
        (reprint, (0, 1, 2)),  # Sales checks margins, stock and cash.
        (bulletin, (2, 5)),    # Circulation checks accounts and postage.
        (launch, (0, 4)),      # Finance checks the same quote against margins.
    ]
    rng.shuffle(opening)
    jobs = [6*plan + report for plan, reports in opening for report in reports]

    # Some weeks approvals dominate. Others bring many alternative plans.
    pressure = rng.randrange(1, 7)
    desks = ((0,), (0, 2), (1, 3), (4, 3), (2, 4), (5,), (5, 2), (0, 4))
    while len(jobs) < count:
        draw = rng.randrange(12)
        if draw == 11:
            jobs.append(126 + rng.randrange(2))
            continue
        focus = pressure + len(jobs)//32
        plan = plans[rng.randrange(3) if draw < focus else rng.randrange(3, 21)]
        jobs.extend(6*plan + report for report in rng.choice(desks))
    return tuple(jobs[:count])
