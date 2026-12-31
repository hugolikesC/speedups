"""Exact grouped polynomial sums with feasible-row pruning on a join tree."""

from bisect import bisect_left, bisect_right
from collections import Counter
from itertools import accumulate, repeat
from operator import itemgetter, mul


def _polynomial(expr):
    # A monomial has one byte per exponent. At most 48 leaves prevent carries.
    if type(expr) is int:
        return {0: expr} if expr else {}
    op, x, y = expr
    if op == "col":
        return {1 << (32 * x + 8 * y): 1}
    left = _polynomial(x)
    right = _polynomial(y)
    if op == "*":
        result = {}
        for a, f in left.items():
            for b, g in right.items():
                result[a + b] = result.get(a + b, 0) + f * g
    else:
        result = left
        sign = 1 if op == "+" else -1
        for k, v in right.items():
            result[k] = result.get(k, 0) + sign * v
    return {k: v for k, v in result.items() if v}


def _viable(parents, a, op, b, children):
    """Keep parents with at least one feasible choice in this child subtree."""
    if op == "*":
        return parents
    column = itemgetter(b)
    if op == "==":
        keys = set(map(column, children))
        return [r for r in parents if r[a] in keys]
    if op == "!=":
        value = children[0][b]
        if any(r[b] != value for r in children):
            return parents
        return [r for r in parents if r[a] != value]
    if op in ("<", "<="):
        limit = max(map(column, children)) + (op == "<=")
        return [r for r in parents if r[a] < limit]
    limit = min(map(column, children)) - (op == ">=")
    return [r for r in parents if r[a] > limit]


def _buckets(slots, size, picks=None, complement=False):
    """Compile a sum by bucket followed by an optional lookup per parent."""
    def fold(values):
        totals = [0] * size
        if values is None:
            for j in slots:
                totals[j] += 1
        else:
            for j, v in zip(slots, values):
                totals[j] += v
        if picks is None:
            return totals
        if complement:
            whole = sum(totals)
            totals = [whole - v for v in totals]
        return list(map(totals.__getitem__, picks))
    return fold


def _categorical(parents, a, op, b, rows):
    ids = {}
    picks = [ids.setdefault(r[a], len(ids)) for r in parents]
    size = len(ids)
    if size == 1:
        key = parents[0][a]
        if op == "==":
            return [r for r in rows if r[b] == key], None
        return [r for r in rows if r[b] != key], None

    if op == "!=":
        # A value absent from the parent domain contributes to every parent.
        slots = [ids.get(r[b], size) for r in rows]
        if min(slots) == size:
            return rows, None
        return rows, _buckets(slots, size + 1, picks, True)

    live = []
    slots = []
    for row in rows:
        j = ids.get(row[b])
        if j is not None:
            live.append(row)
            slots.append(j)
    if len(live) == size:
        # The upward pass guarantees every parent key occurs. Equal counts
        # therefore prove a single child per key. Avoid all bucket additions.
        aligned = [None] * size
        for j, row in zip(slots, live):
            aligned[j] = row

        def take(values):
            if values is None:
                return None
            values = list(values)
            if size == len(picks):
                return values
            return list(map(values.__getitem__, picks))
        return aligned, take
    return live, _buckets(slots, size, picks)


def _ordered(parents, a, op, b, rows):
    # Remove children unreachable from any surviving parent before sorting.
    keys = tuple(map(itemgetter(a), parents))
    column = itemgetter(b)
    suffix = op in ("<", "<=")
    if suffix:
        bound = min(keys) - (op == "<=")
        live = [r for r in rows if r[b] > bound]
        if min(map(column, live)) > max(keys) - (op == "<="):
            return live, None
        cut = bisect_right if op == "<" else bisect_left
    else:
        bound = max(keys) + (op == ">=")
        live = [r for r in rows if r[b] < bound]
        if max(map(column, live)) < min(keys) + (op == ">="):
            return live, None
        cut = bisect_left if op == ">" else bisect_right

    live.sort(key=column)
    ordered = tuple(map(column, live))
    # When bounds repeat, find each distinct rank only once. The sample
    # decides whether to group, never which bounds can share a rank.
    repeat_keys = len(keys) >= 64 and len(set(keys[:32])) <= 16
    queries = dict.fromkeys(keys) if repeat_keys else keys
    if suffix:
        n = len(live)
        stops = [n - cut(ordered, key) for key in queries]
        live.reverse()
    else:
        stops = [cut(ordered, key) for key in queries]
    if repeat_keys:
        ranks = dict(zip(queries, stops))
        stops = list(map(ranks.__getitem__, keys))

    def fold(values):
        if values is None:
            return stops
        prefix = list(accumulate(values, initial=0))
        return list(map(prefix.__getitem__, stops))
    return live, fold


