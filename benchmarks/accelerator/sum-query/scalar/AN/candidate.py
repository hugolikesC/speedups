"""Scalar tree contractions adapted from the BW grouped expression engine."""

from bisect import bisect_left, bisect_right
from collections import Counter
from itertools import accumulate, repeat
from math import gcd
from operator import add, itemgetter, mul, neg, sub


# Each table has four exponent bytes followed by up to seven child selectors.
# No monomial can have more than 48 leaves. Each selector fits in one byte.
_BITS = 88
_FIELDS = (1 << 32) - 1


def _expand(expr, tables):
    if type(expr) is int:
        return {0: expr} if expr else {}
    op, a, b = expr
    if op == "col":
        if len(tables[a]) == 1:
            x = tables[a][0][b]
            return {0: x} if x else {}
        return {1 << (_BITS * a + 8 * b): 1}
    if op == "-" and a == b:
        return {}
    left = _expand(a, tables)
    if op == "*" and not left:
        return left
    right = _expand(b, tables)
    if op == "*":
        result = {}
        for x, u in left.items():
            for y, v in right.items():
                key = x + y
                result[key] = result.get(key, 0) + u * v
        return {k: v for k, v in result.items() if v}
    sign = 1 if op == "+" else -1
    for k, v in right.items():
        value = left.get(k, 0) + sign * v
        if value:
            left[k] = value
        else:
            left.pop(k, None)
    return left


# A scalar denotes the same value on every row. Other operands can be
# single-use streams. Only a projection shared by multiple terms needs storage.
def _times(x, y):
    if type(x) is int:
        if type(y) is int:
            return x * y
        if x == 1:
            return y
        if not x:
            return 0
        if x == -1:
            return map(neg, y)
        return map(mul, repeat(x), y)
    if type(y) is int:
        return _times(y, x)
    return map(mul, x, y)


def _total(values, rows):
    return values * len(rows) if type(values) is int else sum(values)


