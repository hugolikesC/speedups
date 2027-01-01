"""Budget the internal mail charges for a shared records pouch.

The pouch can pass through intake desks before joining a regular mail round.
Each handoff between buildings costs a flat fee in cents. Handoffs within
one building are free, including the return to the start of a round when
both desks are there. The starting desk alone incurs no charge.
"""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    buildings = rng.randint(1, 12)
    intake = rng.choice((0, 0, 1, 2, 3, 4))

    # The courier visits nearby desks together. A pouch can join mid-visit.
    circuit = []
    for site in range(buildings):
        circuit.extend([site] * rng.randint(1, 5))
    entry = rng.randrange(len(circuit))
    stops = [rng.randrange(buildings) for _ in range(intake)]
    stops.extend(circuit[entry:] + circuit[:entry])

    # Desk IDs are independent of visit order.
    desks = list(range(len(stops)))
    rng.shuffle(desks)
    links = [0] * len(desks)
    kinds = [0] * len(desks)
    for desk, site in zip(desks, stops):
        kinds[desk] = site
    for here, there in zip(desks, desks[1:]):
        links[here] = there
    links[desks[-1]] = desks[intake]
    fee = rng.randrange(35, 201, 5)
    return n, desks[0], links, kinds, fee


def total(n, start, links, kinds, fee):
    total = 0
    state = start
    for step in range(n):
        destination = links[state]
        if kinds[destination] != kinds[state]:
            total += fee
        state = destination
    return total


def check(n, start, links, kinds, fee):
    # Trace one circuit, including its closing handoff, and deduct free moves.
    seen = {}
    sites = []
    desk = start
    while desk not in seen:
        seen[desk] = len(sites)
        sites.append(kinds[desk])
        desk = links[desk]
    entry = seen[desk]
    sites.append(kinds[desk])
    local = [a == b for a, b in zip(sites, sites[1:])]
    if n <= entry:
        free = sum(local[:n])
    else:
        laps, extra = divmod(n - entry, len(local) - entry)
        free = laps * sum(local[entry:]) + sum(local[:entry + extra])
    return (n - free) * fee
