"""Sum a polynomial over independent tables with one pass per used source."""

from math import prod
from operator import itemgetter


# A monomial has at most 64 leaves. Its four exponents per table occupy
# seven bits each, so adding two signatures never carries between fields.
_FIELDS = (1, 1 << 7, 1 << 14, 1 << 21)
_MASK = (1 << 28) - 1


def _multiply(a, b):
    if not a or not b:
        return {}
    if len(a) > len(b):
        a, b = b, a
    if len(a) == 1:
        offset, scale = next(iter(a.items()))
        if offset == 0 and scale == 1:
            return b
        return {k + offset: scale * value for k, value in b.items()}
    out = {}
    for i, x in a.items():
        for j, y in b.items():
            key = i + j
            value = out.get(key, 0) + x * y
            if value:
                out[key] = value
            else:
                out.pop(key, None)
    return out


def _expand(node, tables):
    if type(node) is int:
        return {0: node} if node else {}
    op, a, b = node
    if op == "col":
        if len(tables[a]) == 1:
            value = tables[a][0][b]
            return {0: value} if value else {}
        return {_FIELDS[b] << (28 * a): 1}
    left = _expand(a, tables)
    if op == "*":
        return _multiply(left, _expand(b, tables)) if left else {}
    sign = 1 if op == "+" else -1
    for key, coeff in _expand(b, tables).items():
        value = left.get(key, 0) + sign * coeff
        if value:
            left[key] = value
        else:
            left.pop(key, None)
    return left


def _store(poly, pending):
    """Keep sums pending, but split a lone term into its powers and scalar."""
    if not poly:
        return 0, 0
    if len(poly) == 1:
        return next(iter(poly.items()))
    used = 0
    for code in poly:
        used |= code
    pending.append((used, poly))
    return 0, 1


def _linear(rows, keys):
    cols = [(key.bit_length() - 1) // 7 for key in keys]
    a = b = c = d = 0
    if len(cols) == 2:
        i, j = cols
        for row in rows:
            a += row[i]
            b += row[j]
        return dict(zip(keys, (a, b)))
    if len(cols) == 3:
        i, j, k = cols
        for row in rows:
            a += row[i]
            b += row[j]
            c += row[k]
        return dict(zip(keys, (a, b, c)))
    for x, y, z, w in rows:
        a += x
        b += y
        c += z
        d += w
    return dict(zip(_FIELDS, (a, b, c, d)))


def _split(code):
    # Isolate the last field's power. Halve a pure power to reuse squares.
    shift = 7 * ((code.bit_length() - 1) // 7)
    high = (code >> shift) << shift
    if high == code:
        high = (code >> (shift + 1)) << shift
    return code - high, high


def _slot(code, slots, shared):
    index = slots.get(code)
    if index is None:
        low, high = _split(code)
        i = _slot(low, slots, shared)
        j = _slot(high, slots, shared)
        index = len(slots)
        slots[code] = index
        shared.append((index, i, j))
    return index


def _one(rows, code):
    """One requested product needs no shared evaluation plan."""
    i = (code.bit_length() - 1) // 7
    field = _FIELDS[i]
    if code == field:
        return sum(map(itemgetter(i), rows))
    rest = code - field
    if rest in _FIELDS:
        j = (rest.bit_length() - 1) // 7
        return sum(row[i] * row[j] for row in rows)
    if code % field == 0:
        power = code // field
        return sum(row[i] ** power for row in rows)
    factors = []
    for j in range(i + 1):
        exponent = (code >> (7 * j)) & 127
        if exponent:
            factors.append((j, exponent))
    (a, x), (b, y) = factors[:2]
    if len(factors) == 2:
        return sum(r[a] ** x * r[b] ** y for r in rows)
    if len(factors) == 3:
        c, z = factors[2]
        return sum(r[a] ** x * r[b] ** y * r[c] ** z for r in rows)
    z, w = factors[2][1], factors[3][1]
    return sum(p**x * q**y * r**z * s**w for p, q, r, s in rows)


def _moments(rows, wanted):
    if len(wanted) == 1:
        code = next(iter(wanted))
        return {code: _one(rows, code)}
    if all(key in _FIELDS for key in wanted):
        return _linear(rows, tuple(wanted))

    # Only operands of later products get scratch slots.
    slots = dict(zip(_FIELDS, range(4)))
    shared = []
    # Every proper divisor has a smaller code. A requested intermediate
    # therefore already has its slot before we schedule its own reduction.
    keys = sorted(wanted, reverse=True)
    direct = []
    products = []
    for dest, code in enumerate(keys):
        if code in slots:
            direct.append((dest, slots[code]))
        else:
            a, b = _split(code)
            products.append((dest, _slot(a, slots, shared), _slot(b, slots, shared)))

    totals = [0] * len(keys)
    if shared:
        values = [0] * len(slots)
        for row in rows:
            values[:4] = row
            for dest, i, j in shared:
                values[dest] = values[i] * values[j]
            for dest, i, j in products:
                totals[dest] += values[i] * values[j]
            for dest, i in direct:
                totals[dest] += values[i]
    else:
        for row in rows:
            for dest, i, j in products:
                totals[dest] += row[i] * row[j]
            for dest, i in direct:
                totals[dest] += row[i]
    return dict(zip(keys, totals))


def _sum_out(poly, rows, shift, common):
    local = {((code >> shift) & _MASK) + common for code in poly}
    local.discard(0)
    sums = _moments(rows, local) if local else {}
    sums[0] = len(rows)
    remaining = {}
    for code, coeff in poly.items():
        key = (code >> shift) & _MASK
        rest = code - (key << shift)
        value = remaining.get(rest, 0) + coeff * sums[key + common]
        if value:
            remaining[rest] = value
        else:
            remaining.pop(rest, None)
    return remaining


def solve(tables, expr):
    if not all(tables):
        return 0
    if type(expr) is int:
        return expr * prod(map(len, tables))
    if expr[0] == "col":
        _, table, field = expr
        rows = tables[table]
        return sum(map(itemgetter(field), rows)) * (prod(map(len, tables)) // len(rows))

    # Keep outer factors separate until a common source forces multiplication.
    pending = []
    common = 0
    scale = 1
    stack = [expr]
    while stack:
        node = stack.pop()
        if type(node) is int:
            scale *= node
        elif node[0] == "*":
            stack.append(node[1])
            stack.append(node[2])
        elif node[0] == "col":
            _, table, field = node
            common += _FIELDS[field] << (28 * table)
        else:
            powers, coeff = _store(_expand(node, tables), pending)
            common += powers
            scale *= coeff
        if not scale:
            return 0

    order = range(len(tables))
    if len(pending) > 1:
        # Prefer private sources before multiplying factors at a shared one.
        def incidence(i):
            mask = _MASK << (28 * i)
            return sum(1 for used, _ in pending if used & mask)

        order = sorted(order, key=incidence)

    for i in order:
        rows = tables[i]
        shift = 28 * i
        mask = _MASK << shift
        key = (common >> shift) & _MASK
        poly = None
        for j in range(len(pending) - 1, -1, -1):
            if pending[j][0] & mask:
                _, factor = pending.pop(j)
                poly = factor if poly is None else _multiply(poly, factor)
        if poly is None:
            scale *= _one(rows, key) if key else len(rows)
        else:
            powers, coeff = _store(_sum_out(poly, rows, shift, key), pending)
            common += powers
            scale *= coeff
        if not scale:
            return 0
    return scale
