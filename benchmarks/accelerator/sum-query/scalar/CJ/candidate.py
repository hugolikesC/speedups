"""Scalar sums over tree joins, adapted from the AS grouped polynomial engine."""

from bisect import bisect_left, bisect_right
from collections import Counter
from itertools import accumulate, compress, repeat
from math import gcd
from operator import add, eq, ge, gt, itemgetter, le, lt, mul, ne, neg, sub


# Four six-bit powers per table. Even a product of 48 leaves cannot carry.
# A processed table's slot instead names a conditional sum, with zero for 1.
_BITS = 24
_SLOT = (1 << _BITS) - 1
_COMPARE = {"==": eq, "!=": ne, "<": lt, ">": gt, "<=": le, ">=": ge}


def _expand(expr, tables, edges):
    if type(expr) is int:
        return {0: expr} if expr else {}
    op, a, b = expr
    if op == "col":
        while a and len(tables[a]) != 1:
            parent, field, relation, key = edges[a - 1]
            if relation != "==" or b != key:
                break
            a, b = parent, field
        if len(tables[a]) == 1:
            value = tables[a][0][b]
            return {0: value} if value else {}
        return {1 << (_BITS * a + 6 * b): 1}

    left = _expand(a, tables, edges)
    if op == "*" and not left:
        return {}
    right = _expand(b, tables, edges)
    if op == "*":
        if not right:
            return {}
        if len(left) == len(right) == 1:
            x, c = next(iter(left.items()))
            y, d = next(iter(right.items()))
            return {x + y: c * d}
        result = {}
        for x, c in left.items():
            for y, d in right.items():
                key = x + y
                result[key] = result.get(key, 0) + c * d
    else:
        result = left
        for key, c in right.items():
            result[key] = result.get(key, 0) + (c if op == "+" else -c)
    return {key: c for key, c in result.items() if c}


