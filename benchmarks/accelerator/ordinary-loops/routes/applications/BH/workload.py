"""How much motor effort does a rotary label display use in a test run?

The bench starts each label from zero and advances each dial by its digit
in detents. We score the forward motion in integer effort points, with
quadratic and cubic costs per dial. Zero digits and the zero label cost
nothing. Fixtures vary the detents per turn and both cost coefficients.
"""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    base = rng.choice((6, 8, 10, 12, 16, 26, 36))
    quadratic = rng.randint(5, 40)
    cubic = rng.randint(1, 5)
    return n, base, quadratic, cubic


def total(n, base, quadratic, cubic):
    result = 0
    for value in range(n):
        while value:
            value, digit = divmod(value, base)
            result += quadratic * digit**2 + cubic * digit**3
    return result


def check(n, base, quadratic, cubic):
    # At each place a digit occupies one run per cycle, plus a possible tail.
    points = 0
    place = 1
    while place < n:
        period = base * place
        cycles = n // period
        tail = n % period
        for digit in range(1, base):
            extra = max(0, min(place, tail - digit * place))
            count = cycles * place + extra
            points += count * digit * digit * (quadratic + cubic * digit)
        place = period
    return points
