"""Factor grouped integer expressions over a tree of row comparisons."""

from bisect import bisect_left, bisect_right
from collections import Counter
from itertools import accumulate, repeat
from operator import itemgetter, mul


# At most 48 leaves per term. Six bits per exponent make multiplication
# an addition of keys, with one 24-bit block for each table.
def _expand(node):
    if type(node) is int:
        return {0: node} if node else {}
    op, a, b = node
    if op == "col":
        return {1 << (24 * a + 6 * b): 1}
    left = _expand(a)
    right = _expand(b)
    if op == "*":
        terms = {}
        for i, x in left.items():
            for j, y in right.items():
                terms[i + j] = terms.get(i + j, 0) + x * y
        return {k: v for k, v in terms.items() if v}
    sign = 1 if op == "+" else -1
    for k, value in right.items():
        left[k] = left.get(k, 0) + sign * value
        if not left[k]:
            del left[k]
    return left


class _Axis:
    """Index a column once, including when several siblings use it."""

    def __init__(self, rows, field):
        self.values = tuple(map(itemgetter(field), rows))
        self.keys = set(self.values)
        self.ordered = None

    def ranked(self):
        if self.ordered is None:
            keys = sorted(self.keys)
            ids = {x: i for i, x in enumerate(keys)}
            self.ordered = keys, self.lookup(ids)
        return self.ordered

    def lookup(self, ids):
        return tuple(map(ids.__getitem__, self.values))


class _Bins:
    """Group rows by slot, then retrieve an aggregate for each parent."""

    def __init__(self, size, slots, take=None, mode="equal"):
        self.size = size
        self.slots = slots
        self.take = take
        self.mode = mode

    def collect(self, values, scale):
        if self.take is None and self.size == 1:
            return [scale * (len(self.slots) if values is None else sum(values))]
        if self.slots is None:
            # One row per child key. Its input position is its bin.
            missing = self.size - 1
            if values is None:
                if self.mode == "equal" and type(self.take) is tuple and missing not in self.take:
                    return scale
                sums = [1] * missing
            else:
                sums = list(values)
            sums.append(0)
        elif values is None:
            sums = [0] * self.size
            for slot in self.slots:
                sums[slot] += 1
        else:
            sums = [0] * self.size
            for slot, value in zip(self.slots, values):
                sums[slot] += value
        if self.mode == "prefix":
            sums = list(accumulate(sums, initial=0))
        elif self.mode == "exclude":
            total = sum(sums)
            sums = [total - v for v in sums]
        if scale != 1:
            sums = [v * scale for v in sums]
        if self.take is None:  # Root group labels are already in sorted order.
            return sums
        if type(self.take) is int:
            return sums[self.take]
        return [sums[i] for i in self.take]


def _common(mapping):
    values = iter(mapping.values())
    first = next(values)
    return first if all(x == first for x in values) else None


def _edge(parent, child, op):
    """None means all pairs qualify. False means no pair qualifies."""
    if op in ("==", "!="):
        if parent.keys.isdisjoint(child.keys):
            return None if op == "!=" else False
        if len(parent.keys) == len(child.keys) == 1:
            return None if op == "==" else False
        # The last slot represents a parent key absent from the child.
        unique = len(child.values) == len(child.keys)
        keys = child.values if unique else child.keys
        ids = {x: i for i, x in enumerate(keys)}
        missing = len(ids)
        if len(parent.keys) == 1:
            take = ids.get(parent.values[0], missing)
        else:
            take = tuple(ids.get(x, missing) for x in parent.values)
        mode = "equal" if op == "==" else "exclude"
        slots = None if unique else child.lookup(ids)
        return _Bins(missing + 1, slots, take, mode)

    # Reverse both ranks for a suffix. In either direction, the query then
    # asks for a prefix of bins and each boundary is found only once.
    reverse = op.startswith("<")
    if len(parent.keys) <= len(child.keys):
        # A child contributes from the first qualifying parent rank onward.
        cuts, ranks = parent.ranked()
        m = len(cuts)
        search = bisect_right if op in (">", "<=") else bisect_left
        bins = {y: search(cuts, y) for y in child.keys}
        if reverse:
            bins = {y: m - v for y, v in bins.items()}
        common = _common(bins)
        if common in (0, m):
            return None if common == 0 else False
        take = tuple(m - i for i in ranks) if reverse else tuple(i + 1 for i in ranks)
        # Slot m holds children that never qualify and is never read.
        return _Bins(m + 1, child.lookup(bins), take[0] if m == 1 else take, "prefix")

    # Fewer child keys. The cut now counts qualifying child ranks.
    cuts, slots = child.ranked()
    m = len(cuts)
    search = bisect_right if op in (">=", "<") else bisect_left
    limits = {x: search(cuts, x) for x in parent.keys}
    if reverse:
        limits = {x: m - v for x, v in limits.items()}
    common = _common(limits)
    if common in (0, m):
        return None if common == m else False
    if reverse:
        slots = tuple(m - 1 - i for i in slots)
    take = common if common is not None else parent.lookup(limits)
    return _Bins(m, slots, take, "prefix")


