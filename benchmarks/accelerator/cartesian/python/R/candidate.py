"""Exact Cartesian sums using per-table tries of row products."""

from itertools import repeat
from operator import itemgetter, mul


# A binary tree of 127 nodes has at most 64 leaves. Seven bits per
# exponent suffice, including when products add corresponding exponents.
_TABLE = 28
_MASK = (1 << _TABLE) - 1
_CHUNK = 2048


def _expand(expr, tables):
    if type(expr) is int:
        return {0: expr} if expr else {}
    op, a, b = expr
    if op == "col":
        if len(tables[a]) == 1:
            value = tables[a][0][b]
            return {0: value} if value else {}
        return {1 << (_TABLE * a + 7 * b): 1}

    left = _expand(a, tables)
    if op == "*" and not left:
        return {}
    right = _expand(b, tables)
    if op != "*":
        sign = 1 if op == "+" else -1
        for k, v in right.items():
            left[k] = left.get(k, 0) + sign * v
    else:
        if not right:
            return {}
        if len(left) > len(right):
            left, right = right, left
        if len(left) == 1:
            offset, factor = next(iter(left.items()))
            return {offset + k: factor * v for k, v in right.items()}
        product = {}
        for i, x in left.items():
            for j, y in right.items():
                k = i + j
                product[k] = product.get(k, 0) + x * y
        left = product
    return {k: v for k, v in left.items() if v}


def _single(rows, code):
    """Stream a single nonconstant monomial without a product buffer."""
    values = None
    field = 0
    while code:
        power = code & 127
        if power:
            xs = map(itemgetter(field), rows)
            if power > 1:
                xs = map(pow, xs, repeat(power))
            values = xs if values is None else map(mul, values, xs)
        field += 1
        code >>= 7
    return sum(values)


def _plan(codes, fields):
    """Compress unary paths between requested products and branch points."""
    root = {}
    for code in codes:
        node = root
        for field in fields:
            for _ in range((code >> (7 * field)) & 127):
                node = node.setdefault(field, {})
        node[None] = code

    steps = []

    def emit(node, depth):
        for field, child in node.items():
            if field is None:
                continue
            path = [(field, 1)]
            while len(child) == 1 and None not in child:
                field, child = next(iter(child.items()))
                if field == path[-1][0]:
                    path[-1] = (field, path[-1][1] + 1)
                else:
                    path.append((field, 1))
            key = child.get(None)
            keep = key is None or len(child) > 1
            steps.append((depth, path, key, keep))
            if keep:
                emit(child, depth + 1)

    emit(root, 0)
    return steps


def _moments(rows, codes):
    """Sum each distinct local monomial once, keeping rows aligned."""
    totals = {0: len(rows)}
    codes.discard(0)
    if len(codes) == 1 or len(rows) < 16:
        for code in codes:
            totals[code] = _single(rows, code)
        return totals

    # Put the most widely shared fields first, irrespective of expression order.
    uses = [sum(bool(k & (127 << shift)) for k in codes) for shift in (0, 7, 14, 21)]
    if max(uses) <= 1:
        for code in codes:
            totals[code] = _single(rows, code)
        return totals
    fields = sorted((j for j in range(4) if uses[j]), key=uses.__getitem__, reverse=True)
    getters = [(j, itemgetter(j)) for j in fields]
    steps = _plan(codes, fields)
    totals.update(dict.fromkeys(codes, 0))
    for start in range(0, len(rows), _CHUNK):
        chunk = rows[start:start + _CHUNK]
        columns = [None] * 4
        for j, get in getters:
            columns[j] = tuple(map(get, chunk))

        # Preorder ensures the parent product is live at the indicated depth.
        stack = [None] * (len(steps) + 1)
        for depth, path, key, keep in steps:
            values = stack[depth]
            for field, power in path:
                xs = columns[field]
                if power == 2:
                    xs = map(mul, xs, xs)
                elif power > 2:
                    xs = map(pow, xs, repeat(power))
                values = xs if values is None else map(mul, values, xs)
            if keep:
                values = stack[depth + 1] = tuple(values)
            if key is not None:
                totals[key] += sum(values)
    return totals


def solve(tables, expr):
    if any(not rows for rows in tables):
        return 0
    terms = _expand(expr, tables)
    scale = 1
    for i, rows in enumerate(tables):
        if not terms:
            return 0
        shift = _TABLE * i
        codes = {(k >> shift) & _MASK for k in terms}
        if len(codes) == 1:
            code = next(iter(codes))
            # Common exponents can stay in every key without affecting equality.
            scale *= _single(rows, code) if code else len(rows)
            if scale == 0:
                return 0
            continue

        moments = _moments(rows, codes)
        remaining = ~(_MASK << shift)
        reduced = {}
        for k, v in terms.items():
            rest = k & remaining
            reduced[rest] = reduced.get(rest, 0) + v * moments[(k >> shift) & _MASK]
        terms = {k: v for k, v in reduced.items() if v}
    return scale * sum(terms.values())
