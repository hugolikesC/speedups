"""Measure display corrections in a toy puzzle with a token and a ghost.

On each turn both advance across matching rows of unit tiles. They start
a fraction of a tile apart and use slightly different fixed-point steps.
A tile index is the floor of the position, so a position just left of
zero belongs to tile -1.

When the tile indices agree, the puzzle shows the token at its exact
position. On disagreement it snaps the token to its own tile's left
edge to highlight that tile. The score sums the distance of those snaps
in token substeps. The ghost uses a finer scale and only decides when
to snap. Display corrections never alter either motion sequence.
"""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    unit = 1 << rng.randint(17, 19)
    fine = 1 << rng.randint(22, 24)
    scale = fine // unit

    # The main step is one substep away from an odd number of eighths.
    # In eight turns it visits a translated grid of eighths with a drift
    # of at most seven substeps. Both ends of the tile are sampled.
    eighths = rng.choice((-7, -5, -3, 3, 5, 7))
    step = eighths * (unit // 8) + rng.choice((-1, 1))
    start = rng.randrange(-unit, unit)

    # The ghost drifts toward the token and eventually passes it.
    # Its odd step has period fine modulo one tile. In the first 1000
    # turns the separation stays between 0.30 and 0.57 tiles, so every
    # block of eight turns has both a snap and an uncorrected reading.
    side = rng.choice((-1, 1))
    lead = rng.randint(5, 9) * (fine // 16)
    drift = rng.choice((3, 5, 7)) * (fine // (1 << 21)) + 1
    ghost = (step * scale - side * drift, start * scale + side * lead, fine)

    # With y = floor((step*x + start)/unit), the distance to the left
    # edge is the nonnegative remainder step*x + start - unit*y.
    snapped = (start, step, -unit, 0, 0, 0, 0, 0, 0, 0)
    return n, (step, start, unit), "!=", ghost, snapped, (0,) * 10


def direct(n, left, rel, right, yes, no):
    step, token, unit = left
    ghost_step, ghost, fine = right
    score = 0
    for _ in range(n):
        tile, fraction = divmod(token, unit)
        if tile != ghost // fine:
            score += fraction
        token += step
        ghost += ghost_step
    return score