def _field(rows, raw):
    if not raw:
        return 1
    if raw in (1, 256, 65536, 16777216):
        return map(itemgetter((raw.bit_length() - 1) // 8), rows)
    a, b, c, d = raw.to_bytes(4, "little")
    if a + b + c + d == 2:
        i, j = (0,) * a + (1,) * b + (2,) * c + (3,) * d
        return map(mul, map(itemgetter(i), rows), map(itemgetter(j), rows))
    return (x**a * y**b * z**c * w**d for x, y, z, w in rows)


def _attach(values, branches, tags):
    for choices in branches:
        values = _times(values, choices[tags & 255])
        tags >>= 8
    return values


def _column(rows, branches, code):
    values = _field(rows, code & _FIELDS)
    return _attach(values, branches, code >> 32) if branches else values


def _linear(rows, branches, terms):
    if branches:
        tags = next(iter(terms))[0] >> 32
        if all(code >> 32 == tags for code, _ in terms):
            return _attach(_linear(rows, (), terms), branches, tags)
    result = None
    constant = 0
    for code, scale in terms:
        values = _column(rows, branches, code)
        if type(values) is int:
            constant += values * scale
        elif result is None:
            result = _times(scale, values)
        elif scale == -1:
            result = map(sub, result, values)
        else:
            result = map(add, result, _times(scale, values))
    if result is None:
        return constant
    return map(add, result, repeat(constant)) if constant else result


def _project(rows, parents, edge, values):
    """Stream one projection without a row-index plan or a parent array."""
    _, a, op, b = edge
    keys = map(itemgetter(b), rows)
    probes = map(itemgetter(a), parents)
    uniform = type(values) is int
    if uniform:
        if not values:
            return 0
        if op in ("==", "!="):
            bucket = Counter(keys)
        else:
            ordered = sorted(keys)
    else:
        bucket = {}
        for key, value in zip(keys, values):
            bucket[key] = bucket.get(key, 0) + value
        if not any(bucket.values()):
            return 0

    if op in ("==", "!="):
        hits = map(bucket.get, probes, repeat(0))
    else:
        cut = bisect_left if op in (">", "<=") else bisect_right
        if not uniform:
            ordered = sorted(bucket)
        hits = map(cut, repeat(ordered), probes)
        if not uniform:
            prefix = list(accumulate(map(bucket.__getitem__, ordered), initial=0))
            hits = map(prefix.__getitem__, hits)
    if op in ("!=", "<", "<="):
        if uniform:
            whole = len(rows)
        else:
            whole = sum(bucket.values()) if op == "!=" else prefix[-1]
        hits = map(sub, repeat(whole), hits)
    return _times(values, hits) if uniform else hits


def _finish(tables, edges, pending, i, code, scale, values):
    """Once there is a single product, consume every remaining stream once."""
    extra = [1] * (i + 1)
    while i:
        pending[i] = extra[i] = None
        edge = edges[i - 1]
        parent = edge[0]
        if edge[2] == "*":
            scale *= _total(values, tables[i])
            if not scale:
                return 0
        else:
            message = _project(tables[i], tables[parent], edge, values)
            if type(message) is int and not message:
                return 0
            extra[parent] = _times(extra[parent], message)
        i -= 1
        # Only the low table slot is read. Higher slots were already consumed.
        local = code >> (_BITS * i)
        values = _times(extra[i], _column(tables[i], pending[i], local))
    return scale * _total(values, tables[0])


class _Index:
    """Reuse offsets and cut positions for multiple distinct projections."""

    __slots__ = ("op", "size", "bins", "probes")

    def __init__(self, rows, parents, edge):
        _, a, self.op, b = edge
        keys = list(map(itemgetter(b), rows))
        if self.op in ("==", "!="):
            levels = dict.fromkeys(keys)
            index = {k: j for j, k in enumerate(levels)}
            probes = [index.get(r[a], -1) for r in parents]
            self.bins = None if len(index) == len(keys) else list(map(index.__getitem__, keys))
        else:
            levels = sorted(set(keys))
            index = {k: j for j, k in enumerate(levels)}
            self.bins = list(map(index.__getitem__, keys))
            cut = bisect_left if self.op in (">", "<=") else bisect_right
            probes = [cut(levels, r[a]) for r in parents]
        self.size = len(levels)
        first = probes[0]
        self.probes = first if first == probes[-1] and probes.count(first) == len(probes) else probes

    def project(self, values):
        if type(values) is int and not values:
            return 0
        if self.bins is None:
            sums = [values] * self.size if type(values) is int else list(values)
        else:
            sums = [0] * self.size
            if type(values) is int:
                for i in self.bins:
                    sums[i] += values
            else:
                for i, value in zip(self.bins, values):
                    sums[i] += value
        if self.op == "==":
            sums.append(0)
        elif self.op == "!=":
            total = sum(sums)
            sums = [total - x for x in sums]
            sums.append(total)
        elif self.op in (">", ">="):
            sums = list(accumulate(sums, initial=0))
        else:
            sums = list(accumulate(reversed(sums), initial=0))
            sums.reverse()
        if type(self.probes) is int:
            return sums[self.probes]
        return list(map(sums.__getitem__, self.probes))


def _independent(rows, branches, poly, shift):
    # Identical remaining products merge after absorbing each local sum.
    cache = {}
    out = {}
    for code, factor in poly.items():
        local = code >> shift
        rest = code ^ (local << shift)
        value = cache.get(local)
        if value is None:
            value = _total(_column(rows, branches, local), rows)
            cache[local] = value
        out[rest] = out.get(rest, 0) + value * factor
    return {k: v for k, v in out.items() if v}


def _collapse(values):
    if type(values) is int:
        return values
    if type(values) is not list:
        values = list(values)
    first = values[0]
    if first == values[-1] and values.count(first) == len(values):
        return first
    return values


def _contract(rows, parents, edge, branches, groups, parent_branches):
    # Proportional local polynomials need one projection. Keep their signed
    # integer scales on the outside terms, including when the signs differ.
    pieces = {}
    for rest, terms in groups.items():
        if len(terms) == 1:
            piece, factor = terms[0]
        else:
            terms.sort()
            first = terms[0][1]
            factor = first if abs(first) == 1 else gcd(*map(itemgetter(1), terms))
            if first < 0:
                factor = -abs(factor)
            piece = (tuple(terms) if factor == 1 else
                     tuple((code, v // factor) for code, v in terms))
        pieces.setdefault(piece, []).append((rest, factor))

    offset = _BITS * edge[0] + 32 + 8 * len(parent_branches)
    # Channel zero is the scalar identity. There is no implicit count column.
    channels = [1]
    out = {}
    index = _Index(rows, parents, edge) if len(pieces) > 1 else None
    for piece, outside in pieces.items():
        if type(piece) is int:
            values = _column(rows, branches, piece)
        else:
            values = _linear(rows, branches, piece)
        projected = (_project(rows, parents, edge, values) if index is None
                     else index.project(values))
        value = _collapse(projected)
        if type(value) is int:
            if value:
                for rest, factor in outside:
                    out[rest] = factor * value
        else:
            tag = len(channels) << offset
            channels.append(value)
            for rest, factor in outside:
                out[rest | tag] = factor
    if len(channels) > 1:
        parent_branches.append(channels)
    return out


def solve(tables, edges, expr):
    if not all(tables):
        return 0
    poly = _expand(expr, tables)
    pending = [[] for _ in tables]
    for i in range(len(tables) - 1, -1, -1):
        if not poly:
            return 0
        rows = tables[i]
        branches = pending[i]
        shift = _BITS * i
        if len(poly) == 1:
            code, scale = next(iter(poly.items()))
            values = _column(rows, branches, code >> shift)
            return _finish(tables, edges, pending, i, code, scale, values)
        if not i:
            return _total(_linear(rows, branches, poly.items()), rows)
        edge = edges[i - 1]
        if edge[2] == "*":
            poly = _independent(rows, branches, poly, shift)
        else:
            groups = {}
            for code, scale in poly.items():
                local = code >> shift
                rest = code ^ (local << shift)
                groups.setdefault(rest, []).append((local, scale))
            if len(groups) == 1:
                rest, terms = next(iter(groups.items()))
                values = _linear(rows, branches, terms)
                return _finish(tables, edges, pending, i, rest, 1, values)
            parent = edge[0]
            poly = _contract(rows, tables[parent], edge, branches, groups, pending[parent])
        pending[i] = None
