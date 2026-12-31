"""Sum polynomial scores over a tree of row comparisons."""

from bisect import bisect_left, bisect_right
from collections import Counter
from itertools import accumulate, repeat
from math import gcd
from operator import add, itemgetter, mul, neg


# At most 48 leaves. A table occupies four six-bit exponents until eliminated.
_MASK = 0xFFFFFF


def _expand(expr, columns):
    if type(expr) is int:
        return {0: expr} if expr else {}
    op, a, b = expr
    if op == "col":
        return {columns[a][b]: 1}
    left, right = _expand(a, columns), _expand(b, columns)
    if op == "*":
        result = {}
        for x, u in left.items():
            for y, v in right.items():
                key = x + y
                result[key] = result.get(key, 0) + u * v
    else:
        result = left
        sign = 1 if op == "+" else -1
        for key, v in right.items():
            result[key] = result.get(key, 0) + sign * v
    return {k: v for k, v in result.items() if v}


def _split(poly, mask, shift):
    """Fold additive terms with the same exterior factor into one local sum."""
    outer, groups = {}, {}
    for key, coefficient in poly.items():
        local = key & mask
        if local:
            groups.setdefault(key ^ local, []).append((local, coefficient))
        else:
            outer[key] = coefficient

    # Channel zero is implicit. It supplies a count to every unrelated term.
    if len(groups) == 1:
        rest, parts = next(iter(groups.items()))
        if len(parts) > 1:
            outer[rest | (1 << shift)] = 1
            return outer, (parts,)

    channels = {}
    for rest, parts in groups.items():
        if len(parts) == 1:
            key, scale = parts[0]
            form = ((key, 1),)
        else:
            parts.sort()
            scale = gcd(*(v for _, v in parts))
            if parts[0][1] < 0:
                scale = -scale
            form = tuple((k, v // scale) for k, v in parts)
        channel = channels.setdefault(form, len(channels) + 1)
        outer[rest | (channel << shift)] = scale

    # Several different linear combinations may draw from a smaller basis.
    if len(channels) > 1 and any(len(form) > 1 for form in channels):
        basis = {}
        for form in channels:
            for k, _ in form:
                basis.setdefault(k, len(basis) + 1)
        if len(basis) < len(channels):
            outer = {k: v for k, v in poly.items() if not (k & mask)}
            for rest, parts in groups.items():
                for k, v in parts:
                    outer[rest | (basis[k] << shift)] = v
            return outer, tuple(((k, 1),) for k in basis)
    return outer, channels


def _scale(values, factor):
    if factor == 1:
        return values
    if factor == -1:
        return map(neg, values)
    return map(mul, values, repeat(factor))


def _product(key, coefficient, rows, shift, children):
    """Stream one product over aligned parent rows without forming joined rows."""
    values = None
    bits = (key >> shift) & _MASK
    k = 0
    while bits:
        power = bits & 63
        if power:
            column = map(itemgetter(k), rows)
            if power != 1:
                column = map(pow, column, repeat(power))
            values = column if values is None else map(mul, values, column)
        k += 1
        bits >>= 6
    for offset, vectors in children:
        column = vectors[(key >> offset) & _MASK]
        if type(column) is int:
            coefficient *= column
        else:
            values = column if values is None else map(mul, values, column)
    if values is None:
        return repeat(coefficient, len(rows))
    return _scale(values, coefficient)


def _values(form, rows, shift, children):
    # A child count often scales many additive terms. Add those first so
    # the shared vector is multiplied only once per physical parent row.
    if children and len(form) > 1:
        offset, vectors = children[-1]
        grouped = {}
        for key, coefficient in form:
            slot = (key >> offset) & _MASK
            grouped.setdefault(slot, []).append((key, coefficient))
        total = None
        for slot, terms in grouped.items():
            factor = vectors[slot]
            if type(factor) is int and factor == 0:
                continue
            if len(terms) == 1:
                key, coefficient = terms[0]
                values = _product(key, coefficient, rows, shift, children)
            else:
                values = _values(terms, rows, shift, children[:-1])
                if type(factor) is int:
                    values = _scale(values, factor)
                else:
                    values = map(mul, values, factor)
            total = values if total is None else map(add, total, values)
        return total if total is not None else repeat(0, len(rows))

    total = None
    for key, coefficient in form:
        values = _product(key, coefficient, rows, shift, children)
        total = values if total is None else map(add, total, values)
    return total


def _substitute(poly, mask, moments):
    """Sum any contribution independent of which parent row is selected."""
    reduced = {}
    for key, coefficient in poly.items():
        rest = key & ~mask
        reduced[rest] = reduced.get(rest, 0) + moments[key & mask] * coefficient
    return {k: v for k, v in reduced.items() if v}


def _independent(poly, rows, mask, shift, children):
    count = sum(_product(0, 1, rows, shift, children)) if children else len(rows)
    moments = {0: count}
    for key in poly:
        local = key & mask
        if local not in moments:
            moments[local] = sum(_product(local, 1, rows, shift, children))
    return count, _substitute(poly, mask, moments)


def _grouped(rows, key, shift, children, forms, ordered):
    """Assign buckets once, then aggregate the count and each requested sum."""
    labels = tuple(map(itemgetter(key), rows))
    freq = dict.fromkeys(labels) if children else Counter(labels)
    order = sorted(freq) if ordered else tuple(freq)
    size = len(order)
    rank = {k: i for i, k in enumerate(order)}
    slots = None if size == len(rows) and not ordered else tuple(map(rank.__getitem__, labels))

    def collect(values):
        if slots is None:
            return list(values)
        sums = [0] * size
        for i, value in zip(slots, values):
            sums[i] += value
        return sums

    if children:
        counts = collect(_product(0, 1, rows, shift, children))
    else:
        counts = list(map(freq.__getitem__, order)) if ordered else list(freq.values())
    vectors = [counts]
    for form in forms:
        vectors.append(collect(_values(form, rows, shift, children)))
    return order, rank, vectors


def _align(order, rank, vectors, op, parents, column):
    """Use the same lookup positions for all channels of a comparison."""
    keys = map(itemgetter(column), parents)
    if op in ("==", "!="):
        indices = tuple(map(rank.get, keys, repeat(len(order))))
    else:
        search = bisect_left if op in ("<=", ">") else bisect_right
        indices = tuple(map(search, repeat(order), keys))

    aligned = []
    for values in vectors:
        if op == "==":
            values.append(0)
        elif op == "!=":
            total = sum(values)
            values = [total - v for v in values]
            values.append(total)
        elif op in ("<", "<="):
            values = list(accumulate(reversed(values), initial=0))
            values.reverse()
        else:
            values = list(accumulate(values, initial=0))
        lane = tuple(map(values.__getitem__, indices))
        if lane[0] == lane[-1] == lane[len(lane) // 2] and lane.count(lane[0]) == len(lane):
            if not aligned and not lane[0]:
                return None
            aligned.append(lane[0])
        else:
            aligned.append(lane)
    return aligned


def solve(tables, edges, group, expr):
    if not all(tables):
        return ()
    n = len(tables)
    columns = [[1 << (24 * i + 6 * k) for k in range(4)] for i in range(n)]
    masks = [_MASK << (24 * i) for i in range(n)]
    for i, (parent, a, op, b) in enumerate(edges, 1):
        if op == "==":
            columns[i][b] = columns[parent][a]
        if op != "*":
            masks[parent] |= _MASK << (24 * i)
    poly = _expand(expr, columns)
    pending = [[] for _ in tables]
    independent_count = 1
    for i in range(n - 1, 0, -1):
        parent, a, op, b = edges[i - 1]
        rows, shift, children = tables[i], 24 * i, pending.pop()
        if op == "*":
            count, poly = _independent(poly, rows, masks[i], shift, children)
            if not count:
                return ()
            independent_count *= count
            continue

        # The child's freed exponent bits now name its aggregate channel.
        poly, forms = _split(poly, masks[i], shift)
        ordered = op not in ("==", "!=")
        order, rank, vectors = _grouped(rows, b, shift, children, forms, ordered)
        aligned = _align(order, rank, vectors, op, tables[parent], a)
        if aligned is None:
            return ()
        if all(type(v) is int for v in aligned):
            independent_count *= aligned[0]
            if len(aligned) > 1 or aligned[0] != 1:
                moments = {j << shift: v for j, v in enumerate(aligned)}
                poly = _substitute(poly, _MASK << shift, moments)
        else:
            pending[parent].append((shift, aligned))

    constant = poly.pop(0, 0)
    forms = (poly.items(),) if poly else ()
    labels, _, vectors = _grouped(tables[0], group, 0, pending[0], forms, True)
    totals = vectors[1] if forms else repeat(0)
    return tuple(
        (label, count * independent_count, subtotal + constant * count)
        for label, count, subtotal in zip(labels, vectors[0], totals) if count
    )
