"""Fabric allowance for trial layouts under two shrinkage estimates.

A synthetic cutting room plans one trial at each length from 1,000 mm
through 1,000 + n - 1 mm. The shop and the mill predict the signed shift
of the far edge after washing, relative to a fixed starting edge. Each
rounds down to whole ticks of 0.1 mm. Shrinkage is negative, so
subtracting the shop shift from the nominal length rounds its allowance
up. When the two rounded shifts disagree in either direction, the room
reserves an extra full-width strip for a wash test. The result is the
total fabric reservation in tenths of a millimetre.
"""

from random import Random


def generate(seed, n):
    rng = Random(seed)

    # The mill stores ticks to eight decimal places. Its nominal
    # rates range from 1.875% to 5.625% shrinkage, with a small adjustment
    # for the weave. The last digit keeps the full 10**8 mark period.
    r = 100_000_000
    grade = rng.choice((3, 5, 7, 9))
    adjustment = 10*rng.randint(-12_000, 12_000) + rng.choice((1, 3, 7, 9))
    p = -(grade*(r//16) + adjustment)
    q = 1000*p + rng.randrange(-r, r)

    # The shop uses binary fixed point. Its first predicted shift is
    # 0.30 to 0.42 ticks higher, to within two binary units, but its
    # slope is more negative by 480 to 721 binary units per mm. The
    # unrounded estimates cross between 111 and 235 m past the start.
    d = 1 << 28
    a = p*d//r - rng.randint(480, 720)
    b = q*d//r + rng.randint(30, 42)*d//100

    # In each block of 16 marks, mill phases are within 0.019 tick of
    # a shifted sixteenth grid, since the grade is odd. In the first
    # 1,000 marks the shop leads by 0.297 to 0.42 tick. Mill phases
    # near 0.25 therefore tie, while those near 0.875 disagree.
    strip = 10*rng.randrange(20, 61, 5)  # whole millimetres to ticks
    yes = (10_000 + strip, 10, -1, 0, 0, 0, 0, 0, 0, 0)
    no = (10_000, 10, -1, 0, 0, 0, 0, 0, 0, 0)
    return n, (a, b, d), "!=", (p, q, r), yes, no


def direct(n, left, rel, right, yes, no):
    """Reserve each layout separately, adding a test strip on disagreement."""
    if rel != "!=":
        raise ValueError("Expected the wash-test disagreement rule")
    a, shop, d = left
    p, mill, r = right
    with_strip, trial_step, trial_shift = yes[:3]
    base, step, shift = no[:3]
    fabric = 0
    for x in range(n):
        y = shop//d
        z = mill//r
        if y != z:
            fabric += with_strip + trial_step*x + trial_shift*y
        else:
            fabric += base + step*x + shift*y
        shop += a
        mill += p
    return fabric
