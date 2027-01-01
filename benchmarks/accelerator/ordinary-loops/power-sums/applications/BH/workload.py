"""Score alignment loss across a simulated inspection probe sweep.

A probe stops at consecutive micrometre marks. At each stop, the loss
in points is the eighth power of the distance from a local reference in
micrometres. A displacement of two micrometres in either direction adds
256 points to the sweep total. A stop on the reference adds nothing.
"""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    start = rng.randint(-8, 2)
    reference = rng.randint(-4, 4)
    return start, start + n, reference


def total(start, stop, reference):
    loss = 0
    for position in range(start, stop):
        offset = position - reference
        square = offset**2
        fourth = square**2
        loss += fourth**2
    return loss


def check(start, stop, reference):
    # Expanding prefix(x+1) - prefix(x) gives x**8 for every integer x.
    # Subtracting the endpoint values also works across the reference.
    def prefix(x):
        return (10*x**9 - 45*x**8 + 60*x**7 - 42*x**5 + 20*x**3 - 3*x) // 90

    return prefix(stop - reference) - prefix(start - reference)