def _partition(poly, mask):
    """Decompose into local and outside polynomials, including the unit term."""
    if len(poly) == 2:
        (x, a), (y, b) = poly.items()
        left, right = x & mask, y & mask
        u, v = x ^ left, y ^ right
        if left == right:
            return [(((left, 1),), ((u, a), (v, b)))]
        if u == v:
            return [(((left, a), (right, b)), ((u, 1),))]
        return [(((left, 1),), ((u, a),)), (((right, 1),), ((v, b),))]

    inside = {}
    outside = {}
    for key, c in poly.items():
        local = key & mask
        rest = key ^ local
        inside.setdefault(local, []).append((rest, c))
        outside.setdefault(rest, []).append((local, c))
    if len(inside) == 1:
        local, terms = inside.popitem()
        return [(((local, 1),), terms)]
    if len(outside) == 1:
        rest, terms = outside.popitem()
        return [(terms, ((rest, 1),))]

    # Use the smaller side of the coefficient matrix. Proportional rows or
    # columns then share one transfer, even if the multiplier is negative.
    by_local = len(inside) <= len(outside)
    grouped = {}
    for code, terms in (inside if by_local else outside).items():
        if len(terms) == 1:
            k, scale = terms[0]
            signature = ((k, 1),)
        else:
            terms.sort()
            scale = gcd(*(c for _, c in terms))
            if terms[0][1] < 0:
                scale = -scale
            signature = tuple((k, c // scale) for k, c in terms)
        grouped.setdefault(signature, []).append((code, scale))
    if by_local:
        return [(parts, signature) for signature, parts in grouped.items()]
    return grouped.items()


def _uniform(keys):
    return keys[0] == keys[-1] and keys.count(keys[0]) == len(keys)


def _reduce(values, n):
    return n * values if type(values) is int else sum(values)


def _equal_hits(child, parent, op, values):
    if type(values) is int:
        # A scalar row product reaching this branch is always the unit.
        weights = Counter(child)
    else:
        weights = {}
        get = weights.get
        for key, value in zip(child, values):
            weights[key] = get(key, 0) + value
    hits = map(weights.get, parent, repeat(0))
    if op == "!=":
        hits = map(sub, repeat(sum(weights.values())), hits)
    return hits


def _compact(values):
    result = list(values)
    return result[0] if _uniform(result) else result


def _collect(values, bins, size):
    if bins is None:
        return [values] * size if type(values) is int else list(values)
    totals = [0] * size
    if type(values) is int:
        for i in bins:
            totals[i] += values
    else:
        for i, value in zip(bins, values):
            totals[i] += value
    return totals


def _join(child, parent, op, width):
    """Construct a transfer for this edge and reuse its cuts across lanes."""
    if _uniform(parent):
        mask = list(map(_COMPARE[op], repeat(parent[0]), child))
        matches = sum(mask)
        if not matches:
            return None
        if matches == len(child):
            return lambda values: _reduce(values, len(child))
        return lambda v: matches * v if type(v) is int else sum(compress(v, mask))
    if _uniform(child):
        keep = list(map(_COMPARE[op], parent, repeat(child[0])))
        if _uniform(keep):
            if keep[0]:
                return lambda values: _reduce(values, len(child))
            return None

        def broadcast(values):
            total = _reduce(values, len(child))
            return [total if yes else 0 for yes in keep] if total else 0
        return broadcast

    if width == 1 and op in ("==", "!="):
        return lambda v: _compact(_equal_hits(child, parent, op, v))
    return _index(child, parent, op)


def _index(child, parent, op, once=False):
    equality = op in ("==", "!=")
    # As in AS, map the larger side into bins on the smaller side.
    by_child = len(child) <= len(parent)
    small, large = (child, parent) if by_child else (parent, child)
    if equality:
        ids = dict(zip(small, range(len(small))))
        size = len(ids)
        if size == len(small):
            small_ids = None
        else:
            ids = dict(zip(ids, range(size)))
            small_ids = list(map(ids.__getitem__, small))
        large_ids = list(map(ids.get, large, repeat(size)))
    else:
        keys = sorted(dict.fromkeys(small))
        size = len(keys)
        search = bisect_right if (op in ("<", ">=")) == by_child else bisect_left
        large_ids = list(map(search, repeat(keys), large))
        if keys == small:
            small_ids = None
        else:
            offset = 0 if by_child else 1
            rank = dict(zip(keys, range(offset, size + offset)))
            small_ids = list(map(rank.__getitem__, small))
    if by_child:
        bins, positions = small_ids, large_ids
    else:
        bins, positions = large_ids, small_ids
        size += 1
    single = positions is not None and _uniform(positions)

    def apply(values):
        totals = _collect(values, bins, size)
        if equality:
            if by_child:
                totals.append(0)
            if op == "!=":
                overall = sum(totals)
                totals = [overall - x for x in totals]
        elif op in ("<", "<="):
            totals = list(accumulate(reversed(totals), initial=0))
            totals.reverse()
        else:
            totals = list(accumulate(totals, initial=0))
        if single:
            return totals[positions[0]]
        if positions is None:
            result = totals[:-1] if equality else totals[1:-1]
            if once:
                return result
            return result[0] if _uniform(result) else result
        hits = map(totals.__getitem__, positions)
        return hits if once else _compact(hits)

    return apply


def _send_once(child, parent, op, values):
    """A single remaining product consumes each lookup just once."""
    if _uniform(parent):
        if type(values) is int and op in ("==", "!="):
            count = child.count(parent[0])
            return count if op == "==" else len(child) - count
        keep = map(_COMPARE[op], repeat(parent[0]), child)
        return sum(keep) if type(values) is int else sum(compress(values, keep))
    if _uniform(child):
        total = _reduce(values, len(child))
        if not total:
            return 0
        keep = map(_COMPARE[op], parent, repeat(child[0]))
        return map(mul, repeat(total), keep)
    if op in ("==", "!="):
        return _equal_hits(child, parent, op, values)
    if type(values) is int and len(child) <= len(parent):
        # The cut in the sorted multiset is already a prefix count.
        search = bisect_right if op in ("<", ">=") else bisect_left
        cuts = map(search, repeat(sorted(child)), parent)
        return map(sub, repeat(len(child)), cuts) if op in ("<", "<=") else cuts
    return _index(child, parent, op, once=True)(values)


def _product(i, key, field, children, value=1, once=False):
    """Multiply aligned columns from one physical row, including child sums."""
    powers = (key >> (_BITS * i)) & _SLOT
    k = 0
    while powers:
        exponent = powers & 63
        if exponent:
            column = field(i, k, exponent, once)
            value = column if type(value) is int else map(mul, value, column)
        powers >>= 6
        k += 1
    for shift, columns in children:
        lane = (key >> shift) & _SLOT
        if lane:
            column = columns[lane - 1]
            value = column if type(value) is int else map(mul, value, column)
    return value


def _weighted(i, parts, field, children):
    """One row stream for a conditional linear combination of products."""
    result = 0
    for key, c in parts:
        if not key:
            result = result + c if type(result) is int else map(add, result, repeat(c))
            continue
        term = _product(i, key, field, children)
        if type(result) is not int and c == -1:
            result = map(sub, result, term)
            continue
        if c == -1:
            term = map(neg, term)
        elif c != 1:
            term = map(mul, repeat(c), term)
        if type(result) is int:
            result = map(add, repeat(result), term) if result else term
        else:
            result = map(add, result, term)
    return result


def _total(i, terms, field, children, size):
    # Without an outgoing predicate, coefficients need only multiply once.
    result = 0
    once = len(terms) == 1
    for key, c in terms:
        column = _product(i, key, field, children, once=once) if key else 1
        result += c * _reduce(column, size)
    return result


def _finish(tables, edges, top, key, coefficient, children, field):
    """Only one product remains. No further symbolic splits or counts."""
    partial = [1] * (top + 1)
    for i in range(top, 0, -1):
        p, a, op, b = edges[i - 1]
        if op == "*":
            column = _product(i, key, field, children[i], partial[i], once=True)
            value = _reduce(column, len(tables[i]))
        else:
            child, parent = field(i, b), field(p, a)
            column = _product(i, key, field, children[i], partial[i], once=True)
            value = _send_once(child, parent, op, column)
        partial[i] = 1
        if type(value) is int:
            if not value:
                return 0
            coefficient *= value
        elif type(partial[p]) is int:
            partial[p] = value
        else:
            partial[p] = map(mul, partial[p], value)
    root = _product(0, key, field, children[0], partial[0], once=True)
    return coefficient * _reduce(root, len(tables[0]))


def _singleton(expr, tables):
    if type(expr) is int:
        return expr
    op, a, b = expr
    if op == "col":
        return tables[a][0][b]
    x, y = _singleton(a, tables), _singleton(b, tables)
    return x + y if op == "+" else x - y if op == "-" else x * y


def solve(tables, edges, expr):
    """Sum the formula over all physical choices satisfying the join tree."""
    if not all(tables):
        return 0
    if not edges:
        if type(expr) is int:
            return len(tables[0]) * expr
        if expr[0] == "col":
            return sum(map(itemgetter(expr[2]), tables[0]))
    if len(tables[0]) == 1 and all(len(t) == 1 for t in tables):
        for i, (p, a, op, b) in enumerate(edges, 1):
            if op != "*" and not _COMPARE[op](tables[p][0][a], tables[i][0][b]):
                return 0
        return _singleton(expr, tables)

    poly = _expand(expr, tables, edges)
    if not poly:
        return 0
    children = [[] for _ in tables]
    columns = [{} for _ in tables]

    def field(i, k, exponent=1, once=False):
        cache = columns[i]
        if once and k not in cache:
            col = map(itemgetter(k), tables[i])
            return col if exponent == 1 else map(pow, col, repeat(exponent))
        if k not in cache:
            cache[k] = list(map(itemgetter(k), tables[i]))
        col = cache[k]
        if exponent == 1:
            return col
        token = exponent * 4 + k
        if token not in cache:
            if exponent == 2:
                cache[token] = list(map(mul, col, col))
            else:
                cache[token] = list(map(pow, col, repeat(exponent)))
        return cache[token]

    for i in range(len(tables) - 1, 0, -1):
        if len(poly) == 1:
            key, coefficient = next(iter(poly.items()))
            return _finish(tables, edges, i, key, coefficient, children, field)
        p, a, op, b = edges[i - 1]
        shift = i * _BITS
        mask = _SLOT << shift
        for child_shift, _ in children[i]:
            mask |= _SLOT << child_shift
        plans = _partition(poly, mask)
        if op != "*":
            transfer = _join(field(i, b), field(p, a), op, len(plans))
            if transfer is None:
                return 0

        reduced = {}
        vectors = []
        for local, outside in plans:
            scale = 1
            if op == "*":
                value = _total(i, local, field, children[i], len(tables[i]))
            elif len(local) == 1:
                code, scale = local[0]
                value = transfer(_product(i, code, field, children[i]))
            else:
                value = transfer(_weighted(i, local, field, children[i]))
            if type(value) is int:
                # A uniform result can be absorbed even if other lanes vary.
                if value:
                    scale *= value
                    for key, c in outside:
                        reduced[key] = reduced.get(key, 0) + scale * c
            else:
                vectors.append(value)
                tag = len(vectors) << shift
                for key, c in outside:
                    reduced[key | tag] = scale * c
        poly = {key: c for key, c in reduced.items() if c}
        if not poly:
            return 0
        if vectors:
            children[p].append((shift, vectors))
        children[i].clear()
        columns[i].clear()

    return _total(0, poly.items(), field, children[0], len(tables[0]))
