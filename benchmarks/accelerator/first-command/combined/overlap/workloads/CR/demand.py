"""Locker clearance reports arriving at a shift change.

Each district plan has six job IDs. Expiry alerts request a parcel forecast
and pickup windows. Couriers need route times and wages. The depot estimates
cage handling and checks the invoice. Several locker banks can report against
the same plan, while a revised plan gets a separate ID group. A delayed
acknowledgement can prompt a repeat of just one calculation.

This is a synthetic model with no measured field distribution. Each packet
starts with fresh reports and assumes no answers from previous packets.
"""

from random import Random


def demand(seed, count):
    rng = Random(seed)
    # Use complete six-job plans. Two busy districts generate extra alerts.
    plans = rng.sample(range(21), rng.randint(8, 21))
    busy = plans[:2]
    surge = rng.randint(1, 6)
    checks = ((2, 1), (3, 4), (5, 0))

    # Four distinct plans are in handover, covering all three work queues.
    # One early query is reissued after reports from other districts arrive.
    opening = [*checks, rng.choice(checks)]
    rng.shuffle(opening)
    jobs = [6 * plan + op for plan, pair in zip(plans, opening) for op in pair]
    jobs.insert(rng.randint(5, 8), rng.choice(jobs[:2]))

    while len(jobs) < count:
        if rng.randrange(8) == 0:
            delay = rng.randint(2, min(18, len(jobs)))
            jobs.append(jobs[-delay])
            continue

        plan = rng.choice(busy if rng.randrange(10) < surge else plans)
        pair = rng.choice(checks)
        if rng.randrange(3) == 0:
            # A desk following up a single estimate asks for just that field.
            jobs.append(6 * plan + rng.choice(pair))
        else:
            jobs.extend(6 * plan + op for op in pair)

    return tuple(jobs[:count])
