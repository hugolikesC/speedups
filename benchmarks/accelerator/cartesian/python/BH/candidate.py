"""Sum integer expressions over independent row choices."""

import math
from itertools import repeat
from operator import add, itemgetter, mul, sub


def _expand(expr, tables):
    # Exponent bytes are ordered by table, then field. At most 64 leaves
    # can contribute to a monomial, so adding codes never carries.
    if type(expr) is int:
        return {0: expr} if expr else {}
    op, a, b = expr
    if op == "col":
        if len(tables[a]) == 1:
            value = tables[a][0][b]
            return {0: value} if value else {}
        return {1 << (32 * a + 8 * b): 1}

    left = _expand(a, tables)
    if op == "*" and not left:
        return {}
    right = _expand(b, tables)
    if op == "*":
        out = {}
        for i, x in left.items():
            for j, y in right.items():
                key = i + j
                out[key] = out.get(key, 0) + x * y
        return {k: v for k, v in out.items() if v}

    sign = 1 if op == "+" else -1
    for key, value in right.items():
        value = left.get(key, 0) + sign * value
        if value:
            left[key] = value
        else:
            del left[key]
    return left


def _dot(a, b):
    # Python versions before math.sumprod. Both streams have the same length.
    return sum(map(mul, a, b))


def _scope(expr):
    """Count arithmetic nodes and record every source in the original tree."""
    if type(expr) is int:
        return 0, 0
    op, a, b = expr
    if op == "col":
        return 1 << a, 0
    left, x = _scope(a)
    right, y = _scope(b)
    return left | right, x + y + 1


def _stream(node, rows, fields):
    if type(node) is int:
        return repeat(node, len(rows))
    op, a, b = node
    if op == "col":
        if fields[b] is None:
            fields[b] = tuple(map(itemgetter(b), rows))
        return fields[b]
    operation = add if op == "+" else sub if op == "-" else mul
    return map(operation, _stream(a, rows, fields), _stream(b, rows, fields))


def _local_sum(rows, expr):
    # Keep the factored form and make only the columns reusable.
    fields = [None] * 4
    if expr[0] == "*":
        a = _stream(expr[1], rows, fields)
        b = _stream(expr[2], rows, fields)
        return getattr(math, "sumprod", _dot)(a, b)
    return sum(_stream(expr, rows, fields))


def _moments(rows, codes):
    """Compute each distinct sum of products on one table once."""
    dot = getattr(math, "sumprod", _dot)
    sums = {0: len(rows)}
    uses = [0] * 4
    plans = {}
    for code in codes:
        if not code:
            continue
        factors = []
        for col in range(4):
            exponent = (code >> (8 * col)) & 255
            if exponent:
                if exponent == 2:
                    factors.extend(((col, 1), (col, 1)))
                    uses[col] += 2
                else:
                    factors.append((col, exponent))
                    uses[col] += 1
        plans[code] = factors

    # Stream one-use fields. Reusable tuples contain references to input ints.
    columns = [None] * 4
    for col, count in enumerate(uses):
        if count:
            source = map(itemgetter(col), rows)
            columns[col] = tuple(source) if count > 1 else source

    for code, factors in plans.items():
        streams = []
        for col, exponent in factors:
            values = columns[col]
            if exponent > 1:
                values = map(pow, values, repeat(exponent))
            streams.append(values)
        while len(streams) > 2:
            a, b = streams.pop(), streams.pop()
            streams.append(map(mul, a, b))
        if len(streams) == 1:
            sums[code] = sum(streams[0])
        else:
            sums[code] = dot(*streams)
    return sums


def solve(tables, expr):
    sizes = tuple(map(len, tables))
    if not all(sizes):
        return 0
    free = math.prod(sizes)
    if type(expr) is int:
        return free * expr
    if expr[0] == "col":
        _, i, k = expr
        return (free // sizes[i]) * sum(map(itemgetter(k), tables[i]))

    terms = _expand(expr, tables)
    if len(terms) >= 8:
        mask, operations = _scope(expr)
        if mask.bit_count() == 1 and len(terms) - (0 in terms) > operations:
            i = mask.bit_length() - 1
            return (free // sizes[i]) * _local_sum(tables[i], expr)

    # Eliminate small tables first so cancellations can avoid larger scans.
    for i in sorted(range(len(tables)), key=sizes.__getitem__):
        if not terms:
            return 0
        if len(terms) == 1 and 0 in terms:
            break
        if sizes[i] == 1:
            continue
        shift = 32 * i
        codes = {(key >> shift) & 0xffffffff for key in terms}
        if codes == {0}:
            continue
        free //= sizes[i]
        sums = _moments(tables[i], codes)
        reduced = {}
        for key, coeff in terms.items():
            code = (key >> shift) & 0xffffffff
            rest = key - (code << shift)
            reduced[rest] = reduced.get(rest, 0) + coeff * sums[code]
        terms = {k: v for k, v in reduced.items() if v}
    return free * terms.get(0, 0)
