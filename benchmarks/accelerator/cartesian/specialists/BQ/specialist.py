"""Weighted squared distances for the CI weekly collection formula."""


def _moments(rows):
    days = dx = dy = dr = weekends = ex = ey = er = 0
    for x, y, d, e in rows:
        radius2 = x * x + y * y
        days += d
        dx += d * x
        dy += d * y
        dr += d * radius2
        weekends += e
        ex += e * x
        ey += e * y
        er += e * radius2
    return (days, dx, dy, dr), (weekends, ex, ey, er)


def _distance(left, right):
    a, ax, ay, ar = left
    b, bx, by, br = right
    return ar * b + a * br - 2 * (ax * bx + ay * by)


def solve(tables, expr):
    if not all(tables):
        return 0
    first, second = tables[0], tables[1]
    _, (_, weekdays, _), (_, weekends, _) = expr[2]
    if len(first) > len(second):
        first, second = second, first

    if len(first) == 1:
        # A fixed location needs only one weighted distance per other row.
        x0, y0, d0, e0 = first[0]
        d0 *= weekdays
        e0 *= weekends
        if not (d0 or e0):
            return 0
        total = 0
        for x, y, d, e in second:
            dx = x - x0
            dy = y - y0
            total += (dx * dx + dy * dy) * (d0 * d + e0 * e)
    else:
        days_a, ends_a = _moments(first)
        # A zero weight sum alone does not imply zero weighted coordinates.
        if not any(days_a) and not any(ends_a):
            return 0
        days_b, ends_b = _moments(second)
        total = weekdays * _distance(days_a, days_b) + weekends * _distance(ends_a, ends_b)

    for i in range(2, len(tables)):
        total *= len(tables[i])
    return total
