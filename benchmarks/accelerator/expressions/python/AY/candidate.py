"""Column-wise tree aggregation with per-call join routing."""

from bisect import bisect_left, bisect_right
from collections import Counter
from itertools import accumulate, repeat
from operator import add, eq, ge, gt, itemgetter, le, lt, mul, ne, sub


def _expand(expr):
    # A byte counts the occurrences of one field. At most 48 leaves fit.
    if type(expr) is int:
        return {0: expr} if expr else {}
    op, a, b = expr
    if op == "col":
        return {1 << (32 * a + 8 * b): 1}
    left = _expand(a)
    right = _expand(b)
    if op == "*":
        result = {}
        for u, x in left.items():
            for v, y in right.items():
                code = u + v
                result[code] = result.get(code, 0) + x * y
        return result
    sign = 1 if op == "+" else -1
    for code, val in right.items():
        left[code] = left.get(code, 0) + sign * val
    return left


def _local(rows, code):
    powers = code.to_bytes(4, "little")
    a, b, c, d = powers
    degree = a + b + c + d
    if degree == 1:
        return tuple(map(itemgetter(powers.index(1)), rows))
    if degree <= 3:
        indices = (0,) * a + (1,) * b + (2,) * c + (3,) * d
        if degree == 2:
            i, j = indices
            return tuple(r[i] * r[j] for r in rows)
        i, j, k = indices
        return tuple(r[i] * r[j] * r[k] for r in rows)
    if degree in powers:
        i = powers.index(degree)
        return tuple(r[i] ** degree for r in rows)
    return tuple(x ** a * y ** b * z ** c * w ** d for x, y, z, w in rows)


def _gather(positions):
    # itemgetter returns an int for one index. A constant result can be
    # pulled through every remaining sum without expanding a parent column.
    first = positions[0]
    if positions[-1] == first and positions.count(first) == len(positions):
        return itemgetter(first)
    return itemgetter(*positions)


def _buckets(keys, labels):
    """Compile groups once when at least four rows share a key on average."""
    groups = {key: [] for key in labels}
    for i, key in enumerate(keys):
        groups[key].append(i)
    return _reducers(groups.values())


def _reducers(groups):
    picks = tuple((len(g), itemgetter(*g)) for g in groups)

    def reduce(values):
        if values is None:
            return [size for size, _ in picks]
        return [sum(get(values)) if size > 1 else get(values) for size, get in picks]

    return reduce


def _equality(keys, parent, exclude):
    n = len(keys)
    # In the sparse case the last occurrence represents the entire group.
    index = dict(zip(keys, range(n)))
    distinct = len(index)
    dense = 4 * distinct <= n
    if dense:
        reduce = _buckets(keys, index)
        index = dict(zip(index, range(distinct)))
        missing = distinct
    else:
        duplicates = () if distinct == n else tuple(
            (index[k], i) for i, k in enumerate(keys) if index[k] != i
        )
        missing = n

        def reduce(values):
            out = [1] * n if values is None else list(values)
            for dest, src in duplicates:
                out[dest] += out[src]
            return out

    positions = tuple(index.get(k, missing) for k in parent)
    pad = missing in positions
    if pad and positions.count(missing) == len(positions):
        return _all_rows(n) if exclude else (lambda v: 0)
    select = _gather(positions)
    direct = distinct == n and not pad

    def send(values):
        if direct:
            equal = 1 if values is None else select(values)
        else:
            bins = reduce(values)
            if pad:
                bins.append(0)
            if exclude and dense and len(bins) <= len(positions):
                # Complement once per child key before broadcasting to parents.
                return select(tuple(map(sub, repeat(sum(bins)), bins)))
            equal = select(bins)
        if not exclude:
            return equal
        total = n if values is None else sum(values)
        if type(equal) is int:
            return total - equal
        return tuple(map(sub, repeat(total), equal))

    return send


def _all_rows(n):
    return lambda v: n if v is None else sum(v)


