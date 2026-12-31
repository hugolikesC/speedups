"""Exact polynomial aggregation with local elimination of independent sources."""

from itertools import repeat
from operator import itemgetter, mul


def _plan(expr, tables):
    """Annotate each expression with the sources that can still affect it."""
    if type(expr) is int:
        return 0, expr
    op, a, b = expr
    if op == "col":
        if len(tables[a]) == 1:
            return 0, tables[a][0][b]
        return 1 << a, expr
    left = _plan(a, tables)
    right = _plan(b, tables)
    mask = left[0] | right[0]
    if not mask:
        x, y = left[1], right[1]
        if op == "*":
            return 0, x * y
        return 0, x + y if op == "+" else x - y
    if op == "-" and left == right:
        return 0, 0
    if op == "*":
        if left == (0, 0) or right == (0, 0):
            return 0, 0
        if left == (0, 1):
            return right
        if right == (0, 1):
            return left
    elif right == (0, 0):
        return left
    elif op == "+" and left == (0, 0):
        return right
    return mask, (op, left, right)


def _choices(mask, tables):
    count = 1
    while mask:
        i = mask.bit_length() - 1
        count *= len(tables[i])
        mask ^= 1 << i
    return count


def _moment(rows, powers):
    # Four seven-bit exponents. Streams advance through the same physical rows.
    product = None
    for k in range(4):
        degree = powers & 127
        powers >>= 7
        if degree:
            column = map(itemgetter(k), rows)
            if degree > 1:
                column = map(pow, column, repeat(degree))
            product = column if product is None else map(mul, product, column)
        if not powers:
            break
    return sum(product)


def _add(poly, key, value):
    value += poly.get(key, 0)
    if value:
        poly[key] = value
    else:
        poly.pop(key, None)


def _eliminate(poly, source, rows):
    shift = 28 * source
    mask = ((1 << 28) - 1) << shift
    moments = {0: len(rows)}
    result = {}
    for code, coefficient in poly.items():
        local = code & mask
        if local not in moments:
            moments[local] = _moment(rows, local >> shift)
        value = moments[local]
        if value:
            _add(result, code ^ local, coefficient * value)
    return result


def _fold(plan, outside, tables):
    """Sum private sources. Return an integer when no symbolic factors remain."""
    mask, node = plan
    if not mask:
        return node
    op, left, right = node
    live = mask & outside
    if op == "col":
        if not live:
            return sum(map(itemgetter(right), tables[left]))
        # At most 64 leaves, so adding packed exponents cannot carry.
        return {1 << (28 * left + 7 * right): 1}

    lm, rm = left[0], right[0]
    a = _fold(left, outside | rm, tables)
    if op == "*" and not a:
        return {} if live else 0
    b = _fold(right, outside | lm, tables)

    if op == "*":
        if type(a) is int:
            if type(b) is int:
                return a * b
            return {key: a * value for key, value in b.items()}
        if type(b) is int:
            return {key: b * value for key, value in a.items()} if b else {}
        poly = {}
        for x, c in a.items():
            for y, d in b.items():
                _add(poly, x + y, c * d)
    else:
        # A term missing the other side's private inputs repeats once per choice.
        ca = _choices(rm & ~(lm | outside), tables)
        cb = _choices(lm & ~(rm | outside), tables)
        if op == "-":
            cb = -cb
        if type(a) is int and type(b) is int:
            return ca * a + cb * b
        poly = {}
        for value, scale in ((a, ca), (b, cb)):
            if type(value) is int:
                _add(poly, 0, value * scale)
            else:
                for key, coefficient in value.items():
                    _add(poly, key, coefficient * scale)

    # A shared source closes at the lowest common ancestor of its occurrences.
    closing = (lm & rm) & ~outside
    if not closing:
        return poly
    if closing & (closing - 1):
        # A cancellation in a short table can avoid a later, longer scan.
        sources = [i for i in range(len(tables)) if closing & (1 << i)]
        sources.sort(key=lambda i: len(tables[i]))
    else:
        sources = (closing.bit_length() - 1,)
    for i in sources:
        if not poly:
            return {} if live else 0
        closing ^= 1 << i
        if not closing and not live:
            # The final source has one distinct moment per surviving key.
            # Accumulate directly, without a cache or a residual polynomial.
            rows = tables[i]
            shift = 28 * i
            total = 0
            for key, c in poly.items():
                total += c * (_moment(rows, key >> shift) if key else len(rows))
            return total
        poly = _eliminate(poly, i, tables[i])
    return poly


def solve(tables, expr):
    if not all(tables):
        return 0
    plan = _plan(expr, tables)
    unused = ((1 << len(tables)) - 1) ^ plan[0]
    return _fold(plan, 0, tables) * _choices(unused, tables)
