"""Compare two orders of each rectangular sum with one descending axis.

The degree limit applies to each expanded term. The degree-twelve
difference has separate maxima of seven on both axes, yet neither term
exceeds twelve. The degree-thirteen product crosses the limit.
"""


def eleven(lo, hi, top, bottom):
    return sum((x**2 * y)**3 * x**2
               for x in range(lo, hi) for y in range(top, bottom, -1))


def eleven_swapped(lo, hi, top, bottom):
    total = 0
    for y in range(top, bottom, -1):
        for x in range(lo, hi):
            fourth = (x**2)**2
            total += fourth**2 * y**3
    return total


def twelve(lo, hi, top, bottom):
    total = 0
    for x in range(lo, hi):
        for y in range(top, bottom, -1):
            product = x * y
            total += product**3 * product**2 * (x**2 - y**2)
    return total


def twelve_swapped(lo, hi, top, bottom):
    return sum((x**3 * x**2) * (y**3 * y**2) * (x - y) * (x + y)
               for y in range(top, bottom, -1) for x in range(lo, hi))


def thirteen(lo, hi, top, bottom):
    total = 0
    for x in range(lo, hi):
        for y in range(top, bottom, -1):
            eighth = ((x**2)**2)**2
            total += eighth * y**3 * y**2
    return total


def thirteen_swapped(lo, hi, top, bottom):
    return sum(((x**2 * y)**2)**2 * y
               for y in range(top, bottom, -1) for x in range(lo, hi))


def cases():
    big = 10**15
    rows = []
    for normal, swapped, extra in (
        (eleven, eleven_swapped, (-9, -8, big, big - 385)),
        (twelve, twelve_swapped, (big - 23, big, big - 1, big - 24)),
        (thirteen, thirteen_swapped, (2, 4, -1, -4)),
    ):
        # Large nearby coordinates, then cancellation across zero.
        for bounds in ((big - 26, big - 5, big, big - 22), (-8, 9, 12, -13), extra):
            rows.append((normal, bounds, {}))
            rows.append((swapped, bounds, {}))
    # The outer loop still runs when the inner range is empty.
    rows.append((twelve, (-250, 250), dict(top=-1, bottom=-1)))
    rows.append((thirteen_swapped, (5, 3), dict(top=500, bottom=0)))
    return rows