def _subset(n, keep):
    if not keep:
        return lambda v: 0
    if len(keep) == n:
        return _all_rows(n)
    get = itemgetter(*keep)
    if len(keep) == 1:
        return lambda v: 1 if v is None else get(v)
    return lambda v: len(keep) if v is None else sum(get(v))


def _few_thresholds(keys, parent, thresholds, op):
    """Sort only the parent thresholds and bucket child rows between them."""
    # For < and <= the boundary is the number of eligible parents on the
    # left. For > and >= it is the first eligible parent on the right.
    boundary = bisect_left if op in ("<", ">=") else bisect_right
    buckets = [[] for _ in range(len(thresholds) + 1)]
    for i, key in enumerate(keys):
        buckets[boundary(thresholds, key)].append(i)
    if op in ("<", "<="):
        thresholds.reverse()
        buckets.reverse()

    # The last bucket matches no parent. Empty buckets share the previous cut.
    groups = []
    cuts = {}
    for key, bucket in zip(thresholds, buckets):
        if bucket:
            groups.append(bucket)
        cuts[key] = len(groups)
    if not groups:
        return lambda v: 0
    reduce = _reducers(groups)
    select = _gather(tuple(map(cuts.__getitem__, parent)))
    return lambda v: select(tuple(accumulate(reduce(v), initial=0)))


def _ordered(keys, parent, op):
    unique = set(keys)
    queries = dict.fromkeys(parent)
    if len(queries) < len(unique) and 4 * len(queries) <= len(keys):
        return _few_thresholds(keys, parent, sorted(queries), op)

    # Parent < child and parent <= child select suffixes of child keys.
    reverse = op in ("<", "<=")
    raw = len(keys) > 1 and 4 * len(unique) > len(keys)
    if raw:
        order = sorted(range(len(keys)), key=keys.__getitem__)
        ordered = tuple(map(keys.__getitem__, order))
        if reverse:
            order.reverse()
        reduce = itemgetter(*order)
    else:
        ordered = sorted(unique)
        reduce = _buckets(keys, reversed(ordered) if reverse else ordered)

    # One binary search per distinct parent key when repetition warrants it.
    bisect = bisect_right if op in ("<", ">=") else bisect_left
    if len(queries) * 2 <= len(parent):
        boundaries = {k: bisect(ordered, k) for k in queries}
        cuts = tuple(map(boundaries.__getitem__, parent))
    else:
        cuts = tuple(map(bisect, repeat(ordered), parent))
    if reverse:
        cuts = tuple(map(sub, repeat(len(ordered)), cuts))

    first = cuts[0]
    if first == cuts[-1] and cuts.count(first) == len(cuts):
        if not first:
            return lambda v: 0
        if first == len(ordered):
            return _all_rows(len(keys))
        if raw:
            return _subset(len(keys), order[:first])
        select = itemgetter(first)
    else:
        select = itemgetter(*cuts)

    def send(values):
        if raw and values is None:
            return cuts
        return select(tuple(accumulate(reduce(values), initial=0)))

    return send


def _route(child, parent, edge):
    _, a, op, b = edge
    n = len(child)
    if op == "*":
        return _all_rows(n)
    queries = tuple(map(itemgetter(a), parent))
    keys = tuple(map(itemgetter(b), child))
    if queries[-1] == queries[0] and queries.count(queries[0]) == len(queries):
        test = {"==": eq, "!=": ne, "<": lt, ">": gt, "<=": le, ">=": ge}[op]
        x = queries[0]
        return _subset(n, tuple(i for i, k in enumerate(keys) if test(x, k)))
    if op in ("==", "!="):
        return _equality(keys, queries, op == "!=")
    return _ordered(keys, queries, op)


