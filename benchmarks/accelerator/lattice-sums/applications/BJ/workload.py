"""Count conveyor trays for a packing trial of loose hardware kits.

Each kit has one cap, one clip and several standard pieces. For k kits
the order specifies how many caps are red and how many clips are red.
Each count ranges independently from zero to k. The trial packs one
order per pair of counts, for each of n consecutive order sizes.

Every piece uses one tray slot. Orders cannot share trays. We add a few
spare screws to each order and count every partly filled tray as full.
Adding capacity minus one before floor division gives the ceiling of the
piece count divided by capacity. The spares can add at most one tray.
"""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    capacity = rng.choice((12, 16, 18, 24, 32, 36, 48))
    pieces = rng.choice((5, 7, 11))
    first = rng.randint(1, 6)
    spares = rng.randint(1, 4)

    # Pieces and capacity are coprime, so each cycle visits every fill
    # level. Even a 48-slot tray completes 20 cycles in 1,000 sizes.
    bias = first * pieces + capacity - 1
    left = (pieces, bias, capacity)
    right = (pieces, bias + spares, capacity)

    # k = first + x. Each of (k+1)² orders needs y trays before spares.
    # The cubic term x²y counts trays across the two independent choices.
    h = first + 1
    fits = (0, 0, h*h, 0, 2*h, 0, 0, 1, 0, 0)
    extra = (h*h, 2*h, h*h, 1, 2*h, 0, 0, 1, 0, 0)
    return n, left, "<", right, extra, fits


def direct(n, left, rel, right, yes, no):
    """Check the remaining tray slots at each order size."""
    pieces, bias, capacity = left
    first = (bias - capacity + 1) // pieces
    spares = right[1] - bias
    total = 0
    for x in range(n):
        kits = first + x
        needed = kits * pieces
        trays = (needed + capacity - 1) // capacity
        if trays * capacity - needed < spares:
            trays += 1
        total += trays * (kits + 1) * (kits + 1)
    return total