class _Source:
    def __init__(self, rows, i):
        self.rows = rows
        self.shift = i * 24
        self.mask = ((1 << 24) - 1) << self.shift
        self.children = []
        self.bins = None  # Unconditional child, so one scalar suffices.
        self.cache = {}

    def plan(self, codes):
        # Retain at most four repeated columns per child. Uncached columns
        # may be recomputed, but never change the result.
        for child in self.children:
            freq = Counter(code & child.mask for code in codes)
            child.cache = {k: None for k, n in freq.most_common(4) if n > 1}
            child.plan(freq)

    def column(self, code):
        known = self.cache.get(code)
        if known is not None:
            return known
        result = self.reduce(code)
        if code in self.cache:
            self.cache[code] = result
        return result

    def reduce(self, code):
        # Every stream follows physical row order, so dependent fields stay
        # together until all the row's factors have been multiplied.
        scale = 1
        values = None
        for child in self.children:
            column = child.column(code & child.mask)
            if type(column) is int:
                if not column:
                    if self.bins is not None and self.bins.take is None:
                        return [0] * self.bins.size
                    return 0
                scale *= column
            else:
                values = column if values is None else map(mul, values, column)

        local = (code >> self.shift) & ((1 << 24) - 1)
        while local:
            k = ((local & -local).bit_length() - 1) // 6
            power = (local >> (6 * k)) & 63
            column = map(itemgetter(k), self.rows)
            if power > 1:
                column = map(pow, column, repeat(power))
            values = column if values is None else map(mul, values, column)
            local ^= power << (6 * k)

        if self.bins is None:
            return scale * (len(self.rows) if values is None else sum(values))
        return self.bins.collect(values, scale)


def _plan(tables, edges, group):
    axes = {}

    def axis(i, k):
        key = (i, k)
        if key not in axes:
            axes[key] = _Axis(tables[i], k)
        return axes[key]

    sources = [_Source(t, i) for i, t in enumerate(tables)]
    for i in range(len(tables) - 1, 0, -1):
        p, a, op, b = edges[i - 1]
        child = sources[i]
        sources[p].children.append(child)
        sources[p].mask |= child.mask
        if op != "*":
            child.bins = _edge(axis(p, a), axis(i, b), op)
            if child.bins is False:
                return None, None
    labels, slots = axis(0, group).ranked()
    sources[0].bins = _Bins(len(labels), slots)
    return sources[0], labels


def solve(tables, edges, group, expr):
    if not all(tables):
        return ()
    terms = _expand(expr)
    constant = terms.pop(0, 0)
    root, labels = _plan(tables, edges, group)
    if root is None:
        return ()
    root.plan((0, *terms))
    counts = root.reduce(0)
    if not any(counts):
        return ()
    totals = [constant * n for n in counts]
    for key, coefficient in terms.items():
        values = root.reduce(key)
        for i, v in enumerate(values):
            totals[i] += coefficient * v
    return tuple((label, n, total) for label, n, total in zip(labels, counts, totals) if n)
