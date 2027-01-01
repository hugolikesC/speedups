"""How far over the exhibit guide's walking allowance are the next n stops?

Each newly entered gallery costs its walking distance minus the guide's
30 metres. Negative values mean a shorter walk. The visitor has already
covered the starting gallery. The route ends at a sales stall where no
more walking is needed. The seed varies gallery lengths, starting point,
number of galleries, signposted shortcuts and the stall's location.
"""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    galleries = rng.randint(1, 18) * rng.randint(1, 6)
    order = list(range(galleries + 1))
    rng.shuffle(order)
    stall = order[-1]
    links = [stall] * len(order)
    extra_metres = [0] * len(order)
    for position, gallery in enumerate(order[:-1]):
        advance = rng.choice((1, 1, 1, 1, 2, 3))
        links[gallery] = order[min(position + advance, galleries)]
        extra_metres[gallery] = rng.randint(12, 52) - 30
    return n, rng.choice(order), links, extra_metres


def total(n, initial, links, extra_metres):
    result = 0
    gallery = initial
    for i in range(n):
        gallery = links[gallery]
        result += extra_metres[gallery]
    return result


def check(n, initial, links, extra_metres):
    # Combine walks of 1, 2, 4, ... stops using the set bits of n.
    destinations = links
    costs = [extra_metres[stop] for stop in links]
    offset = 0
    while n:
        if n & 1:
            offset += costs[initial]
            initial = destinations[initial]
        n //= 2
        if n:
            costs = [cost + costs[end] for cost, end in zip(costs, destinations)]
            destinations = [destinations[end] for end in destinations]
    return offset
