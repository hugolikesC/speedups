"""Quote restocking fees for display bundles laid out across equal shelves.

Each pack takes one slot. The first shelf already has a filled prefix.
Bundle x starts at slot prefix + width*x and includes width consecutive
slots, numbered from zero across the whole display. Floor division by
capacity gives shelf y for its last pack and shelf z for its first pack.
A bundle ending flush with the shelf edge stays on one shelf.

All fees are in thousandths of a cent. Every bundle has a standard fee.
If y > z the crew splits the tray and places the overflow by hand from
the start of the next shelf. This synthetic quote adds a transfer fee
and a reach surcharge of 6*rate*j² for the jth hand placement, starting
at one. For k spilled packs the surcharge totals rate*k*(k+1)*(2*k+1).

Coprime width and capacity visit each starting slot once per capacity
bundles. Exactly width-1 starts spill in each period of at most 28 bundles.
At least 35 complete periods fit in 1000 bundles, each with both outcomes.
"""

from math import gcd
from random import Random


def generate(seed, n):
    rng = Random(seed)
    capacity = rng.randint(12, 28)
    widths = (3, 4, 5, 6, 8, 10, 12)
    width = rng.choice(tuple(w for w in widths
                             if 2*w <= capacity and gcd(w, capacity) == 1))
    prefix = rng.randrange(capacity)
    standard = width * rng.randint(200, 650)
    transfer = rng.randint(5000, 10000)
    rate = rng.randint(1, 3)

    # On a split, k = b + width*x - capacity*y. Expand the cubic at b.
    b = prefix + width
    constant = standard + transfer + rate*b*(b+1)*(2*b+1)
    linear = rate*(6*b*(b+1) + 1)
    square = rate*(6*b + 3)
    cube = 2*rate
    w, c = width, capacity
    yes = (constant, linear*w, -linear*c,
           square*w*w, -2*square*w*c, square*c*c,
           cube*w**3, -3*cube*w*w*c, 3*cube*w*c*c, -cube*c**3)
    no = (standard, 0, 0, 0, 0, 0, 0, 0, 0, 0)
    return n, (w, b-1, c), ">", (w, prefix, c), yes, no


def direct(n, left, rel, right, yes, no):
    """Track filled slots and charge each split on the generated layouts."""
    width, filled, capacity = right
    b = filled + width
    assert rel == ">" and left == (width, b-1, capacity)
    # The y³ coefficient gives the rate, then the constant gives the fee.
    rate = -yes[9] // (2*capacity**3)
    transfer = yes[0] - no[0] - rate*b*(b+1)*(2*b+1)
    total = n * no[0]
    for _ in range(n):
        filled += width
        if filled >= capacity:
            filled -= capacity
            if filled:
                total += transfer + rate*filled*(filled+1)*(2*filled+1)
    return total
