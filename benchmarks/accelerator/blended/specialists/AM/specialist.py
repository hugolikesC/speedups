"""Sum machine stops by counting orders that reach each insert change."""

from math import gcd


def _thresholds(h, a, d):
    """Sum floor(k*d/a) for changes k from one through h."""
    # The remainders over one period permute 0, g, ..., a-g.
    g = gcd(a, d)
    period = a // g
    tail = h % period
    residues = (h - tail) * (a - g) // 2

    # In the last period, opposite nonzero remainders add to a.
    # Use the shorter end, excluding the zero at the period boundary.
    if 2 * tail >= period:
        tail = period - 1 - tail
        residues += period * (a - g) // 2 - tail * a
    for k in range(1, tail + 1):  # At most eleven since a <= 24.
        residues += (k * d) % a
    return (d * h * (h + 1) // 2 - residues) // a


def solve(n, a, b, d, expr, total):
    if not n:
        return 0
    _, (_, basic, (_, final, midway)), supply = expr
    seconds = n * basic[1]
    if n + final[5] > 0:
        seconds += (n + final[5]) * final[6]
    if midway and n + midway[5] > 0:
        seconds += (n + midway[5]) * midway[6]

    # Initial wear is a whole number of trays. Orders end at tray numbers
    # used+1 through end. Change k is needed only after tray floor(k*d/a),
    # since exhausting an insert on the last part requires no change.
    end = n + b // a
    h = (a * end - 1) // d
    if h == 0:
        return seconds
    staged = -supply[5]
    swap = basic[2][2]
    if h <= staged:
        changes = h * end
        for k in range(1, h + 1):  # At most six staged spares.
            changes -= k * d // a
        return seconds + changes * swap

    # The tool room makes one trip per affected order. Only changes above
    # the first staged levels incur individual setting time.
    trips = end - (staged + 1) * d // a
    if d % a == 0:
        gap = d // a
        changes = h * end - gap * h * (h + 1) // 2
        local = staged * end - gap * staged * (staged + 1) // 2
    else:
        changes = h * end - _thresholds(h, a, d)
        local = staged * end
        for k in range(1, staged + 1):
            local -= k * d // a
    delay = supply[6]
    return seconds + changes * swap + trips * delay[1] + (changes - local) * delay[2][1]
