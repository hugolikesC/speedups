"""Price late additions to a print studio's artwork orders.

Successive editions have more framed prints and larger dimensions. Each
order already has slotted crates booked for its main edition. The artist
then adds several matching proofs. Bookings round up to whole crates by
adding capacity minus one before integer division. The proofs can force
at most one extra crate.

Each proof needs a label. Opening another crate also incurs a rush fee
and requires a full-size foam blank in each of its unfilled slots. Prices
use hundredths of a cent. Frame dimensions count 5 mm grid steps, so a
blank costs its area in grid squares times the foam rate.
"""

from math import gcd
from random import Random


def generate(seed, n):
    rng = Random(seed)
    capacity = rng.choice((8, 9, 10, 12, 14, 16))
    # Coprime growth visits every fill level once per capacity orders.
    # Exactly as many orders spill in each cycle as there are proofs.
    growth = rng.choice([g for g in range(1, 7) if gcd(g, capacity) == 1])
    first = rng.randint(6, 18)
    proofs = rng.randint(1, capacity // 2)
    booked = (growth, first + capacity - 1, capacity)
    full = (growth, first + proofs + capacity - 1, capacity)

    labels = proofs * rng.randint(25, 60) * 100
    rush = rng.randint(12, 30) * 10000
    width, height = rng.randint(28, 44), rng.randint(36, 60)
    dw, dh = rng.randint(1, 2), rng.randint(1, 2)
    rate = rng.randint(5, 10)
    # Price of one blank is the product of two linearly growing sides.
    base = rate * width * height
    linear = rate * (dw*height + dh*width)
    quadratic = rate * dw * dh

    # A new crate leaves capacity*y - initial - growth*x slots empty.
    initial = first + proofs
    yes = (labels + rush - initial*base,
           -growth*base - initial*linear, capacity*base,
           -growth*linear - initial*quadratic, capacity*linear, 0,
           -growth*quadratic, capacity*quadratic, 0, 0)
    no = (labels,) + (0,)*9
    return n, full, ">", booked, yes, no


def direct(n, left, rel, right, yes, no):
    """Try the proofs in the spare slots of each existing booking."""
    growth, offset, capacity = right
    quantity = offset - capacity + 1
    proofs = left[1] - offset
    # The coefficients of y, xy and x²y recover the per-blank prices.
    base = yes[2] // capacity
    linear = yes[4] // capacity
    quadratic = yes[7] // capacity
    rush = yes[0] - no[0] + (quantity + proofs)*base

    cost = n * no[0]
    for x in range(n):
        spare = (-quantity) % capacity
        if proofs > spare:
            blanks = capacity - (proofs - spare)
            price = base + x*(linear + x*quadratic)
            cost += rush + blanks*price
        quantity += growth
    return cost
