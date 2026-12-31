"""Tree aggregation by exact polynomial projection and reusable join plans."""

from bisect import bisect_left, bisect_right
from collections import Counter
from itertools import accumulate, repeat
from operator import add, eq, ge, gt, itemgetter, le, lt, mul, ne, neg, sub


def _polynomial(expr, nodes, aliases):
    # There are at most 48 leaves. Each of the 32 field exponents therefore
    # fits in six bits, and multiplication adds codes without carries.
    if type(expr) is int:
        return {0: expr} if expr else {}
    op, a, b = expr
    if op == "col":
        field = aliases[4 * a + b]
        rows = nodes[field // 4].rows
        if len(rows) == 1:
            value = rows[0][field % 4]
            return {0: value} if value else {}
        return {1 << (6 * field): 1}

    left = _polynomial(a, nodes, aliases)
    if not left and op == "*":
        return {}
    right = _polynomial(b, nodes, aliases)
    if op != "*":
        for key, coeff in right.items():
            value = left.get(key, 0) + (coeff if op == "+" else -coeff)
            if value:
                left[key] = value
            else:
                del left[key]
        return left

    if not right:
        return {}
    if len(left) > len(right):
        left, right = right, left
    if len(left) == 1:
        x, c = next(iter(left.items()))
        return {x + y: c * d for y, d in right.items()}
    out = {}
    for x, c in left.items():
        for y, d in right.items():
            term = x + y
            out[term] = out.get(term, 0) + c * d
    return {key: c for key, c in out.items() if c}


class _Lookup:
    """Parent ranks address either exact-key buckets or ordered prefixes."""

    def __init__(self, ranks, size=0, slots=None, invert=False):
        self.bind(ranks)
        self.size = size
        self.slots = slots
        self.invert = invert

    def bind(self, ranks):
        self.ranks = ranks
        self.gather = itemgetter(*ranks)

    def compact_child(self, counts, positions, take):
        if self.size:
            # Keep the old bucket numbers. Missing buckets sum to zero.
            self.slots = positions if self.slots is None else take(self.slots)
        else:
            # Old cutoff j becomes the number of live rows before j.
            live = list(accumulate(map(bool, counts), initial=0))
            self.bind(self.gather(live))

    def __call__(self, values):
        if not self.size:
            if type(values) is int:
                if values == 1:
                    return self.ranks
                return tuple(map(mul, self.ranks, repeat(values)))
            return self.gather(list(accumulate(values, initial=0)))

        if self.slots is None:
            sums = [values] * self.size if type(values) is int else list(values)
        else:
            sums = [0] * self.size
            it = repeat(values) if type(values) is int else values
            for slot, value in zip(self.slots, it):
                sums[slot] += value
        sums.append(0)
        if self.invert:
            total = sum(sums)
            sums = [total - v for v in sums]
        return self.gather(sums)


def _equality(rows, b, op, probes):
    if op == "==" and len(rows) > 2 * len(probes):
        allowed = set(probes)
        rows = tuple(r for r in rows if r[b] in allowed)
        if not rows:
            return (), None
    # Reserve one extra slot for parent keys missing from the child.
    index = {}
    slots = [index.setdefault(row[b], len(index)) for row in rows]
    size = len(index)
    ranks = tuple(map(index.get, probes, repeat(size)))
    if min(ranks) == size:
        return (() if op == "==" else rows), None
    if size == len(rows):
        slots = None
    return rows, _Lookup(ranks, size, slots, op == "!=")


def _range(rows, b, op, probes):
    # Bisect in ascending order. Reverse the selected row layout for
    # suffix queries so all four comparisons use the same prefix scan.
    getter = itemgetter(b)
    ordered = sorted(rows, key=getter)
    keys = tuple(map(getter, ordered))
    cut = bisect_left if op in (">", "<=") else bisect_right
    ranks = map(cut, repeat(keys), probes)
    if op in ("<", "<="):
        ordered.reverse()
        ranks = map(sub, repeat(len(rows)), ranks)
    ranks = tuple(ranks)
    end = max(ranks)
    if end < len(rows):
        del ordered[end:]
    if min(ranks) == end:
        return ordered, None
    return ordered, _Lookup(ranks)


def _edge(rows, b, op, probes):
    # A uniform parent requests the same subset on every row.
    if probes[0] == probes[-1] and probes.count(probes[0]) == len(probes):
        test = {"==": eq, "!=": ne, "<": lt, "<=": le, ">": gt, ">=": ge}[op]
        p = probes[0]
        return tuple(row for row in rows if test(p, row[b])), None
    if op in ("==", "!="):
        return _equality(rows, b, op, probes)
    return _range(rows, b, op, probes)


class _Node:
    """A scalar denotes a factor common to every owning row."""

    def __init__(self, i, rows, project=None):
        self.rows = rows
        self.project = project
        self.shift = 24 * i
        self.mask = 0xFFFFFF << self.shift
        self.children = []
        self.columns = [None] * 4
        self.count = None
        self.cache = {}
        self.keep = set()

    def column(self, k):
        data = self.columns[k]
        if data is None:
            data = self.columns[k] = tuple(map(itemgetter(k), self.rows))
        return data

    def plan(self, terms):
        for child in self.children:
            # Each distinct parent projection is computed once. Save a
            # child projection only if two different parent terms need it.
            seen = set()
            child.keep.clear()
            # Scalar projections from independent branches are small
            # enough to reuse across all term blocks.
            if child.project is not None:
                child.cache.clear()
            for word in terms:
                part = word & child.mask
                if not part or part in child.cache:
                    continue
                if part in seen:
                    child.keep.add(part)
                seen.add(part)
            child.plan(seen)

    def supported(self):
        # Descendant counts are known before any polynomial projections.
        # Remove only rows that cannot complete a choice in this subtree.
        scale, counts = self.by_row(0)
        if counts is None:
            return scale, None
        counts = tuple(counts)
        dead = counts.count(0)
        if dead == len(counts):
            return 0, None
        if 2 * dead < len(counts):
            return scale, counts
        positions = tuple(i for i, count in enumerate(counts) if count)
        if len(positions) == 1:
            def take(seq):
                return (seq[positions[0]],)
        else:
            take = itemgetter(*positions)
        if self.project is not None:
            self.project.compact_child(counts, positions, take)
        self.rows = take(self.rows)
        self.columns = [take(col) if col is not None else None for col in self.columns]
        for child in self.children:
            if child.project is not None:
                child.project.bind(take(child.project.ranks))
            if type(child.count) is not int:
                child.count = take(child.count)
        return scale, take(counts)

    def message(self, word):
        if not word:
            if self.count is not None:
                return self.count
        elif word in self.cache:
            return self.cache[word]
        scale, values = self.by_row(word) if word else self.supported()
        # Pull common factors past summation. For a varying lookup,
        # multiply on the shorter side of the edge.
        if not scale:
            result = 0
        elif self.project is None:
            result = scale * (len(self.rows) if values is None else sum(values))
        elif values is None:
            result = self.project(scale)
        elif scale == 1:
            result = self.project(values)
        elif len(self.rows) <= len(self.project.ranks):
            result = self.project(map(mul, values, repeat(scale)))
        else:
            result = self.project(values)
            if type(result) is int:
                result *= scale
            else:
                result = tuple(map(mul, result, repeat(scale)))
        if not word:
            self.count = result
        elif self.project is None or word in self.keep:
            self.cache[word] = result
        return result

    def by_row(self, word):
        # Streams stay aligned to physical rows, including duplicates.
        values = None
        scale = 1
        for child in self.children:
            factor = child.message(word & child.mask)
            if type(factor) is int:
                if not factor:
                    return 0, None
                scale *= factor
            else:
                values = factor if values is None else map(mul, values, factor)
        local = (word >> self.shift) & 0xFFFFFF
        while local:
            k = (local.bit_length() - 1) // 6
            degree = local >> (6 * k)
            local &= (1 << (6 * k)) - 1
            column = self.column(k)
            if degree == 1:
                factor = column
            elif degree == 2:
                factor = map(mul, column, column)
            else:
                factor = map(pow, column, repeat(degree))
            values = factor if values is None else map(mul, values, factor)
        return scale, values


def _weighted(root, terms):
    # Bound the lifetime of term-specific vectors. Counts, raw columns
    # and scalar projections persist across blocks.
    offset = 0
    values = None
    keys = tuple(terms)
    for start in range(0, len(keys), 8):
        block = keys[start:start + 8]
        root.plan(block)
        for word in block:
            scale, part = root.by_row(word)
            coefficient = terms[word] * scale
            if part is None:
                offset += coefficient
                continue
            if coefficient == -1:
                values = map(neg, part) if values is None else map(sub, values, part)
                continue
            if coefficient != 1:
                part = map(mul, part, repeat(coefficient))
            values = part if values is None else map(add, values, part)
        if values is not None:
            values = tuple(values)
    if values is None:
        return offset
    return values if not offset else map(add, values, repeat(offset))


def solve(tables, edges, group, expr):
    if not all(tables):
        return ()
    nodes = [_Node(0, tables[0])]
    aliases = list(range(4 * len(tables)))
    for i, (p, a, op, b) in enumerate(edges, 1):
        parent = nodes[p]
        rows, project = tables[i], None
        if op != "*":
            rows, project = _edge(rows, b, op, parent.column(a))
            if not rows:
                return ()
            if op == "==":
                # Every satisfying pair has this same field value.
                aliases[4 * i + b] = aliases[4 * p + a]
        child = _Node(i, rows, project)
        parent.children.append(child)
        nodes.append(child)
    for i in range(len(nodes) - 1, 0, -1):
        nodes[edges[i - 1][0]].mask |= nodes[i].mask

    root = nodes[0]
    scale, counts = root.supported()
    if not scale:
        return ()

    terms = _polynomial(expr, nodes, aliases)
    constant = terms.pop(0, 0)
    totals = _weighted(root, terms)
    labels = root.column(group)
    if counts is None and type(totals) is int:
        amount = totals + constant * scale
        return tuple((k, n * scale, n * amount) for k, n in sorted(Counter(labels).items()))

    if counts is None:
        counts = repeat(1)
    if type(totals) is int:
        totals = repeat(totals)
    groups = {}
    get = groups.get
    for label, n, value in zip(labels, counts, totals):
        if n:
            old_n, old_value = get(label, (0, 0))
            groups[label] = old_n + n, old_value + value
    unit = constant * scale
    return tuple((k, n * scale, s + unit * n) for k, (n, s) in sorted(groups.items()))
