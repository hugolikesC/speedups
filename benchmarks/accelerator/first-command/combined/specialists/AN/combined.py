"""Closed totals for theatre rehearsal pay and prop returns."""


def _excess(n, rule):
    # Both thresholds exceed the first duration. Later calls add a fixed
    # number of minutes. Only strictly positive excess contributes.
    step, offset = rule[3], rule[4]
    start = (-offset) // step + 1
    if start >= n:
        return 0
    return (n - start) * (2 * offset + (start + n - 1) * step) // 2


def solve_curve(data):
    """Pay the minimum, then actual excess minutes and the overtime premium."""
    n, (_, crew, wages) = data
    _, (_, rate, minimum), (_, premium, overtime) = wages
    minutes = n * minimum[5] + _excess(n, minimum)
    return crew * (rate * minutes + premium * _excess(n, overtime))


def solve_rounded(data):
    """Sum linear packing time and the additional walk for each cart bay."""
    n, a, b, d, c = data
    first = b // d
    last = (a * (n - 1) + b) // d
    total = n * (2 * c[0] + c[1] * (n - 1)) // 2
    total += n * first * (c[2] + c[5] * first)

    # Cart k adds c2 + (2k-1)*c5 seconds in every plan needing at least k
    # carts. Moving from k to k+a loses d plans and adds 2*a*c5 seconds
    # per remaining plan. There are at most six groups since 3 <= a <= 6.
    rise = 2 * a * c[5]
    for k in range(first + 1, min(first + a, last) + 1):
        plans = n - (k * d - b + a - 1) // a
        walk = c[2] + (2 * k - 1) * c[5]
        count = 1 + (last - k) // a
        # Sum (plans - j*d) * (walk + j*rise) across this group.
        tri = count * (count - 1) // 2
        squares = tri * (2 * count - 1) // 3
        total += count * plans * walk + tri * (plans * rise - d * walk) - d * rise * squares
    return total
