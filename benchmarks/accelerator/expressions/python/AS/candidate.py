"""Grouped integer polynomial sums over a tree of binary joins."""

from bisect import bisect_left, bisect_right
from itertools import accumulate, repeat
from math import gcd
from operator import add, itemgetter, mul, neg, sub


# A formula has at most 48 leaves, so monomial products cannot carry from
# one six-bit exponent to the next. A retired table's slot holds a sum ID.
_BITS = 24
_SLOT = (1 << _BITS) - 1


def _expand(expr, tables, edges):
    if type(expr) is int:
        return {0: expr} if expr else {}
    op, a, b = expr
    if op == "col":
        # Every surviving equality identifies these two fields. Move a
        # reference up that chain until it is already a local constant.
        while a and len(tables[a]) != 1:
            p, key, relation, child_key = edges[a - 1]
            if relation != "==" or b != child_key:
                break
            a, b = p, key
        if len(tables[a]) == 1:
            c = tables[a][0][b]
            return {0: c} if c else {}
        return {1 << (_BITS * a + 6 * b): 1}

    left = _expand(a, tables, edges)
    right = _expand(b, tables, edges)
    if op == "*":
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


def _split(poly, mask, shift):
    """Separate the current subtree, always reserving sum zero for counts.

    Local products with proportional polynomials outside this subtree can
    share one sum. Keep all common scalar factors outside the row loop.
    """
    outside = {}
    uses = {}
    for key, c in poly.items():
        local = key & mask
        if local:
            uses.setdefault(local, []).append((key ^ local, c))
        else:
            outside[key] = c

    sums = [[(0, 1)]]
    if len(uses) == 1:
        local, terms = uses.popitem()
        sums.append([(local, 1)])
        for key, c in terms:
            outside[key | (1 << shift)] = c
    elif uses:
        shared = {}
        for local, terms in uses.items():
            if len(terms) == 1:
                key, scale = terms[0]
                pattern = ((key, 1),)
            else:
                terms.sort()
                scale = gcd(*(c for _, c in terms))
                if terms[0][1] < 0:
                    scale = -scale
                pattern = tuple((key, c // scale) for key, c in terms)
            shared.setdefault(pattern, []).append((local, scale))

        for pattern, parts in shared.items():
            if len(parts) == 1:
                local, scale = parts[0]
                parts = [(local, 1)]
            else:
                scale = gcd(*(c for _, c in parts))
                if parts[0][1] < 0:
                    scale = -scale
                if scale != 1:
                    parts = [(key, c // scale) for key, c in parts]
            token = len(sums) << shift
            sums.append(parts)
            for key, c in pattern:
                outside[key | token] = c * scale
    return outside, sums


def _bins(keys):
    """Unique keys need no scatter. Otherwise assign dense first-seen IDs."""
    ids = dict(zip(keys, range(len(keys))))
    if len(ids) == len(keys):
        return ids, None
    ids = dict(zip(ids, range(len(ids))))
    return ids, list(map(ids.__getitem__, keys))


def _collect(values, bins, size):
    if bins is None:
        return [values] * size if type(values) is int else list(values)
    if size == 1:
        return [len(bins) * values if type(values) is int else sum(values)]
    totals = [0] * size
    if type(values) is int:
        if values:
            for i in bins:
                totals[i] += values
    else:
        for i, value in zip(bins, values):
            totals[i] += value
    return totals


def _join(child, parent, op):
    """Make one bucket assignment and one lookup per row for all sums."""
    by_child = len(child) <= len(parent)
    small, large = (child, parent) if by_child else (parent, child)
    equality = op == "==" or op == "!="
    if equality:
        ids, small_ids = _bins(small)
        size = len(ids)
        # The extra bucket handles absent keys, including their mass for !=.
        large_ids = list(map(ids.get, large, repeat(size)))
    else:
        keys = sorted(dict.fromkeys(small))
        size = len(keys)
        # When indexing parents, bucket j is the gap before their j-th
        # key. Both inclusive prefixes and exclusive suffixes cut at j+1.
        right = (op in ("<", ">=")) == by_child
        search = bisect_right if right else bisect_left
        large_ids = list(map(search, repeat(keys), large))
        if keys == small:
            small_ids = None
        else:
            offset = 0 if by_child else 1
            rank = dict(zip(keys, range(offset, size + offset)))
            small_ids = list(map(rank.__getitem__, small))

    if by_child:
        bins = small_ids
        positions = large_ids
    else:
        bins = large_ids
        positions = small_ids
        size += 1

    single = (positions is not None and positions[0] == positions[-1]
              and positions.count(positions[0]) == len(positions))

    def apply(values):
        totals = _collect(values, bins, size)
        if equality:
            if by_child:
                totals.append(0)
            if op == "!=":
                all_rows = sum(totals)
                totals = [all_rows - x for x in totals]
        elif op in ("<", "<="):
            totals = list(accumulate(reversed(totals), initial=0))
            totals.reverse()
        else:
            totals = list(accumulate(totals, initial=0))
        if single:
            return totals[positions[0]]
        if positions is None:
            # Parent keys were unique and already in bucket order.
            result = totals[:-1] if equality else totals[1:-1]
        else:
            result = list(map(totals.__getitem__, positions))
        if result[0] == result[-1] and result.count(result[0]) == len(result):
            return result[0]
        return result

    return apply


def _times(x, y):
    """Products and sums can be scalars or single-use streams."""
    if type(x) is int:
        if type(y) is int:
            return x * y
        if not x:
            return 0
        if x == 1:
            return y
        if x == -1:
            return map(neg, y)
        return map(mul, repeat(x), y)
    if type(y) is int:
        return _times(y, x)
    return map(mul, x, y)


def _plus(x, y):
    if type(x) is int:
        if type(y) is int:
            return x + y
        if not x:
            return y
        x = repeat(x)
    elif type(y) is int:
        if not y:
            return x
        y = repeat(y)
    return map(add, x, y)


def _product(keys, c, data):
    for key in keys:
        c = _times(c, data[key])
    return c


def _factor(parts, data):
    """Pull a frequent shared column out of a sparse sum of products."""
    if len(parts) == 1:
        keys, c = parts[0]
        return _product(keys, c, data)
    freq = {}
    for keys, _ in parts:
        for k in keys:
            freq[k] = freq.get(k, 0) + 1
    if freq:
        k = max(freq, key=freq.get)
        if freq[k] > 1:
            matched = []
            rest = []
            for keys, c in parts:
                if k in keys:
                    matched.append(([v for v in keys if v != k], c))
                else:
                    rest.append((keys, c))
            value = _times(data[k], _factor(matched, data))
            return _plus(value, _factor(rest, data)) if rest else value
    result = 0
    for keys, c in parts:
        if c == -1 and type(result) is not int:
            term = _product(keys, 1, data)
            result = map(sub, result, repeat(term) if type(term) is int else term)
        else:
            result = _plus(result, _product(keys, c, data))
    return result


def _row_evaluator(i, field, children):
    """Keep row-local powers together and use one value per child."""
    shift = _BITS * i
    data = {}
    for j, (_, sums) in enumerate(children, 1):
        for slot, column in enumerate(sums):
            data[(j << 8) | slot] = column

    def evaluate(parts):
        products = []
        for code, c in parts:
            keys = []
            local = (code >> shift) & _SLOT
            k = 0
            while local:
                power = local & 63
                if power:
                    token = (k << 6) | power
                    if token not in data:
                        col = field(i, k)
                        if power == 1:
                            data[token] = col
                        elif power == 2:
                            data[token] = list(map(mul, col, col))
                        else:
                            data[token] = list(map(pow, col, repeat(power)))
                    keys.append(token)
                local >>= 6
                k += 1
            for j, (child_shift, _) in enumerate(children, 1):
                slot = (code >> child_shift) & _SLOT
                token = (j << 8) | slot
                if type(data[token]) is int:
                    c *= data[token]
                else:
                    keys.append(token)
            if c:
                products.append((keys, c))
        return _factor(products, data)

    return evaluate


def _collapse(poly, shift, values):
    """Absorb an entire independent subtree as integer coefficients."""
    rest = {}
    for key, c in poly.items():
        lane = (key >> shift) & _SLOT
        outer = key ^ (lane << shift)
        rest[outer] = rest.get(outer, 0) + c * values[lane]
    return {key: c for key, c in rest.items() if c}


def solve(tables, edges, group, expr):
    """Return sorted (root key, count, polynomial sum) triples for a join tree."""
    if not all(tables):
        return ()

    poly = _expand(expr, tables, edges)
    independent = 1
    children = [[] for _ in tables]
    columns = [{} for _ in tables]

    def field(i, k):
        cache = columns[i]
        if k not in cache:
            cache[k] = list(map(itemgetter(k), tables[i]))
        return cache[k]

    for i in range(len(tables) - 1, 0, -1):
        p, a, op, b = edges[i - 1]
        shift = _BITS * i
        mask = _SLOT << shift
        for child_shift, _ in children[i]:
            mask |= _SLOT << child_shift
        poly, sums = _split(poly, mask, shift)
        evaluate = _row_evaluator(i, field, children[i])
        if op != "*":
            apply = _join(field(i, b), field(p, a), op)
        values = []
        for parts in sums:
            column = evaluate(parts)
            if op == "*":
                value = len(tables[i]) * column if type(column) is int else sum(column)
            else:
                value = apply(column)
            # Two descendants can match disjoint rows even in a subtree
            # linked by an unconditional edge. Only the count can veto it.
            if not values and not value:
                return ()
            values.append(value)

        if op == "*" or all(type(v) is int for v in values):
            # The polynomial absorbs weighted sums, including the count for
            # omitted factors. The separate count needs this multiplier once.
            independent *= values[0]
            poly = _collapse(poly, shift, values)
        else:
            children[p].append((shift, values))
        children[i] = []
        columns[i].clear()

    evaluate = _row_evaluator(0, field, children[0])
    groups, bins = _bins(field(0, group))
    size = len(groups)
    counts = _collect(evaluate([(0, 1)]), bins, size)
    if not any(counts):
        return ()
    if len(poly) == 1:
        key, scale = next(iter(poly.items()))
        totals = _collect(evaluate([(key, 1)]), bins, size) if key else counts
        if scale != 1:
            totals = [scale * x for x in totals]
    else:
        totals = _collect(evaluate(poly.items()), bins, size)
    return tuple((key, counts[j] * independent, totals[j])
                 for key, j in sorted(groups.items()) if counts[j])
