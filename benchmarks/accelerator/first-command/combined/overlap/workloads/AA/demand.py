"""Planning tickets arriving together at a pottery studio.

Each of 21 possible order snapshots has six reports in order of clay,
wrapping paper, kiln schedule, shelf picking, decoration and shipping
weight. A revision gets a separate snapshot. Two desks consulting the
same report on the same snapshot submit identical work.

At shift change the clay and painting desks both check the kiln plan
for one order. Dispatch reviews a packed order and sales quotes a third.
Later tickets favor two priority orders. A supervisor sometimes requests
a second copy of a recent ticket. Each packet starts independently.
This is a synthetic model with no measured field distribution.
"""

from random import Random


def demand(seed, count):
    rng = Random(seed)
    orders = rng.sample(range(21), rng.randint(5, 21))
    firing, packed, quote = orders[:3]
    opening = [(firing, (0, 2)), (firing, (2, 4)),
               (packed, (1, 3, 5)), (quote, (0, 4))]
    rng.shuffle(opening)

    # Different shifts divide attention differently between urgent orders
    # and the full list. A desk asks only for reports relevant to its task.
    priority = rng.uniform(0.15, 0.65)
    reports = ((0, 2), (4, 2), (0, 4), (3, 1), (1, 5), (3, 5), (2,), (5,))
    recent = []
    jobs = []
    while len(jobs) < count:
        if opening:
            order, fields = opening.pop()
        elif rng.randrange(8) == 0:
            order, fields = rng.choice(recent[-6:])
        else:
            order = rng.choice(orders[:2] if rng.random() < priority else orders)
            fields = rng.choice(reports)
        recent.append((order, fields))
        jobs.extend(6 * order + field for field in fields)
    return tuple(jobs[:count])