class _Node:
    """Produce each requested subtree product projected onto parent rows."""

    def __init__(self, i, requests, tables, edges, children, masks):
        self.rows = tables[i]
        self.mask = masks[i]
        self.shift = 32 * i
        needed = Counter(key & self.mask for key in requests)
        self.cache = {key: None for key, n in needed.items() if n > 1}
        local = Counter((key >> self.shift) & 0xffffffff for key in needed)
        self.locals = {key: None for key, n in local.items() if n > 1 and key}
        self.children = tuple(_Node(c, needed, tables, edges, children, masks)
                              for c in children[i])
        # Different local powers can use exactly the same sibling product.
        self.products = {}
        if len(self.children) > 1 and len(local) > 1:
            self.child_mask = self.mask ^ (0xffffffff << self.shift)
            uses = Counter(k & self.child_mask for k in needed)
            self.products = {k: None for k, n in uses.items() if n > 1}
        if i:
            edge = edges[i - 1]
            self.route = _route(self.rows, tables[edge[0]], edge)
        else:
            self.route = None

    def column(self, key):
        key &= self.mask
        cached = self.cache.get(key)
        if cached is not None:
            return cached
        # None means an all-ones vector. Keep common scalar factors separate.
        product = None
        if self.products:
            part = key & self.child_mask
            product = self.products.get(part)
        if product is not None:
            scalar, values = product
        else:
            scalar = 1
            values = None
            for child in self.children:
                factor, vec = child.column(key)
                scalar *= factor
                if not scalar:
                    break
                if vec is not None:
                    values = vec if values is None else tuple(map(mul, values, vec))
            if self.products and part in self.products:
                self.products[part] = scalar, values

        if scalar:
            code = (key >> self.shift) & 0xffffffff
            if code:
                vec = self.locals.get(code)
                if vec is None:
                    vec = _local(self.rows, code)
                    if code in self.locals:
                        self.locals[code] = vec
                values = vec if values is None else tuple(map(mul, values, vec))
            if self.route is not None:
                values = self.route(values)
                if type(values) is int:
                    scalar *= values
                    values = None

        result = (scalar, values if scalar else None)
        if key in self.cache:
            self.cache[key] = result
        return result


def solve(tables, edges, group, expr):
    if not all(tables):
        return ()
    terms = {k: v for k, v in _expand(expr).items() if v}
    constant = terms.pop(0, 0)
    children = [[] for _ in tables]
    masks = [0xffffffff << (32 * i) for i in range(len(tables))]
    for i in range(len(edges), 0, -1):
        parent = edges[i - 1][0]
        children[parent].append(i)
        masks[parent] |= masks[i]
    root = _Node(0, (0, *terms), tables, edges, children, masks)
    multiplier, counts = root.column(0)
    if not multiplier or (counts is not None and not any(counts)):
        return ()

    totals = None
    bias = 0
    for key, coefficient in terms.items():
        factor, values = root.column(key)
        factor *= coefficient
        if not factor:
            continue
        if values is None:
            bias += factor
        elif totals is None:
            totals = values if factor == 1 else tuple(map(mul, repeat(factor), values))
        elif factor == 1:
            totals = tuple(map(add, totals, values))
        elif factor == -1:
            totals = tuple(map(sub, totals, values))
        else:
            totals = tuple(map(add, totals, map(mul, repeat(factor), values)))

    if totals is None and counts is None:
        # One constant count and total per row, with no conditional vectors.
        frequencies = Counter(map(itemgetter(group), tables[0]))
        per_row = bias + constant * multiplier
        return tuple((key, frequencies[key] * multiplier, frequencies[key] * per_row)
                     for key in sorted(frequencies))
    if totals is None:
        totals = repeat(bias)
    elif bias:
        totals = map(add, totals, repeat(bias))
    groups = {}
    for row, count, total in zip(tables[0], counts if counts is not None else repeat(1), totals):
        if count:
            label = row[group]
            old = groups.get(label)
            if old is None:
                groups[label] = [count, total]
            else:
                old[0] += count
                old[1] += total
    answer = []
    for label in sorted(groups):
        count, total = groups[label]
        count *= multiplier
        answer.append((label, count, total + constant * count))
    return tuple(answer)
