"""Exact local sums over independent tables with correlated row fields."""

from collections import Counter
from itertools import islice, repeat
from math import prod
from operator import itemgetter, mul


def _plan(expr, tables):
    """Attach a bit mask of the tables used below each node."""
    if type(expr) is int:
        return 0, expr
    op, a, b = expr
    if op == "col":
        if len(tables[a]) == 1:
            return 0, tables[a][0][b]
        return 1 << a, expr
    left = _plan(a, tables)
    right = _plan(b, tables)
    return left[0] | right[0], (op, left, right)


def _frequencies(rows, columns):
    """Reuse the sample on acceptance. Four columns already form a tuple."""
    select = itemgetter(*columns) if len(columns) < 4 else None
    sample = rows[:16] + rows[-16:]
    counts = Counter(map(select, sample) if select else sample)
    if len(counts) > 16:
        return None
    middle = islice(rows, 16, len(rows) - 16)
    counts.update(map(select, middle) if select else middle)
    return counts if 2 * len(counts) <= len(rows) else None


def _moments(rows, codes):
    """Sum each requested monomial without allocating a vector of its values."""
    result = {0: len(rows)}
    codes.discard(0)
    # A field used only in a linear sum need not enlarge the projection.
    units = (1, 1 << 8, 1 << 16, 1 << 24)
    used = 0
    for code in codes:
        if code not in units:
            used |= code
    columns = tuple(k for k in range(4) if used & (255 << (8 * k)))
    counts = _frequencies(rows, columns) if columns and len(rows) >= 64 else None
    for k, unit in enumerate(units):
        if unit in codes and (counts is None or k not in columns):
            result[unit] = sum(map(itemgetter(k), rows))
            codes.remove(unit)

    for code in codes:
        factors = counts.values() if counts is not None else None
        for j, k in enumerate(columns):
            exponent = (code >> (8 * k)) & 255
            if not exponent:
                continue
            if counts is None:
                values = map(itemgetter(k), rows)
            elif len(columns) == 1:
                values = iter(counts)
            else:
                values = map(itemgetter(j), counts)
            if exponent > 1:
                values = map(pow, values, repeat(exponent))
            factors = values if factors is None else map(mul, factors, values)
        result[code] = sum(factors)
    return result


def _contract(poly, table, rows):
    shift = 32 * table
    mask = 0xFFFFFFFF << shift
    moments = _moments(rows, {(key & mask) >> shift for key in poly})
    reduced = {}
    for key, coefficient in poly.items():
        rest = key & ~mask
        amount = coefficient * moments[(key & mask) >> shift]
        reduced[rest] = reduced.get(rest, 0) + amount
    return {key: value for key, value in reduced.items() if value}


def _fold(plan, outside, tables):
    """Return a scalar or open polynomial, and the number of choices summed."""
    support, node = plan
    if type(node) is int:
        return node, 1
    op, left, right = node
    if op == "col":
        if support & outside:
            # One byte per exponent. At most 64 leaves means no carry.
            return {1 << (32 * left + 8 * right): 1}, 1
        rows = tables[left]
        return sum(map(itemgetter(right), rows)), len(rows)

    a, na = _fold(left, outside | right[0], tables)
    b, nb = _fold(right, outside | left[0], tables)
    choices = na * nb
    # Closed siblings share no table, so their results combine directly.
    if type(a) is int and type(b) is int:
        if op == "*":
            return a * b, choices
        return a * nb + b * (na if op == "+" else -na), choices
    if type(a) is int:
        a = {0: a}
    if type(b) is int:
        b = {0: b}

    if op == "*":
        poly = {}
        for x, u in a.items():
            for y, v in b.items():
                key = x + y
                poly[key] = poly.get(key, 0) + u * v
    else:
        # Each addend is repeated for every choice closed by its sibling.
        poly = {key: value * nb for key, value in a.items()}
        sign = na if op == "+" else -na
        for key, value in b.items():
            poly[key] = poly.get(key, 0) + value * sign
    poly = {key: value for key, value in poly.items() if value}

    closing = left[0] & right[0] & ~outside
    while closing:
        table = closing.bit_length() - 1
        closing ^= 1 << table
        rows = tables[table]
        choices *= len(rows)
        if poly:
            poly = _contract(poly, table, rows)
    if support & outside:
        return poly, choices
    return poly.get(0, 0), choices


def solve(tables, expr):
    combinations = prod(map(len, tables))
    if not combinations:
        return 0
    result, counted = _fold(_plan(expr, tables), 0, tables)
    return result * (combinations // counted)
