"""Exact grouped polynomial sums over a tree of comparisons."""

from bisect import bisect_left, bisect_right
from collections import Counter
from itertools import accumulate, repeat
from operator import add, itemgetter, mul, neg, sub


# At most 48 leaves. Each field gets a six-bit exponent, four per table.
_ROW = (1 << 24) - 1


def _terms(node, tables):
    if type(node) is int:
        return {0: node} if node else {}
    op, a, b = node
    if op == "col":
        if len(tables[a]) == 1:
            value = tables[a][0][b]
            return {0: value} if value else {}
        return {1 << (24 * a + 6 * b): 1}
    left = _terms(a, tables)
    if not left and op == "*":
        return {}
    right = _terms(b, tables)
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


def _restrict(rows, field, op, wanted):
    """Restrict a child to rows that can match a requested parent key."""
    if op == "*":
        return rows
    if op == "==":
        return [r for r in rows if r[field] in wanted]
    if op == "!=":
        if len(wanted) > 1:
            return rows
        p = next(iter(wanted))
        return [r for r in rows if r[field] != p]
    if op in ("<", "<="):
        p = min(wanted)
        if op == "<":
            return [r for r in rows if p < r[field]]
        return [r for r in rows if p <= r[field]]
    p = max(wanted)
    if op == ">":
        return [r for r in rows if p > r[field]]
    return [r for r in rows if p >= r[field]]


def _few_children(rows, field, op, wanted):
    """Sort the smaller child side and retain only prefixes parents read."""
    keys = sorted(set(map(itemgetter(field), rows)))
    split = bisect_left if op in (">", "<=") else bisect_right
    if op in ("<", "<="):
        size = len(keys)
        stop = {p: size - split(keys, p) for p in wanted}
        keys.reverse()
    else:
        stop = {p: split(keys, p) for p in wanted}
    ends = sorted(set(stop.values()) - {0})
    rank = {x: j for j, x in enumerate(ends)}
    parent = {k: rank[v] for k, v in stop.items() if v}
    if len(ends) == 1:
        return parent, None, 1, None
    # Every surviving child matches the most permissive parent.
    # Each interval between consecutive requested endpoints is one bin.
    slots = {}
    lo = 0
    for j, hi in enumerate(ends):
        for i in range(lo, hi):
            slots[keys[i]] = j
        lo = hi
    return parent, [slots[r[field]] for r in rows], len(ends), "prefix"


def _route(rows, field, op, wanted):
    """Index only surviving rows, with one result per distinct requested cut."""
    if op == "*" or len(wanted) == 1:
        return None, None, 1, None
    values = map(itemgetter(field), rows)
    if op == "==":
        parent = {k: i for i, k in enumerate(set(values))}
        bins = [parent[r[field]] for r in rows] if len(parent) > 1 else None
        return parent, bins, len(parent), None
    if op == "!=":
        shared = {k: i for i, k in enumerate(wanted.intersection(values))}
        if not shared:
            return None, None, 1, None
        # Unshared child keys all go to the same extra bin. An unshared
        # parent key asks for the grand total in that position.
        extra = len(shared)
        parent = {k: shared.get(k, extra) for k in wanted}
        bins = [shared.get(r[field], extra) for r in rows]
        return parent, bins, extra + 1, "complement"

    if len(wanted) > len(rows):
        return _few_children(rows, field, op, wanted)
    keys = sorted(wanted)
    split = bisect_left if op in ("<", ">=") else bisect_right
    cuts = map(split, repeat(keys), values)
    if op in ("<", "<="):
        # Traverse parents from largest to smallest, still using prefix sums.
        first = list(map(sub, repeat(len(keys)), cuts))
        keys.reverse()
    else:
        first = list(cuts)
    starts = sorted(set(first))
    width = len(starts)
    if width == len(keys):
        return {k: i for i, k in enumerate(keys)}, first, width, "prefix"
    parent = {}
    for j, low in enumerate(starts):
        high = starts[j + 1] if j + 1 < width else len(keys)
        for i in range(low, high):
            parent[keys[i]] = j
    rank = {cut: j for j, cut in enumerate(starts)}
    bins = list(map(rank.__getitem__, first)) if width > 1 else None
    return parent, bins, width, "prefix"


def _powers(rows, code):
    """Multiply aligned field values from the same physical row."""
    values = None
    while code:
        field = ((code & -code).bit_length() - 1) // 6
        shift = 6 * field
        power = (code >> shift) & 63
        column = map(itemgetter(field), rows)
        if power != 1:
            column = map(pow, column, repeat(power))
        values = column if values is None else map(mul, values, column)
        code -= power << shift
    return values


