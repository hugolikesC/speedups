"""Exact byte-days for the growing log with whole-index width changes."""

from math import isqrt


def solve(n, expr):
    if n == 0:
        return 0
    _, copies, (_, count, (_, payload, narrow)) = expr
    _, initial, (_, half_step, _) = count[2]
    medium = narrow[6]
    _, _, _, b, c, both, single = copies
    gap = isqrt(b * b - 4 * c)
    start = (-b - gap) // 2
    stop = (-b + gap) // 2 + 1

    # Six times the cumulative event-days before t, with one copy.
    slope = 2 * half_step
    base = 3 * initial - slope
    left = start * (start + 1) * (base + slope * start)
    right = stop * (stop + 1) * (base + slope * stop)
    extra = both - single
    total = single * n * (n + 1) * (base + slope * n) + extra * (right - left)
    result = (payload + narrow[5]) * total

    # Each promotion adds only the width difference to the remaining days.
    a, b = narrow[2], narrow[3]
    last = (a * (n - 1) + b) * (n - 1)
    for offset, change in ((narrow[4], medium[5] - narrow[5]),
                           (medium[4], medium[6] - medium[5])):
        if last + offset < 0:
            break
        first = 1 + (isqrt(b * b - 4 * a * offset - 1) - b) // (2 * a)
        prefix = first * (first + 1) * (base + slope * first)
        overlap = max(0, min(prefix, right) - left)
        result += change * (total - single * prefix - extra * overlap)
    return result // 6
