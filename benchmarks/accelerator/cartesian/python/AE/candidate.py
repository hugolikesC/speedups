"""Eliminate a table as soon as all of its uses are inside one subtree."""

from itertools import repeat
from math import prod
from operator import itemgetter, mul


def _plan(expr):
    """Annotate each subtree with a bit set for every table it mentions."""
    if type(expr) is int:
        return 0, None, expr, None
    op, a, b = expr
    if op == "col":
        return 1 << a, op, a, b
    left = _plan(a)
    right = _plan(b)
    return left[0] | right[0], op, left, right


def _moment(rows, code):
    """Sum a nonconstant monomial over aligned columns of the same rows."""
    values = None
    for col in range(4):
        exponent = code & 127
        code >>= 7
        if exponent:
            lane = map(itemgetter(col), rows)
            if exponent > 1:
                lane = map(pow, lane, repeat(exponent))
            values = lane if values is None else map(mul, values, lane)
        if not code:
            break
    return sum(values)


def _add(poly, key, delta):
    value = poly.get(key, 0) + delta
    if value:
        poly[key] = value
    else:
        poly.pop(key, None)


def _eliminate(poly, rows, table):
    shift = table * 28
    mask = ((1 << 28) - 1) << shift
    cache = {0: len(rows)}
    reduced = {}
    for key, coefficient in poly.items():
        local = key & mask
        moment = cache.get(local)
        if moment is None:
            moment = _moment(rows, local >> shift)
            cache[local] = moment
        if moment:
            _add(reduced, key ^ local, coefficient * moment)
    return reduced


def _multiply(left, right):
    # At most 64 leaves, so adding seven-bit exponents never carries.
    if len(left) > len(right):
        left, right = right, left
    if len(left) == 1:
        x, a = next(iter(left.items()))
        if not x and a == 1:
            return right
        return {x + y: a * b for y, b in right.items()}
    result = {}
    for x, a in left.items():
        for y, b in right.items():
            _add(result, x + y, a * b)
    return result


def _reduce(node, outside, tables):
    """Return a polynomial and the number of row choices summed into it."""
    scope, op, a, b = node
    if op is None:
        return ({0: a} if a else {}), 1
    if op == "col":
        if scope & outside:
            return {1 << (28 * a + 7 * b): 1}, 1
        rows = tables[a]
        total = sum(map(itemgetter(b), rows))
        return ({0: total} if total else {}), len(rows)

    left, nl = _reduce(a, outside | b[0], tables)
    if not left and op == "*":
        # No need to inspect the right side. An enclosing sum needs its size.
        local = scope & ~outside
        return {}, prod(len(t) for i, t in enumerate(tables) if local & (1 << i))
    right, nr = _reduce(b, outside | a[0], tables)
    if op == "*":
        poly = _multiply(left, right)
    else:
        # Disjoint choices on the other side repeat every contribution.
        poly = left if nr == 1 else {k: v * nr for k, v in left.items()}
        scale = nl if op == "+" else -nl
        for k, v in right.items():
            _add(poly, k, v * scale)

    choices = nl * nr
    ready = a[0] & b[0] & ~outside
    while ready:
        bit = ready & -ready
        ready ^= bit
        table = bit.bit_length() - 1
        rows = tables[table]
        choices *= len(rows)
        if poly:
            poly = _eliminate(poly, rows, table)
    return poly, choices


def solve(tables, expr):
    count = prod(map(len, tables))
    if not count:
        return 0
    if type(expr) is int:
        return expr * count
    poly, included = _reduce(_plan(expr), 0, tables)
    # Only the constant term remains. Unused tables still multiply the sum.
    return poly.get(0, 0) * (count // included)
