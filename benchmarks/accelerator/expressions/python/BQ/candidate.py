"""Grouped polynomial sums over a forest of comparison joins."""

from bisect import bisect_left, bisect_right
from itertools import accumulate, compress, repeat
from operator import add, eq, ge, gt, itemgetter, le, lt, mul, ne, sub


# There are at most 48 leaves. A six-bit exponent cannot carry into its
# neighbor, so adding two codes multiplies the corresponding monomials.
_BLOCK = (1 << 24) - 1
_COMPARE = {"==": eq, "!=": ne, "<": lt, "<=": le, ">": gt, ">=": ge}


def _terms(expr, tables):
    if type(expr) is int:
        return {0: expr} if expr else {}
    op, a, b = expr
    if op == "col":
        if len(tables[a]) == 1:
            value = tables[a][0][b]
            return {0: value} if value else {}
        return {1 << (24 * a + 6 * b): 1}

    x = _terms(a, tables)
    if not x and op == "*":
        return {}
    y = x if a == b else _terms(b, tables)
    if op == "*":
        result = {}
        for p, u in x.items():
            for q, v in y.items():
                key = p + q
                result[key] = result.get(key, 0) + u * v
    else:
        result = x.copy()
        for key, v in y.items():
            result[key] = result.get(key, 0) + (v if op == "+" else -v)
    return {k: v for k, v in result.items() if v}


def _local(rows, powers):
    """All fields in a local monomial must come from the same physical row."""
    stream = None
    field = 0
    while powers:
        exponent = powers & 63
        if exponent:
            values = map(itemgetter(field), rows)
            if exponent > 1:
                values = map(pow, values, repeat(exponent))
            stream = values if stream is None else map(mul, stream, values)
        field += 1
        powers >>= 6
    return stream


class _Node:
    """Surviving rows, output buckets and the selectors for each child."""

    def __init__(self, i, rows, links, field, op):
        self.rows = rows
        self.links = links
        self.shift = 24 * i
        self.mask = _BLOCK << self.shift
        for child, _ in links:
            self.mask |= child.mask
        self.op = op
        self.ordered = op in ("<", "<=", ">", ">=")
        self.bins = None
        if field is None:
            self.keys = {0: 0}
        elif self.ordered:
            # Store the qualifying side of every comparison as a prefix.
            self.sorted_keys = sorted(set(map(itemgetter(field), rows)))
            keys = self.sorted_keys
            if op in ("<", "<="):
                keys = reversed(keys)
            self.keys = {k: j for j, k in enumerate(keys)}
            if len(self.keys) > 1:
                self.bins = [self.keys[r[field]] for r in rows]
        else:
            self.keys = keys = {}
            bins = [keys.setdefault(r[field], len(keys)) for r in rows]
            if 1 < len(keys) < len(rows):
                self.bins = bins
        self.size = len(self.keys)

    def select(self, parents, field):
        """Translate a parent value to a bucket, or -1 when it has no match."""
        op = self.op
        get = self.keys.get
        if op == "==":
            return [get(r[field], -1) for r in parents]
        if op == "!=":
            if self.size == 1:
                only = next(iter(self.keys))
                return [-1 if r[field] == only else 0 for r in parents]
            # The final slot is the unrestricted total.
            return [get(r[field], self.size) for r in parents]
        keys = self.sorted_keys
        cut = bisect_left if op in (">", "<=") else bisect_right
        if op in (">", ">="):
            return [cut(keys, r[field]) - 1 for r in parents]
        top = self.size - 1
        return [top - cut(keys, r[field]) for r in parents]

    def intern(self, codes):
        # A parent evaluates each distinct signature exactly once. Cache
        # only projections requested by multiple such signatures.
        for child, take in self.links:
            uses = {}
            for code in codes:
                key = code & child.mask
                uses[key] = uses.get(key, 0) + 1
            child.cache = {k: [n, None] for k, n in uses.items() if n > 1}
            child.align = len(take) <= child.size
            child.intern(uses)

    def _at_parent(self, code, take):
        """Return a scalar or iterable in surviving parent row order."""
        slot = self.cache.get(code)
        if slot is None:
            data = self.column(code)
        else:
            remaining, data = slot
            if data is None:
                data = self.column(code)
                # Gather once if doing so does not expand the cached vector.
                if self.align and len(data) > 1:
                    data = list(map(data.__getitem__, take))
                slot[1] = data
            if remaining == 1:
                del self.cache[code]
            else:
                slot[0] -= 1
        if len(data) == 1:
            return data[0]
        if slot is not None and self.align:
            return data
        return map(data.__getitem__, take)

    def _group(self, values):
        if self.size == 1:
            return [len(self.rows) if values is None else sum(values)]
        if self.bins is None:
            # Every surviving parent matches one row in this case.
            if values is None and self.op == "==":
                return [1]
            result = [1] * self.size if values is None else list(values)
        else:
            result = [0] * self.size
            if values is None:
                for j in self.bins:
                    result[j] += 1
            else:
                for j, v in zip(self.bins, values):
                    result[j] += v
        if self.ordered:
            return list(accumulate(result))
        if self.op == "!=":
            total = sum(result)
            return [total - x for x in result] + [total]
        return result

    def column(self, code):
        powers = (code >> self.shift) & _BLOCK
        values = _local(self.rows, powers) if powers else None
        scale = 1
        for child, take in self.links:
            branch = child._at_parent(code & child.mask, take)
            if type(branch) is int:
                scale *= branch
            else:
                values = branch if values is None else map(mul, values, branch)
        if scale == 0:
            return [0] * self.size if self.op == "root" else [0]
        result = self._group(values)
        if scale != 1:
            result = [scale * x for x in result]
        return result


