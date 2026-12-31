"""Cross-boundary journey times during city rail maintenance."""

from random import Random


def generate(seed, n):
    """Build a corridor with fixed travel times per adjacent pair of stops."""
    rng = Random(0 if seed is None else seed)
    rail = 90 + rng.getrandbits(6)
    road = rail + 30 + rng.getrandbits(7)
    change = 60 * (3 + rng.getrandbits(3))
    destination, transfer, origin = ("var", 0), ("var", 1), ("var", 2)
    train_leg = ("*", rail, ("-", transfer, origin))
    bus_leg = ("*", road, ("-", destination, transfer))
    bounds = ((n,), (0, 1), (0, 0, 1))
    return bounds, ("+", ("+", train_leg, bus_leg), change)


def direct(bounds, expr):
    """Count a journey from each earlier origin through each transfer stop."""
    legs, change = expr[1], expr[2]
    rail, road = legs[1][1], legs[2][1]
    total = 0
    for destination in range(bounds[0][0]):
        for transfer in range(destination):
            onward = change + road * (destination - transfer)
            for origin in range(transfer):
                total += rail * (transfer - origin) + onward
    return total
