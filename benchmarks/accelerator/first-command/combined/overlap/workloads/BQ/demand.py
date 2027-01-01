"""Boat hire reports arriving at a regional desk during a shift handover.

Each of 21 branches sends one snapshot. Its six report numbers cover receipts,
lesson offers, ready boats, shuttle routes, berth rent and kayak deliveries.
A report number at another branch refers to that branch's own figures.

Four branches open the shift with distinct tasks. Sales checks receipts and
lessons. A dispatcher checks ready boats and the shuttle, then a dock clerk
requests the same stock figure. Planners check berths against the fleet.
Delivery staff check kayak loads and the shuttle route.

Later calls favour a few busy marinas. Radio confirmations repeat an earlier
request within this packet. No answer is available before the handover.
This is a synthetic model with no measured field distribution.
"""

from random import Random


def demand(seed, count):
    rng = Random(seed)
    branches = list(range(0, 126, 6))
    rng.shuffle(branches)
    opening = [(0, 1), (2, 3, 2), (4, 2), (5, 3)]
    rng.shuffle(opening)
    jobs = [base + report for base, group in zip(branches, opening)
            for report in group]

    busy = branches[:rng.randint(2, 6)]
    share = rng.randint(3, 8)
    requests = opening + [(2,), (0,), (5,), (1, 2)]
    while len(jobs) < count:
        if rng.randrange(7) == 0:
            age = rng.randint(3, min(18, len(jobs)))
            jobs.append(jobs[-age])
        else:
            base = rng.choice(busy if rng.randrange(10) < share else branches)
            jobs.extend(base + report for report in rng.choice(requests))
    return tuple(jobs[:count])
