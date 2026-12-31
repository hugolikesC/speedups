"""Sum products of row-local moments, collecting identical terms first."""

from math import prod
from operator import itemgetter


def _expand(expr):
    """Map a monomial's packed field exponents to its signed coefficient."""
    if type(expr) is int:
        return {0: expr} if expr else {}
    op, a, b = expr
    if op == "col":
        # One byte per field. At most 64 leaves means no carry between bytes.
        return {1 << (32 * a + 8 * b): 1}

    left = _expand(a)
    if op == "*" and not left:
        return {}
    right = _expand(b)
    if op == "*":
        result = {}
        for i, x in left.items():
            for j, y in right.items():
                key = i + j
                result[key] = result.get(key, 0) + x * y
        return result

    sign = 1 if op == "+" else -1
    for key, coeff in right.items():
        value = left.get(key, 0) + sign * coeff
        if value:
            left[key] = value
        else:
            left.pop(key, None)
    return left


def _moment(rows, code):
    powers = code.to_bytes(4, "little")
    a, b, c, d = powers
    degree = a + b + c + d
    if degree == 1:
        return sum(map(itemgetter(powers.index(1)), rows))

    total = 0
    if degree <= 4:
        fields = (0,) * a + (1,) * b + (2,) * c + (3,) * d
        if degree == 2:
            i, j = fields
            for row in rows:
                total += row[i] * row[j]
        elif degree == 3:
            i, j, k = fields
            for row in rows:
                total += row[i] * row[j] * row[k]
        else:
            i, j, k, m = fields
            for row in rows:
                total += row[i] * row[j] * row[k] * row[m]
    elif degree in powers:
        i = powers.index(degree)
        for row in rows:
            total += row[i] ** degree
    else:
        for x, y, z, w in rows:
            total += x ** a * y ** b * z ** c * w ** d
    return total


def solve(tables, expr):
    if not all(tables):
        return 0
    if type(expr) is int:
        return expr * prod(map(len, tables))
    if expr[0] == "col":
        _, i, k = expr
        copies = prod(map(len, tables)) // len(tables[i])
        return copies * sum(map(itemgetter(k), tables[i]))

    # The empty product is one per physical row, even for an unused table.
    sources = tuple((rows, {0: len(rows)}) for rows in tables)
    result = 0
    for key, coeff in _expand(expr).items():
        if coeff == 0:
            continue
        value = coeff
        for rows, cache in sources:
            code = key & 0xffffffff
            key >>= 32
            moment = cache.get(code)
            if moment is None:
                moment = cache[code] = _moment(rows, code)
            if moment == 0:
                break
            value *= moment
        else:
            result += value
    return result