def _build(tables, children, i, field, op, rows=None):
    if rows is None:
        rows = tables[i]
    links = []
    for c, a, relation, b in children[i]:
        # With just one parent left, filter directly. No child index is needed.
        if len(rows) == 1:
            test, bound = _COMPARE[relation], rows[0][a]
            subset = tuple(r for r in tables[c] if test(bound, r[b]))
            if not subset:
                return None
            child = _build(tables, children, c, None, "*", subset)
            if child is None:
                return None
            links.append((child, (0,)))
            continue
        child = _build(tables, children, c, b, relation)
        if child is None:
            return None
        take = child.select(rows, a)
        # From here on both sides of the join use integer offsets.
        del child.keys
        if child.ordered:
            del child.sorted_keys
        if -1 in take:
            live = [j >= 0 for j in take]
            rows = tuple(compress(rows, live))
            if not rows:
                return None
            links = [(node, list(compress(ids, live))) for node, ids in links]
            take = list(compress(take, live))
        links.append((child, take))
    return _Node(i, rows, links, field, op)


def solve(tables, edges, group, expr):
    if not all(tables):
        return ()
    children = [[] for _ in tables]
    separate = []
    for c, (p, a, op, b) in enumerate(edges, 1):
        if op == "*":
            separate.append(c)
        else:
            children[p].append((c, a, op, b))

    terms = _terms(expr, tables)
    multiplicity = 1
    # Independent components contribute scalar sums. Combine terms again
    # after removing their columns to reduce all subsequent projections.
    for i in separate:
        part = _build(tables, children, i, None, "*")
        if part is None:
            return ()
        codes = {0}
        codes.update(k & part.mask for k in terms)
        part.intern(codes)
        sums = {k: part.column(k)[0] for k in codes}
        multiplicity *= sums[0]
        remaining = {}
        for key, coeff in terms.items():
            local = key & part.mask
            rest = key ^ local
            remaining[rest] = remaining.get(rest, 0) + coeff * sums[local]
        terms = {k: v for k, v in remaining.items() if v}
        del part

    root = _build(tables, children, 0, group, "root")
    if root is None:
        return ()
    constant = terms.pop(0, 0)
    root.intern((0, *terms))
    counts = root.column(0)
    totals = [constant * c for c in counts] if constant or not terms else None
    for code, coeff in terms.items():
        values = root.column(code)
        if totals is None:
            totals = values if coeff == 1 else [coeff * v for v in values]
        elif coeff == 1:
            totals = list(map(add, totals, values))
        elif coeff == -1:
            totals = list(map(sub, totals, values))
        else:
            totals = [a + coeff * b for a, b in zip(totals, values)]
    return tuple(
        (label, counts[j] * multiplicity, totals[j])
        for label, j in sorted(root.keys.items())
    )