class _Node:
    """Pass one vector to a parent, or one scalar for an independent tree."""

    def __init__(self, i, rows, fold):
        self.shift = 32 * i
        self.mask = 0xFFFFFFFF << self.shift
        self.rows = rows
        self.fold = fold
        self.children = []
        self.cache = {}

    def plan(self, keys):
        self.uses = Counter(key & self.mask for key in keys)
        for child in self.children:
            child.plan(self.uses)

    def message(self, key):
        # Terms differing only outside this subtree share their result.
        key &= self.mask
        remaining = self.uses[key] - 1
        self.uses[key] = remaining
        if key in self.cache:
            return self.cache[key] if remaining else self.cache.pop(key)
        result = self.compute(key)
        if remaining:
            self.cache[key] = result
        return result

    def compute(self, key):
        values = None  # One per physical row.
        for child in self.children:
            vector = child.message(key)
            if vector is not None:
                values = vector if values is None else map(mul, values, vector)

        local = (key >> self.shift) & 0xFFFFFFFF
        if local:
            for i, power in enumerate(local.to_bytes(4, "little")):
                if power:
                    field = map(itemgetter(i), self.rows)
                    if power > 1:
                        field = map(pow, field, repeat(power))
                    values = field if values is None else map(mul, values, field)

        if self.fold is None:
            return len(self.rows) if values is None else sum(values)
        return self.fold(values)


def _eliminate(node, terms):
    """Sum out one independent component, then coalesce remaining monomials."""
    needed = {key & node.mask for key in terms}
    needed.add(0)
    node.plan(needed)
    sums = {key: node.message(key) for key in needed}
    reduced = {}
    for key, coefficient in terms.items():
        part = key & node.mask
        rest = key ^ part
        reduced[rest] = reduced.get(rest, 0) + coefficient * sums[part]
    return sums[0], {k: c for k, c in reduced.items() if c}


def solve(tables, edges, group, expr):
    """Compute sorted (label, count, expression total) rows."""
    if not all(tables):
        return ()
    rows = list(tables)
    for i in range(len(edges), 0, -1):
        p, a, op, b = edges[i - 1]
        rows[p] = _viable(rows[p], a, op, b, rows[i])
        if not rows[p]:
            return ()

    labels = sorted({row[group] for row in rows[0]})
    ids = {label: i for i, label in enumerate(labels)}
    slots = [ids[row[group]] for row in rows[0]]
    root = _Node(0, rows[0], _buckets(slots, len(labels)))
    nodes = [root]
    independent = []
    for i, (p, a, op, b) in enumerate(edges, 1):
        parent = nodes[p]
        if op == "*":
            live, fold = rows[i], None
        elif op in ("==", "!="):
            live, fold = _categorical(parent.rows, a, op, b, rows[i])
        else:
            live, fold = _ordered(parent.rows, a, op, b, rows[i])
        node = _Node(i, live, fold)
        nodes.append(node)
        if fold is None:
            independent.append(node)
        else:
            parent.children.append(node)

    for i in range(len(edges), 0, -1):
        if nodes[i].fold is not None:
            nodes[edges[i - 1][0]].mask |= nodes[i].mask

    terms = _polynomial(expr)
    multiplicity = 1
    for component in independent:
        count, terms = _eliminate(component, terms)
        multiplicity *= count
    constant = terms.pop(0, 0)
    root.plan((0, *terms))
    counts = root.message(0)
    totals = [constant * count for count in counts]
    for key, coefficient in terms.items():
        values = root.message(key)
        totals = [old + coefficient * v for old, v in zip(totals, values)]
    if multiplicity != 1:
        counts = [count * multiplicity for count in counts]
    return tuple(zip(labels, counts, totals))
