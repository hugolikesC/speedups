"""Grouped polynomial sums on a tree of comparisons."""

from bisect import bisect_left, bisect_right
from collections import Counter
from itertools import accumulate, repeat
from operator import add, itemgetter, mul, sub


# At most 48 leaves, so adding packed exponents cannot carry between fields.
_BLOCK = (1 << 24) - 1


def _polynomial(expr):
    if type(expr) is int:
        return {0: expr} if expr else {}
    op, a, b = expr
    if op == "col":
        return {1 << (24 * a + 6 * b): 1}
    left = _polynomial(a)
    if op == "*" and not left:
        return {}
    right = _polynomial(b)
    if op == "*":
        result = {}
        for x, u in left.items():
            for y, v in right.items():
                result[x + y] = result.get(x + y, 0) + u * v
    else:
        result = left
        for y, v in right.items():
            result[y] = result.get(y, 0) + (v if op == "+" else -v)
    return {key: value for key, value in result.items() if value}


def _rank(values):
    return {key: i for i, key in enumerate(dict.fromkeys(values))}


def _comparison(child, parent, op):
    """Return child bucket IDs and the inclusive prefix end for each parent."""
    ckeys = dict.fromkeys(child)
    pkeys = dict.fromkeys(parent)
    descending = op in ("<", "<=")
    if len(pkeys) <= len(ckeys):
        # Sort the requests. Each child activates at the first parent that
        # can accept it. The last bucket is never read by a parent.
        keys = sorted(pkeys)
        n = len(keys)
        ordered = reversed(keys) if descending else keys
        ends = {v: i for i, v in enumerate(ordered)}
        if descending:
            cut = bisect_left if op == "<" else bisect_right
            slots = {v: n - cut(keys, v) for v in ckeys}
        else:
            cut = bisect_right if op == ">" else bisect_left
            slots = {v: cut(keys, v) for v in ckeys}
    else:
        # Sort the children instead. Bucket zero is the empty prefix.
        keys = sorted(ckeys)
        n = len(keys)
        ordered = reversed(keys) if descending else keys
        slots = {v: i for i, v in enumerate(ordered, 1)}
        if descending:
            cut = bisect_right if op == "<" else bisect_left
            ends = {v: n - cut(keys, v) for v in pkeys}
        else:
            cut = bisect_left if op == ">" else bisect_right
            ends = {v: cut(keys, v) for v in pkeys}
    return n + 1, tuple(map(slots.__getitem__, child)), tuple(map(ends.__getitem__, parent))


class _Table:
    def __init__(self, rows, index):
        self.rows = rows
        self.shift = 24 * index
        self.mask = _BLOCK << self.shift
        self.columns = [None] * 4
        self.children = []
        self.cache = {}

    def column(self, k):
        values = self.columns[k]
        if values is None:
            values = self.columns[k] = tuple(map(itemgetter(k), self.rows))
        return values

    def root(self, group):
        keys = self.column(group)
        rank = _rank(keys)
        self.mode = "root"
        self.width = len(rank)
        self.slots = None if self.width == len(keys) else tuple(map(rank.__getitem__, keys))
        return tuple(rank)

    def connect(self, parent, a, op, b):
        parent.children.append(self)
        parent.mask |= self.mask
        self.mode = op
        if op == "*":
            return
        child_keys, parent_keys = self.column(b), parent.column(a)
        if op in ("==", "!="):
            rank = _rank(child_keys)
            missing = len(rank)
            self.width = missing + 1
            self.slots = (None if missing == len(child_keys)
                          else tuple(map(rank.__getitem__, child_keys)))
            picks = tuple(map(rank.get, parent_keys, repeat(missing)))
        else:
            self.width, self.slots, picks = _comparison(child_keys, parent_keys, op)
            self.mode = "prefix"

        # A uniform lookup is a scalar and need not be multiplied per row.
        if picks.count(picks[0]) == len(picks):
            self.pick = itemgetter(picks[0])
        else:
            self.pick = itemgetter(*picks)

    def prepare(self, terms):
        # Only distinct parent projections will ask their children for work.
        self.uses = Counter(t & self.mask for t in terms)
        for child in self.children:
            child.prepare(self.uses)

    def send(self, term):
        key = term & self.mask
        remaining = self.uses[key] - 1
        self.uses[key] = remaining
        if key in self.cache:
            return self.cache[key] if remaining else self.cache.pop(key)
        result = self.compute(key)
        if remaining:
            self.cache[key] = result
        return result

    def compute(self, term):
        scale = 1
        factors = []
        for child in self.children:
            part = child.send(term)
            if type(part) is int:
                scale *= part
                if not scale and not term:
                    # The initial count pass cannot recover any matches.
                    return [0] * self.width if self.mode == "root" else 0
            else:
                factors.append(part)
        if not scale:
            return [0] * self.width if self.mode == "root" else 0

        local = (term >> self.shift) & _BLOCK
        k = 0
        while local:
            power = local & 63
            if power:
                col = self.column(k)
                if power <= 2:
                    factors.append(col)
                    if power == 2:
                        factors.append(col)
                else:
                    factors.append(map(pow, col, repeat(power)))
            k += 1
            local >>= 6

        # Zip products only across columns referring to the same row.
        values = None
        if factors:
            values = factors[0]
            for factor in factors[1:]:
                values = map(mul, values, factor)
        if self.mode == "*":
            return scale * (len(self.rows) if values is None else sum(values))

        if self.slots is None:
            sums = [1] * len(self.rows) if values is None else list(values)
            if self.mode != "root":
                sums.append(0)
        else:
            sums = [0] * self.width
            if values is None:
                for slot in self.slots:
                    sums[slot] += 1
            else:
                for slot, value in zip(self.slots, values):
                    sums[slot] += value

        if self.mode == "prefix":
            sums = list(accumulate(sums))
        elif self.mode == "!=":
            sums = list(map(sub, repeat(sum(sums)), sums))
        if scale != 1:
            sums = list(map(mul, repeat(scale), sums))
        if self.mode == "root":
            return sums
        output = self.pick(sums)
        # Different keys can still return a constant count, as with a
        # complete many-to-one join. Verify every position before folding.
        if type(output) is tuple and (not term or self.uses[term]):
            first = output[0]
            if first == output[-1] and output.count(first) == len(output):
                return first
        return output


def solve(tables, edges, group, expr):
    if not all(tables):
        return ()
    nodes = [_Table(rows, i) for i, rows in enumerate(tables)]
    # The reverse pass completes each subtree mask before attaching it.
    for i in range(len(nodes) - 1, 0, -1):
        parent, a, op, b = edges[i - 1]
        nodes[i].connect(nodes[parent], a, op, b)

    root = nodes[0]
    labels = root.root(group)
    coefficients = _polynomial(expr)
    constant = coefficients.pop(0, 0)
    root.prepare((0, *coefficients))
    counts = root.send(0)
    if not any(counts):
        return ()

    totals = [constant * n for n in counts]
    for term, coefficient in coefficients.items():
        values = root.send(term)
        if coefficient == 1:
            totals = list(map(add, totals, values))
        elif coefficient == -1:
            totals = list(map(sub, totals, values))
        else:
            totals = list(map(add, totals, map(mul, repeat(coefficient), values)))
    return tuple(sorted((k, n, v) for k, n, v in zip(labels, counts, totals) if n))
