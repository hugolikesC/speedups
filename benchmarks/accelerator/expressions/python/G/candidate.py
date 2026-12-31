"""Exact grouped arithmetic on trees of comparison joins."""

from bisect import bisect_left, bisect_right
from itertools import accumulate, repeat
from operator import add, itemgetter, mul, sub


# At most 48 leaves in 95 nodes. Six bits per exponent suffice even
# before like terms cancel. Each table occupies four consecutive fields.
_LOCAL = (1 << 24) - 1


def _add(terms, key, value):
    value += terms.get(key, 0)
    if value:
        terms[key] = value
    else:
        terms.pop(key, None)


def _polynomial(expr):
    if type(expr) is int:
        return {0: expr} if expr else {}
    op, x, y = expr
    if op == "col":
        return {1 << (24 * x + 6 * y): 1}
    left = _polynomial(x)
    right = _polynomial(y)
    if op == "*":
        product = {}
        for p, a in left.items():
            for q, b in right.items():
                _add(product, p + q, a * b)
        return product
    for q, b in right.items():
        _add(left, q, b if op == "+" else -b)
    return left


def _uses(keys, mask):
    """How many distinct parent requests need each child monomial?"""
    uses = {}
    for key in keys:
        part = key & mask
        uses[part] = uses.get(part, 0) + 1
    return uses


def _last_uses(uses, key, entry):
    """Release a stored vector as its last consumer acquires it."""
    entry[0] -= 1
    if not entry[0]:
        del uses[key]
    return entry[1]


def _buckets(rows, col):
    # Slot numbers follow first occurrences, including when all keys differ.
    index = {}
    bins = [index.setdefault(row[col], len(index)) for row in rows]
    return index, bins


def _reduce(values, bins, size):
    if size == 1:
        return [sum(values)]
    if size == len(bins):
        return list(values)
    totals = [0] * size
    for slot, value in zip(bins, values):
        totals[slot] += value
    return totals


def _local(rows, powers):
    """Stream one product per row. Even repeated fields use that same row."""
    values = None
    while powers:
        column = ((powers & -powers).bit_length() - 1) // 6
        exponent = (powers >> (6 * column)) & 63
        powers -= exponent << (6 * column)
        field = map(itemgetter(column), rows)
        if exponent > 1:
            field = map(pow, field, repeat(exponent))
        values = field if values is None else map(mul, values, field)
    return values


class _Node:
    """Plan one connected subtree. All caches belong to this invocation."""

    def __init__(self, tables, children, masks, i, uses):
        self.rows = tables[i]
        self.mask = masks[i]
        self.shift = 24 * i
        self.local_mask = _LOCAL << self.shift
        # On first evaluation, a use count above one becomes a pair
        # containing the remaining count and the reusable row vector.
        self.uses = uses
        self.local_uses = _uses(uses, self.local_mask)
        self.children = []
        for child, a, op, b in children[i]:
            needs = _uses(uses, masks[child])
            node = _Node(tables, children, masks, child, needs)
            node.bind(self.rows, a, op, b)
            self.children.append(node)

    def bind(self, parents, a, op, b):
        """Prepare one lookup per parent row, shared by all its terms."""
        self.op = op
        positions, self.bins = _buckets(self.rows, b)
        self.size = len(positions)
        probes = map(itemgetter(a), parents)
        if op == "==" or op == "!=":
            self.picks = tuple(map(positions.get, probes, repeat(self.size)))
        else:
            keys = sorted(positions)
            # Parent > child and parent <= child split immediately before ties.
            cut = bisect_left if op in (">", "<=") else bisect_right
            self.picks = tuple(map(cut, repeat(keys), probes))
            self.suffix = op in ("<", "<=")
            if self.suffix:
                keys.reverse()
            self.order = tuple(map(positions.__getitem__, keys))

    def stream(self, key):
        local = key & self.local_mask
        values = None
        if local:
            uses = self.local_uses[local]
            if type(uses) is int:
                values = _local(self.rows, local >> self.shift)
                if uses > 1:
                    values = tuple(values)
                    self.local_uses[local] = [uses - 1, values]
            else:
                values = _last_uses(self.local_uses, local, uses)
        for child in self.children:
            other = child.message(key & child.mask)
            values = other if values is None else map(mul, values, other)
        return repeat(1, len(self.rows)) if values is None else values

    def message(self, key):
        """For each parent row, sum over the permitted child choices."""
        uses = self.uses[key]
        if type(uses) is not int:
            return _last_uses(self.uses, key, uses)
        grouped = _reduce(self.stream(key), self.bins, self.size)
        if self.op == "==":
            grouped.append(0)
        elif self.op == "!=":
            total = sum(grouped)
            grouped = [total - value for value in grouped]
            grouped.append(total)
        else:
            grouped = list(accumulate(map(grouped.__getitem__, self.order), initial=0))
            if self.suffix:
                grouped.reverse()
        values = map(grouped.__getitem__, self.picks)
        if uses > 1:
            values = tuple(values)
            self.uses[key] = [uses - 1, values]
        return values


def _root_result(node, terms, group, multiplier):
    index, bins = _buckets(node.rows, group)
    size = len(index)
    counts = _reduce(node.stream(0), bins, size)
    if not any(counts):
        return ()
    constant = terms.get(0, 0)
    combined = None
    pending = 0
    for key, coefficient in terms.items():
        if not key:
            continue
        values = node.stream(key)
        if combined is not None and coefficient == -1:
            combined = map(sub, combined, values)
        else:
            if coefficient != 1:
                values = map(mul, values, repeat(coefficient))
            combined = values if combined is None else map(add, combined, values)
        pending += 1
        # Limit the number of one-use iterators kept alive by a long sum.
        if pending == 6:
            combined = list(combined)
            pending = 0
    totals = [0] * size if combined is None else _reduce(combined, bins, size)
    return tuple((label, counts[i] * multiplier, totals[i] + counts[i] * constant)
                 for label, i in sorted(index.items()) if counts[i])


def solve(tables, edges, group, expr):
    """Return sorted (root label, combination count, expression sum) triples."""
    if not all(tables):
        return ()
    children = [[] for _ in tables]
    masks = [_LOCAL << (24 * i) for i in range(len(tables))]
    independent = []
    for i in range(len(tables) - 1, 0, -1):
        parent, a, op, b = edges[i - 1]
        if op == "*":
            independent.append(i)
        else:
            masks[parent] |= masks[i]
            children[parent].append((i, a, op, b))

    terms = _polynomial(expr)
    multiplier = 1
    # A free edge separates two independent choices. Sum out that component
    # first, combining terms that become identical on all remaining tables.
    for i in independent:
        mask = masks[i]
        required = _uses(terms, mask)
        required.setdefault(0, 1)
        node = _Node(tables, children, masks, i, required)
        count = sum(node.stream(0)) if node.children else len(node.rows)
        if not count:
            return ()
        multiplier *= count
        totals = {key: sum(node.stream(key)) for key in required if key}
        totals[0] = count
        reduced = {}
        for key, coefficient in terms.items():
            part = key & mask
            _add(reduced, key ^ part, coefficient * totals[part])
        terms = reduced
        del node

    required = dict.fromkeys(terms, 1)
    required[0] = 1
    root = _Node(tables, children, masks, 0, required)
    return _root_result(root, terms, group, multiplier)
