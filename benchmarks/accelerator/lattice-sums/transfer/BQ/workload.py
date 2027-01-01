"""Score a moving checkpoint in a synthetic replay on an unwrapped track.

The reference starts at zero and advances a signed number of subcells per
tick. A track cell contains 256 subcells. The renderer and the simulation
extrapolate with different clock and starting errors, using 22 and 23
fractional bits per cell. Both round down to the containing cell, including
at negative positions.

Score the renderer's squared error in subcells, measured from its cell
centre to the reference. When the two cells disagree, one or two extra
replay views each incur the same error plus a penalty of 65,536 square subcells.
Multiply the charge by the tick number starting at one to give more
weight to errors that persist late in the replay.
"""

from random import Random


def _rule(speed, extra_views):
    # Expand (x+1) * (views*(256*y+128-speed*x)^2 + extra_views*256^2).
    views = 1 + extra_views
    base = views * 128**2 + extra_views * 256**2
    linear = -views * 256 * speed
    square = views * speed * speed
    cell = views * 256**2
    return (base, base + linear, cell, linear + square, cell + 2*linear,
            cell, square, 2*linear, cell, 0)


def generate(seed, n):
    rng = Random(seed)
    speed = rng.choice((-1, 1)) * rng.randrange(71, 122, 2)
    side = rng.choice((-1, 1))
    d, r = 1 << 22, 1 << 23

    # Opposite clock errors close the initial gap, then reverse the order.
    # The gap starts at 32 to 60 subcells and closes at 13 to 27 units
    # of 2**-23 cells per tick. Both rate numerators are odd, so the
    # cell increments have periods d and r, with joint period r.
    a = speed * (d // 256) + side * rng.randrange(3, 8, 2)
    b = -side * rng.randint(16, 30) * (d // 256)
    p = speed * (r // 256) - side * rng.randrange(7, 14, 2)
    q = side * rng.randint(16, 30) * (r // 256)

    # In the first thousand ticks each phase drifts by under half a
    # subcell. Within 15 subcells of a boundary the two estimates
    # disagree. Beyond 30 they agree. Odd speed visits all residues
    # every 256 ticks. Steps of 71 to 121 keep disagreements isolated.
    extra_views = rng.randint(1, 2)
    return n, (a, b, d), "!=", (p, q, r), _rule(speed, extra_views), _rule(speed, 0)


def direct(n, left, rel, right, yes, no):
    """Walk the two fixed-point positions and score the displayed centres."""
    a, render, d = left
    p, simulation, r = right
    # The renderer's speed bias is below half a subcell per tick.
    speed = (256 * a + d // 2) // d
    # The xy² coefficient is 256² for each charged view.
    extra_views = yes[8] // no[8] - 1
    score = 0
    for x in range(n):
        cell = render // d
        error = 256 * cell + 128 - speed * x
        charge = error * error
        if cell != simulation // r:
            charge += extra_views * (charge + 256**2)
        score += (x + 1) * charge
        render += a
        simulation += p
    return score
