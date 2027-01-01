"""Read-only planning reports at a textile studio.

Each of seven designs has three fabric options. Six consecutive identifiers
belong to one design and fabric choice, in order of cost, swatch area, print
alignment, cutting waste, press time and carton cost.

At shift change the sample, print and finishing desks review different
tickets. A supervisor then reopens one report from the first desk. Later a
desk can pick up an upstream ticket, pull one from its queue, compare a
different fabric or recheck a single figure. Busy shifts change tickets more
often. This is a synthetic model with no measured field distribution.
"""

from random import Random


def demand(seed, count):
    rng = Random(seed)
    reports = ((0, 1), (1, 2, 3), (3, 4, 5))
    active = [3 * design + rng.randrange(3) for design in rng.sample(range(7), 3)]
    turnover = rng.randint(2, 7)
    jobs = []

    def review(desk):
        jobs.extend(6 * active[desk] + kind for kind in reports[desk])

    for desk in rng.sample(range(3), 3):
        review(desk)
    jobs.append(rng.choice(jobs[:2]))

    while len(jobs) < count:
        desk = rng.randrange(3)
        ticket = active[desk]
        event = rng.randrange(10)
        if event < turnover:
            if desk > 0 and rng.randrange(2):
                active[desk] = active[desk - 1]
            else:
                active[desk] = rng.randrange(21)
        elif event < turnover + 2:
            design, fabric = divmod(ticket, 3)
            active[desk] = 3 * design + (fabric + 1) % 3
        else:
            jobs.append(6 * ticket + rng.choice(reports[desk]))
            continue
        review(desk)

    return tuple(jobs[:count])
