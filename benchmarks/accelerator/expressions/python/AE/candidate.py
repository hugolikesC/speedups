"""Exact grouped sums on a comparison tree, with shared subtree products."""

from bisect import bisect_left, bisect_right
from collections import Counter
from itertools import accumulate, repeat
from operator import add, itemgetter, mul, neg


def _plus(poly, key, delta):
    value = poly.get(key, 0) + delta
    if value:
        poly[key] = value
    else:
        poly.pop(key, None)


def _expand(expr):
    # A column exponent occupies six bits. Even 95 nodes have at most 48 leaves.
    if type(expr) is int:
        return {0: expr} if expr else {}
    op, a, b = expr
    if op == "col":
        return {1 << (24 * a + 6 * b): 1}
    left, right = _expand(a), _expand(b)
    if op == "*":
        result = {}
        for x, u in left.items():
            for y, v in right.items():
                _plus(result, x + y, u * v)
        return result
    sign = 1 if op == "+" else -1
    for key, value in right.items():
        _plus(left, key, sign * value)
    return left


def _local(rows, code):
    """One nonconstant monomial, keeping factors on the same physical row."""
    values = None
    while code:
        col = ((code & -code).bit_length() - 1) // 6
        power = (code >> (6 * col)) & 63
        code ^= power << (6 * col)
        lane = map(itemgetter(col), rows)
        if power != 1:
            lane = map(pow, lane, repeat(power))
        values = lane if values is None else map(mul, values, lane)
    return values


def _link(rows, field, op, parents, parent_field):
    """Compile a matching rule for every channel. None denotes all ones."""
    queries = map(itemgetter(parent_field), parents)
    if op in ("==", "!="):
        index = {}
        slots = [index.setdefault(k, len(index)) for k in map(itemgetter(field), rows)]
        size = len(index)
        picks = [index.get(k, size) for k in queries]
        unique = size == len(rows)
        if unique:
            slots = None

        def match(values):
            if unique:
                sums = [1] * size if values is None else list(values)
                sums.append(0)
            else:
                sums = [0] * (size + 1)
                if values is None:
                    for j in slots:
                        sums[j] += 1
                else:
                    for j, v in zip(slots, values):
                        sums[j] += v
            if op == "!=":
                total = sum(sums)
                sums = [total - v for v in sums]
            return list(map(sums.__getitem__, picks))

        return match

    # Parent > child uses the prefix before ties, parent >= child includes ties.
    # Parent < child and <= child use the corresponding reversed suffix.
    descending = op in ("<", "<=")
    ordered = list(map(itemgetter(field), reversed(rows) if descending else rows))
    cut = bisect_left if op in (">", "<=") else bisect_right
    stops = list(map(cut, repeat(ordered), queries))
    if descending:
        n = len(rows)
        stops = [n - pos for pos in stops]

    def match(values):
        if values is None:
            return stops
        prefix = list(accumulate(values, initial=0))
        return list(map(prefix.__getitem__, stops))

    return match


def _take(uses, cache, key, compute):
    """Only materialize shared results until the last planned consumer."""
    if key in cache:
        value = cache[key]
    else:
        value = compute(key)
    uses[key] -= 1
    if uses[key]:
        cache[key] = value
    else:
        cache.pop(key, None)
    return value


def _weights(children, key):
    if not children:
        return None
    result = children[0].take(key)
    if len(children) == 1:
        return result
    for child in children[1:]:
        result = map(mul, result, child.take(key))
    return list(result)


