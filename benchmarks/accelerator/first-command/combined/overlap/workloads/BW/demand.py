"""Morning requests for one records archive snapshot.

Each wing has six jobs starting at six times its number. The reading room
checks old labels (3) and estimates retrieval time (0). Facilities estimates
rack scans (1) and lighting (4). Receiving plans cart trips (5) and box
circulation (2). At opening, two wings need pulls, a third needs a rack
inspection and a fourth has a delivery.
A supervisor requests the first pull estimate again a few arrivals later.

Later tickets ask one or both questions for a wing. A few wings handling
priority collections attract a varying share of traffic. Follow-ups repeat
one earlier request within this packet, with no prior answers assumed.
This is a synthetic model with no measured field distribution.
"""

from random import Random


def demand(seed, count):
    rng = Random(seed)
    wings = rng.sample(range(21), rng.randint(8, 21))
    reading, facilities, receiving = (3, 0), (1, 4), (5, 2)
    opening = [(wings[1], reading), (wings[2], facilities), (wings[3], receiving)]
    rng.shuffle(opening)
    first = 6 * wings[0]
    jobs = [first + 3, first]
    for wing, pair in opening:
        jobs.extend(6 * wing + kind for kind in pair)
    jobs.insert(rng.randint(4, 8), first)

    priority = rng.sample(wings, rng.randint(1, 3))
    share = rng.randint(15, 70)
    desks = (reading, reading, facilities, receiving)
    while len(jobs) < count:
        if rng.randrange(8) == 0:
            delay = rng.randint(3, min(18, len(jobs)))
            jobs.append(jobs[-delay])
            continue
        wing = rng.choice(priority if rng.randrange(100) < share else wings)
        pair = rng.choice(desks)
        if rng.randrange(3) == 0:
            jobs.append(6 * wing + rng.choice(pair))
        else:
            jobs.extend(6 * wing + kind for kind in pair)
    return tuple(jobs[:count])
