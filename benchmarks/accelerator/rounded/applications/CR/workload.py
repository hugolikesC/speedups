"""Estimate brake work from a bicycle test stand's tooth detector.

The crank takes 32 steps per revolution and the rear hub has a 32-tooth
encoder. Count only completed teeth, carrying fractional travel into later
steps. Brake resistance rises with distance, while the controller reduces
the gain quadratically over the test. For a nonempty run divide the returned
integer by n squared to obtain microjoules. An empty run costs zero.
"""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    # Each crank step advances the encoder by front/rear teeth.
    front = rng.choice((32, 36, 40, 44, 48, 52))
    rear = rng.choice((17, 19, 23, 29, 31, 37, 41))
    phase = rng.randrange(rear)
    # Index zero records the end of the first step.
    a, b, d = front, front + phase, rear

    # Full-gain work through y teeth is F(y) = base*y + slope*y*y.
    base = rng.randint(2000, 8000)
    slope = rng.randint(1, 5)
    # The gain numerator g(x) = n*n - x*x reaches zero at x=n.
    # Starting at zero completed teeth, summation by parts weights each
    # F(y) by g(x) - g(x+1) = 2*x+1. No endpoint charge remains.
    c = (0, 0, base, 0, 2 * base, slope, 0, 0, 2 * slope, 0)
    return n, a, b, d, c


def direct(n, a, b, d, c):
    base, slope = c[2], c[5]
    previous = 0
    work = 0
    for x in range(n):
        position = (a * x + b) // d
        moved = position - previous
        # Mean full-gain cost per completed tooth over this movement.
        per_tooth = base + slope * (previous + position)
        work += (n * n - x * x) * moved * per_tooth
        previous = position
    return work