class _Node:
    def __init__(self, number, rows):
        self.rows = rows
        self.shift = 24 * number
        self.fields = ((1 << 24) - 1) << self.shift
        self.children = []
        self.below = 0
        self.send = None

    def plan(self, keys):
        self.mask = self.fields | self.below
        self.uses = Counter(k & self.mask for k in keys)
        self.messages = {}
        if self.children:
            self.products = Counter(k & self.below for k in self.uses)
            self.shared = {}
            for child in self.children:
                child.plan(self.products)

    def take(self, key):
        return _take(self.uses, self.messages, key & self.mask, self._compute)

    def _combine(self, key):
        return _weights(self.children, key)

    def _compute(self, key):
        values = None
        if self.children:
            values = _take(self.products, self.shared, key & self.below, self._combine)
        code = (key & self.fields) >> self.shift
        if code:
            lane = _local(self.rows, code)
            values = lane if values is None else map(mul, values, lane)
        if self.send is None:
            return len(self.rows) if values is None else sum(values)
        return self.send(values)


def _detach(node, poly):
    """Sum an independent component into coefficients and remove its fields."""
    mask = node.fields | node.below
    keys = {0: None}
    keys.update((k & mask, None) for k in poly)
    node.plan(keys)
    count = node.take(0)
    if not count:
        return 0, {}
    moments = {0: count}
    result = {}
    for k, coefficient in poly.items():
        code = k & mask
        if code not in moments:
            moments[code] = node.take(code)
        _plus(result, k ^ code, coefficient * moments[code])
    return count, result


def _root_values(rows, terms, weights):
    """Add local terms sharing all descendant powers before multiplying."""
    values = None
    constant = 0
    for code, coefficient in terms:
        if not code:
            constant = coefficient
            continue
        lane = _local(rows, code)
        if coefficient == -1:
            lane = map(neg, lane)
        elif coefficient != 1:
            lane = map(mul, lane, repeat(coefficient))
        values = lane if values is None else map(add, values, lane)
    if values is None:
        if constant == 1:
            return weights
        return map(mul, weights, repeat(constant))
    if constant:
        values = map(add, values, repeat(constant))
    return values if weights is None else map(mul, values, weights)


def solve(tables, edges, group, expr):
    if not all(tables):
        return ()
    poly = _expand(expr)
    # Put each ordered child into prefix order before compiling its own
    # children's lookups. All intermediate columns then use the same row order.
    nodes = [_Node(0, tables[0])]
    for i, (_, _, op, field) in enumerate(edges, 1):
        rows = tables[i]
        if op in ("<", "<=", ">", ">="):
            rows = sorted(rows, key=itemgetter(field), reverse=op in ("<", "<="))
        nodes.append(_Node(i, rows))
    multiplicity = 1
    for i in range(len(tables) - 1, 0, -1):
        p, a, op, b = edges[i - 1]
        node = nodes[i]
        if op == "*":
            count, poly = _detach(node, poly)
            if not count:
                return ()
            multiplicity *= count
        else:
            node.send = _link(node.rows, b, op, nodes[p].rows, a)
            nodes[p].children.append(node)
            nodes[p].below |= node.fields | node.below

    root = nodes[0]
    constant = poly.pop(0, 0)
    if not poly and not root.children:
        sizes = Counter(map(itemgetter(group), root.rows))
        return tuple((k, n * multiplicity, n * constant) for k, n in sorted(sizes.items()))
    bundles = {0: []}
    for key, coefficient in poly.items():
        bundles.setdefault(key & root.below, []).append((key & root.fields, coefficient))
    for child in root.children:
        child.plan(bundles)

    counts = _weights(root.children, 0)
    if counts is not None and not any(counts):
        return ()
    totals = None
    for key, terms in bundles.items():
        if terms:
            weights = counts if not key else _weights(root.children, key)
            lane = _root_values(root.rows, terms, weights)
            totals = lane if totals is None else list(map(add, totals, lane))

    groups = {}
    counts = repeat(1) if counts is None else counts
    totals = repeat(0) if totals is None else totals
    for row, n, v in zip(root.rows, counts, totals):
        if n:
            key = row[group]
            pair = groups.get(key)
            if pair is None:
                groups[key] = [n, v]
            else:
                pair[0] += n
                pair[1] += v
    return tuple((k, n * multiplicity, v + n * constant)
                 for k, (n, v) in sorted(groups.items()))
