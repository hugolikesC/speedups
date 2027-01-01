"""Count ordered three-part test sequences within selected storage buckets.

Bucket p holds p + 3 distinct parts. Each test takes a first, second and
third part from one bucket without replacement. The answer is the number
of possible sequences across the sampled buckets. Shifting the sample
to larger bucket numbers changes the available choices at each visit.
"""

from random import Random


def generate(seed, n, distant):
    rng = Random(seed)
    first = rng.randint(0, 4)
    stride = rng.randint(1, 3)
    if distant:
        first += 10**10
    return first, first + n * stride, stride


def total(first, stop, stride):
    return sum((p + 3) * (p + 2) * (p + 1) for p in range(first, stop, stride))


def check(first, stop, stride):
    """Sum the cubic about the midpoint without rounding half-integers.

    With x = p + 2 each bucket contributes x cubed minus x. Expand about
    the mean of x. Odd deviations cancel, and the mean squared deviation
    is stride squared times (n squared minus one) divided by twelve.
    Doubling the mean gives the integer expression below.
    """
    n = len(range(first, stop, stride))
    twice_mean = 2 * (first + 2) + (n - 1) * stride
    return n * twice_mean * (twice_mean**2 - 4 + stride**2 * (n**2 - 1)) // 8
