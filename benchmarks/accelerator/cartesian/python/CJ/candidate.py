"""Exact sums of arithmetic expressions over independent row choices."""

from bisect import bisect_left
from math import prod
from operator import itemgetter, mul


def _columns(x, y):
    if not x or not y or x[-1] <= y[0]:
        return x + y
    if y[-1] <= x[0]:
        return y + x
    return tuple(sorted(x + y))


def _plan(expr, tables):
    """Annotate each subtree with a bit for every table it still reads."""
    if type(expr) is int:
        return 0, expr
    op, a, b = expr
    if op == "col":
        if len(tables[a]) == 1:
            return 0, tables[a][0][b]
        return 1 << a, (4 * a + b,)
    same = a == b
    if op == "-" and same:
        return 0, 0
    left = _plan(a, tables)
    right = left if same else _plan(b, tables)
    mask = left[0] | right[0]
    if not mask:
        x, y = left[1], right[1]
        return 0, x * y if op == "*" else x + y if op == "+" else x - y
    if op == "*":
        if left == (0, 0) or right == (0, 0):
            return 0, 0
        # One local monomial needs no intermediate polynomial dictionary.
        if left[0] == right[0] and len(left) == len(right) == 2:
            return mask, _columns(left[1], right[1])
    if op == "-" and left == right:
        return 0, 0
    return mask, op, left, right


def _row_sum(rows, key):
    # The sorted key contains fields of one table, repetitions included.
    degree = len(key)
    a = key[0] & 3
    if degree == 1:
        return sum(map(itemgetter(a), rows))
    b = key[1] & 3
    if degree == 2:
        return sum(map(mul, map(itemgetter(a), rows), map(itemgetter(b), rows)))
    if key[0] == key[-1]:
        return sum(row[a] ** degree for row in rows)
    c = key[2] & 3
    if degree == 3:
        return sum(row[a] * row[b] * row[c] for row in rows)
    if degree == 4:
        d = key[3] & 3
        return sum(row[a] * row[b] * row[c] * row[d] for row in rows)
    # Only four fields are possible, even in a high power.
    powers = tuple((k & 3, key.count(k)) for k in dict.fromkeys(key))
    total = 0
    for row in rows:
        value = 1
        for field, power in powers:
            value *= row[field] ** power
        total += value
    return total


def _collect(poly, key, coefficient):
    if coefficient:
        new = poly.get(key, 0) + coefficient
        if new:
            poly[key] = new
        else:
            del poly[key]


def _scale(poly, factor):
    # Polynomial dictionaries belong to one evaluation and can be consumed.
    if type(poly) is int:
        return poly * factor
    if not factor:
        return 0
    if factor != 1:
        for key in poly:
            poly[key] *= factor
    return poly


def _add(a, b):
    if type(a) is int:
        if type(b) is int:
            return a + b
        a, b = b, a
    if type(b) is int:
        _collect(a, (), b)
    else:
        if len(a) < len(b):
            a, b = b, a
        for key, coefficient in b.items():
            _collect(a, key, coefficient)
    return a or 0


def _multiply(a, b):
    if type(a) is int:
        return _scale(b, a)
    if type(b) is int:
        return _scale(a, b)
    out = {}
    if a is b:
        # Each off-diagonal product occurs twice in a square.
        terms = tuple(a.items())
        for i, (x, cx) in enumerate(terms):
            _collect(out, _columns(x, x), cx * cx)
            for j in range(i):
                y, cy = terms[j]
                _collect(out, _columns(x, y), 2 * cx * cy)
        return out or 0
    for x, cx in a.items():
        for y, cy in b.items():
            _collect(out, _columns(x, y), cx * cy)
    return out or 0


class _Batch:
    def __init__(self, tables):
        self.tables = tables
        self.cache = tuple({(): len(rows)} for rows in tables)

    def choices(self, mask):
        result = 1
        while mask:
            i = mask.bit_length() - 1
            result *= len(self.tables[i])
            mask ^= 1 << i
        return result

    def moment(self, i, key):
        memo = self.cache[i]
        value = memo.get(key)
        if value is None:
            value = memo[key] = _row_sum(self.tables[i], key)
        return value

    def reduce(self, poly, remove, keep):
        while remove:
            if type(poly) is int:
                return poly * self.choices(remove)
            i = remove.bit_length() - 1
            remove ^= 1 << i
            if not (keep or remove):
                return sum(c * self.moment(i, key) for key, c in poly.items())
            out = {}
            for key, coefficient in poly.items():
                # Sorting makes all fields belonging to this table contiguous.
                lo = bisect_left(key, 4 * i)
                hi = bisect_left(key, 4 * i + 4, lo)
                moment = self.moment(i, key[lo:hi])
                if moment:
                    _collect(out, key[:lo] + key[hi:], coefficient * moment)
            poly = out or 0
        return poly

    def visit(self, node, keep):
        # Sum out every table in this subtree that the caller no longer needs.
        mask, op = node[0], node[1]
        if not mask:
            return op
        if len(node) == 2:
            if mask & keep:
                return {op: 1}
            return self.moment(op[0] >> 2, op)
        left, right = node[2], node[3]
        a, b = left[0], right[0]
        if op == "*":
            # Shared rows must survive on both sides until after multiplication.
            x = self.visit(left, keep | b)
            if not x:
                return 0
            y = x if left is right else self.visit(right, keep | a)
            product = _multiply(x, y)
            shared = a & b & ~keep
            return self.reduce(product, shared, mask & keep) if shared else product

        # Addition is linear. Each side also repeats for every choice it omits.
        x = self.visit(left, keep)
        if left is right:
            return _scale(x, 2)
        y = self.visit(right, keep)
        only_b = b & ~(a | keep)
        only_a = a & ~(b | keep)
        if only_b:
            x = _scale(x, self.choices(only_b))
        factor = self.choices(only_a) if only_a else 1
        return _add(x, _scale(y, -factor if op == "-" else factor))


def solve(tables, expr):
    if not all(tables):
        return 0
    plan = _plan(expr, tables)
    if len(plan) == 2:
        mask, leaf = plan
        choices = prod(map(len, tables))
        if not mask:
            return leaf * choices
        rows = tables[mask.bit_length() - 1]
        return _row_sum(rows, leaf) * (choices // len(rows))
    batch = _Batch(tables)
    unused = ((1 << len(tables)) - 1) ^ plan[0]
    return batch.visit(plan, 0) * batch.choices(unused)