class _Node:
    __slots__ = ("rows", "shift", "mask", "links", "bins", "width", "mode",
                 "counts", "uses", "cache")

    def __init__(self, rows, index, mask, links, bins, width, mode, uses):
        self.rows = rows
        self.shift = 24 * index
        self.mask = mask
        self.links = links
        self.bins = bins
        self.width = width
        self.mode = mode
        self.uses = uses
        self.cache = {}

    def get(self, code):
        left = self.uses[code] - 1
        self.uses[code] = left
        value = self.cache.get(code)
        if value is None:
            value = self.reduce(code)
            if len(value) == 1:
                value = value[0]
            if left:
                self.cache[code] = value
        elif not left:
            del self.cache[code]
        return value

    def factors(self, code):
        """Return an aligned row stream and the factors common to every row."""
        own = (code >> self.shift) & _ROW
        values = _powers(self.rows, own) if own else None
        scale = 1
        for child, indices, counts in self.links:
            projection = code & child.mask
            if projection:
                part = child.get(projection)
                if type(part) is int:
                    scale *= part
                    continue
                lane = map(part.__getitem__, indices)
            elif type(counts) is int:
                scale *= counts
                continue
            else:
                lane = counts
            values = lane if values is None else map(mul, values, lane)

        return values, scale

    def reduce(self, code):
        """One projected monomial, or the matching count for code zero."""
        values, scale = self.factors(code)
        return self.collect(values, scale)

    def collect(self, values, scale):
        if not scale:
            return [0] * self.width
        if self.width == 1:
            return [scale * (len(self.rows) if values is None else sum(values))]
        sums = [0] * self.width
        if values is None:
            for i in self.bins:
                sums[i] += 1
        else:
            for i, v in zip(self.bins, values):
                sums[i] += v
        if self.mode == "prefix":
            sums = list(accumulate(sums))
        elif self.mode == "complement":
            total = sum(sums)
            sums = [total - v for v in sums]
            sums[-1] = total
        if scale != 1:
            sums = [x * scale for x in sums]
        return sums


def _build(i, tables, edges, group, children, masks, uses, wanted=None):
    rows = tables[i]
    if i:
        _, _, op, field = edges[i - 1]
        rows = _restrict(rows, field, op, wanted)
        if not rows:
            return None

    # Finish one branch at a time. Unmatched parent rows cannot contribute
    # to later branches. Delay alignment until all siblings have filtered.
    branches = []
    for c in children[i]:
        _, col, relation, _ = edges[c - 1]
        demand = None if relation == "*" else set(map(itemgetter(col), rows))
        sub = masks[c]
        need = Counter(k & sub for k in uses if k & sub)
        built = _build(c, tables, edges, group, children, masks, need, demand)
        if built is None:
            return None
        child, lookup = built
        if lookup is not None and len(lookup) < len(demand):
            rows = [r for r in rows if r[col] in lookup]
            if not rows:
                return None
        branches.append((child, col, lookup))

    links = []
    for child, col, lookup in branches:
        indices = None
        counts = child.counts
        if child.width > 1:
            indices = list(map(lookup.__getitem__, map(itemgetter(col), rows)))
            if type(counts) is not int:
                counts = list(map(counts.__getitem__, indices))
        links.append((child, indices, counts))

    if not i:
        labels = sorted(set(map(itemgetter(group), rows)))
        width, mode = len(labels), None
        bins = None
        if width > 1:
            slots = {v: j for j, v in enumerate(labels)}
            bins = [slots[r[group]] for r in rows]
    else:
        parent, bins, width, mode = _route(rows, field, op, wanted)
    node = _Node(rows, i, masks[i], links, bins, width, mode, uses)
    counts = node.reduce(0)
    if not i:
        node.counts = counts
        return node, labels
    if 0 in counts:
        if parent is None:
            return None
        parent = {k: j for k, j in parent.items() if counts[j]}
        if not parent:
            return None
    node.counts = counts[0] if counts.count(counts[0]) == width else counts
    return node, parent


def _totals(root, terms, constant):
    totals = [constant * n for n in root.counts]
    # Add unit-coefficient streams before grouping. Limit the number of live
    # child vectors and the depth of nested iterators by flushing every eight.
    stream = None
    pending = 0
    for code, coefficient in terms.items():
        values, scale = root.factors(code)
        scale *= coefficient
        if not scale:
            continue
        if root.width == 1:
            totals[0] += scale * (len(root.rows) if values is None else sum(values))
        elif values is None or abs(scale) != 1:
            # Apply a common multiplier once per group instead of once per row.
            totals = list(map(add, totals, root.collect(values, scale)))
        else:
            if stream is None:
                stream = values if scale == 1 else map(neg, values)
            else:
                stream = map(add if scale == 1 else sub, stream, values)
            pending += 1
            if pending == 8:
                for j, v in zip(root.bins, stream):
                    totals[j] += v
                stream = None
                pending = 0
    if stream is not None:
        for j, v in zip(root.bins, stream):
            totals[j] += v
    return totals


def solve(tables, edges, group, expr):
    """Return sorted (root label, matching count, expression sum) triples."""
    if not all(tables):
        return ()
    if all(len(t) == 1 for t in tables):
        # A single possible choice needs neither routing nor summaries.
        for i, (p, a, op, b) in enumerate(edges, 1):
            if not _restrict(tables[i], b, op, {tables[p][0][a]}):
                return ()
        return ((tables[0][0][group], 1, _terms(expr, tables).get(0, 0)),)
    children = [[] for _ in tables]
    masks = [_ROW << (24 * i) for i in range(len(tables))]
    for c in range(len(tables) - 1, 0, -1):
        parent = edges[c - 1][0]
        children[parent].append(c)
        masks[parent] |= masks[c]
    # Try equality before range and complement joins. A rejected parent row
    # need not demand any values from the remaining sibling branches.
    priority = {"==": 0, "!=": 2, "*": 3}
    for siblings in children:
        if len(siblings) > 1:
            siblings.sort(key=lambda c: priority.get(edges[c - 1][2], 1))
    terms = _terms(expr, tables)
    constant = terms.pop(0, 0)
    built = _build(0, tables, edges, group, children, masks, terms)
    if built is None:
        return ()
    root, labels = built
    return tuple(zip(labels, root.counts, _totals(root, terms, constant)))
