"""Sum integer expressions by eliminating one independent table at a time."""

from itertools import repeat
from operator import itemgetter, mul


# Four seven-bit exponents form one table's 28-bit block.
_TABLE_MASK = 0x0FFF_FFFF


def _add(poly, powers, coefficient):
    coefficient += poly.get(powers, 0)
    if coefficient:
        poly[powers] = coefficient
    else:
        poly.pop(powers, None)


def _expand(expr, tables):
    if type(expr) is int:
        return {0: expr} if expr else {}
    op, x, y = expr
    if op == "col":
        if len(tables[x]) == 1:
            value = tables[x][0][y]
            return {0: value} if value else {}
        # A monomial has at most 64 factors. Seven bits per exponent
        # let integer addition multiply monomials without carrying.
        return {1 << (28 * x + 7 * y): 1}
    if op == "-" and x == y:
        return {}
    left = _expand(x, tables)
    if op == "*" and not left:
        return {}
    right = _expand(y, tables)
    if op != "*":
        sign = 1 if op == "+" else -1
        for powers, coeff in right.items():
            _add(left, powers, sign * coeff)
        return left
    if not right:
        return {}
    return _multiply(left, right)


def _multiply(left, right):
    if len(left) > len(right):
        left, right = right, left
    if len(left) == 1:
        key, factor = next(iter(left.items()))
        return {key + k: factor * c for k, c in right.items()}
    out = {}
    for a, ca in left.items():
        for b, cb in right.items():
            _add(out, a + b, ca * cb)
    return out


def _factors(expr):
    if type(expr) is tuple and expr[0] == "*":
        yield from _factors(expr[1])
        yield from _factors(expr[2])
    else:
        yield expr


def _components(tables, expr):
    """Only multiply outer factors that share at least one source."""
    if len(tables) == 1 or type(expr) is int or expr[0] != "*":
        return 1, {(1 << len(tables)) - 1: _expand(expr, tables)}
    blocks = {}
    scalar = 1
    for factor in _factors(expr):
        poly = _expand(factor, tables)
        if not poly:
            return 0, {}
        occupied = 0
        for powers in poly:
            occupied |= powers
        if not occupied:
            scalar *= poly[0]
            continue
        mask = sum(
            1 << i for i in range(len(tables))
            if (occupied >> (28 * i)) & _TABLE_MASK
        )
        # Existing blocks have disjoint source sets. A new factor may
        # connect several of them, even through different fields.
        for other in tuple(blocks):
            if mask & other:
                mask |= other
                poly = _multiply(poly, blocks.pop(other))
        blocks[mask] = poly
    return scalar, blocks


def _reused_fields(keys):
    """Identify columns read by more than one distinct local monomial."""
    if len(keys) == 1:
        return (False,) * 4
    return tuple(
        sum(1 for key in keys if key & mask) > 1
        for mask in (127, 127 << 7, 127 << 14, 127 << 21)
    )


def _moment(rows, powers, columns, reuse):
    """Sum one nonconstant monomial, pairing fields at the same row index."""
    product = None
    field = 0
    while powers:
        exponent = powers & 127
        if exponent:
            values = columns[field]
            if values is None:
                values = map(itemgetter(field), rows)
                if reuse[field] or exponent == 2:
                    values = columns[field] = tuple(values)
            if exponent == 2:
                values = map(mul, values, values)
            elif exponent > 2:
                values = map(pow, values, repeat(exponent))
            product = values if product is None else map(mul, product, values)
        field += 1
        powers >>= 7
    return sum(product)


def _eliminate(poly, rows, shift, reuse):
    # A table missing from one term still contributes all its row choices.
    moments = {0: len(rows)}
    columns = [None] * 4
    out = {}
    for powers, coeff in poly.items():
        local = (powers >> shift) & _TABLE_MASK
        value = moments.get(local)
        if value is None:
            value = moments[local] = _moment(rows, local, columns, reuse)
        if value:
            _add(out, powers ^ (local << shift), coeff * value)
    return out


def solve(tables, expr):
    if not all(tables):
        return 0
    scale, blocks = _components(tables, expr)
    if not scale:
        return 0
    plan = []
    used = 0
    for mask, poly in blocks.items():
        if not poly:
            return 0
        for i, rows in enumerate(tables):
            if mask & (1 << i):
                shift = 28 * i
                keys = {(powers >> shift) & _TABLE_MASK for powers in poly}
                keys.discard(0)
                if keys:
                    used |= 1 << i
                    plan.append((len(rows) * len(keys), i, mask, _reused_fields(keys)))
    for i, rows in enumerate(tables):
        if not used & (1 << i):
            scale *= len(rows)

    # Try cheaper sources first. Cancellation can remove later moments.
    for _, i, mask, reuse in sorted(plan):
        blocks[mask] = _eliminate(blocks[mask], tables[i], 28 * i, reuse)
        if not blocks[mask]:
            return 0
    for poly in blocks.values():
        scale *= poly[0]
    return scale
