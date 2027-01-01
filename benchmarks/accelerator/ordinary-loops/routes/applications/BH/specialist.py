"""Compute the rotary display cost by appending digits to the upper bound.

For a prefix p, keep the effort on p and the total for labels below p.
Appending digit d gives a bound of base*p + d. Each smaller prefix now
gets every possible final digit. Prefix p gets only the digits below d.
Leading zeros cost nothing, so this also counts short labels correctly.
"""


def _digit_sum(stop, quadratic, cubic):
    """Sum the square and cube charges for digits 0 through stop - 1."""
    triangle = stop * (stop - 1) // 2
    squares = triangle * (2 * stop - 1) // 3
    return quadratic * squares + cubic * triangle * triangle


def total(n, base, quadratic, cubic):
    if n <= base:
        return _digit_sum(n, quadratic, cubic)

    digits = []
    while n:
        n, digit = divmod(n, base)
        digits.append(digit)

    cycle = _digit_sum(base, quadratic, cubic)
    prefix = effort = points = 0
    for digit in reversed(digits):
        complete = base * points + prefix * cycle
        partial = digit * effort + _digit_sum(digit, quadratic, cubic)
        points = complete + partial
        prefix = base * prefix + digit
        effort += digit * digit * (quadratic + cubic * digit)
    return points
