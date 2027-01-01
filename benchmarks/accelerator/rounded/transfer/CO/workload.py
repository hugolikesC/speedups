"""Unused freight capacity at a mill dispatching metal stock in tonne crates.

The carrier adds a fixed kilogram allowance between loading shifts. Only full
crates can leave, so unused capacity carries forward. Each shift incurs a
charge in hundredths of a cent for the empty kilograms. The tariff adds one
unit per squared kilogram to a base price per kilogram, penalizing large gaps.
"""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    d = 1000
    a = rng.randrange(173, 472, 2)
    b = rng.randint(0, 420)  # Capacity available at the first loading shift.
    price = rng.randint(25, 150)

    # y counts all crates released through shift x. The unused allowance
    # is r = a*x + b - d*y. Expand r*(price + r) in the supplied basis.
    linear = 2 * b + price
    c = (b * (b + price), a * linear, -d * linear,
         a * a, -2 * a * d, d * d, 0, 0, 0, 0)
    return n, a, b, d, c


def direct(n, a, b, d, c):
    price = -c[2] // d - 2 * b
    available = b
    charge = 0
    for _ in range(n):
        crates = available // d
        unused = available - crates * d
        charge += unused * price + unused * unused
        available = unused + a
    return charge
