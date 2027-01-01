"""A cubic charge is allowed, but a one-dimensional guard must have
degree at most two after subtracting its right side from its left.
These comparisons retain a cubic or higher term even after cancellation.
"""

from random import Random


def cases(seed):
    rng = Random(seed)
    guards = (
        "x**3 < k",
        "k >= (x - 2)**3",
        "x*x*x == k*x",
        "(x - k)*(x - 1)*(x + 2) != 0",
        "x**2 + k <= (x - k)**2 * (x + 1)",
        "-(x - k)**3 > x - k",
        # The leading coefficients differ by one.
        "k*(x - 1)**3 == (k - 1)*x**3 + 1",
        # The fourth powers cancel, leaving a cubic difference.
        "(x + 1)**2 * (x - k)**2 > x**2 * (x - k)**2",
        # Higher degrees built entirely from permitted exponents.
        "(x**2 - k)**2 <= 2*x**2",
        "x**2 * (x - k)**3 != x**3 * (x + 1)",
        "(x**2 - k)**3 >= x + k",
    )
    for guard in guards:
        n = rng.randint(16, 64)
        k = rng.randint(2, 9)
        yield f"sum(k + x for x in range(n) if {guard})", {"n": n, "k": k}
        yield f"sum(k + x if {guard} else 2*x for x in range(n))", {"n": n, "k": k}
