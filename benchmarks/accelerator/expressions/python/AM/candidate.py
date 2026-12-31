"""Exact grouped sums over a tree of row choices."""

from bisect import bisect_left, bisect_right
from collections import Counter
from itertools import accumulate, compress, repeat
from operator import add, eq, ge, gt, itemgetter, le, lt, mul, ne, sub


def _polynomial(expr, tables, edges):
    # Six bits per field suffice for all 48 possible leaves. Adding codes
    # multiplies monomials without a carry into the adjacent exponent.
    if type(expr) is int:
        return {0: expr}
    op, a, b = expr
    if op == "col":
        while True:
            if len(tables[a]) == 1:
                return {0: tables[a][0][b]}
            if not a:
                break
            parent, column, test, key = edges[a - 1]
            if test != "==" or key != b:
                break
            a, b = parent, column
        return {1 << (24 * a + 6 * b): 1}

    left = _polynomial(a, tables, edges)
    right = _polynomial(b, tables, edges)
    if op == "*":
        result = {}
        for x, vx in left.items():
            for y, vy in right.items():
                code = x + y
                result[code] = result.get(code, 0) + vx * vy
        return result
    for key, value in right.items():
        left[key] = left.get(key, 0) + (value if op == "+" else -value)
    return left


def _ordered(rows, column, op, targets, count_only):
    # The parent is the left operand. A lower bound on the child selects
    # a suffix, made into a prefix by reversing whole rows before recursion.
    field = itemgetter(column)
    if count_only:
        keys = sorted(map(field, rows))
    else:
        ordered = sorted(rows, key=field)
        keys = tuple(map(field, ordered))
    seek = bisect_right if op in (">=", "<") else bisect_left
    if len(targets) >= 64 and len(set(targets[:64])) <= 32:
        cuts = {x: seek(keys, x) for x in dict.fromkeys(targets)}
        ranks = tuple(map(cuts.__getitem__, targets))
    else:
        ranks = tuple(map(seek, repeat(keys), targets))
    if op in ("<", "<="):
        ranks = tuple(map(sub, repeat(len(rows)), ranks))
        if not count_only:
            ordered.reverse()
    if count_only:
        return (rows if any(ranks) else ()), ranks
    # Rows outside every parent's prefix cannot participate.
    del ordered[max(ranks):]
    return ordered, ranks


def _scale(values, factor):
    if factor == 1:
        return values
    if not factor:
        return 0
    if type(values) is int:
        return factor * values
    return map(mul, repeat(factor), values)


def _vector(values, n):
    return repeat(values, n) if type(values) is int else values


class _Source:
    def __init__(self, rows, index):
        self.rows = rows
        self.shift = 24 * index
        self.mask = 0xFFFFFF << self.shift
        self.children = []
        self.columns = {}
        self.uses = None

    def column(self, index):
        if index not in self.columns:
            self.columns[index] = tuple(map(itemgetter(index), self.rows))
        return self.columns[index]

    def connect(self, parent, a, op, b, count_only):
        parent.children.append(self)
        self.op = op
        if op == "*":
            return
        targets = parent.column(a)
        first = targets[0]
        if first == targets[-1] and targets.count(first) == len(targets):
            # A single threshold turns the join into an ordinary filter.
            test = {"==": eq, "!=": ne, ">=": ge, ">": gt, "<=": le, "<": lt}[op]
            matches = map(test, repeat(first), map(itemgetter(b), self.rows))
            self.rows = tuple(compress(self.rows, matches))
            self.op = "*"
        elif op in ("==", "!="):
            self.keys = self.column(b)
            self.targets = targets
        else:
            self.rows, self.ranks = _ordered(self.rows, b, op, targets, count_only)
            if self.rows and self.ranks[0] == len(self.rows) and min(self.ranks) == len(self.rows):
                # Every remaining child row qualifies for every parent.
                self.op = "*"

    def plan(self, codes):
        # Descendants only see distinct projections of a parent's requests.
        if len(codes) < 2:
            return
        if len(codes) == 2:
            # One monomial and the count agree exactly outside its support.
            _, term = codes
            if not term & self.mask:
                self.uses = {0: 2}
                self.cache = {}
                return
        else:
            uses = Counter(code & self.mask for code in codes)
            if len(uses) != len(codes):
                self.uses = uses
                self.cache = {}
            codes = uses
        for child in self.children:
            child.plan(codes)

    def weights(self, code):
        # An integer denotes a constant vector. Keep independent factors
        # together so their product scales a varying stream only once.
        scale = 1
        values = None
        for child in self.children:
            term = child.message(code & child.mask)
            if type(term) is int:
                scale *= term
            else:
                values = term if values is None else map(mul, values, term)
        local = (code >> self.shift) & 0xFFFFFF
        while local:
            field = ((local & -local).bit_length() - 1) // 6
            exponent = (local >> (6 * field)) & 63
            local -= exponent << (6 * field)
            term = self.columns.get(field)
            if term is None:
                term = map(itemgetter(field), self.rows)
            if exponent != 1:
                term = map(pow, term, repeat(exponent))
            values = term if values is None else map(mul, values, term)
        return scale if values is None else _scale(values, scale)

    def summarize(self, code):
        values = self.weights(code)
        if self.op == "*":
            return values * len(self.rows) if type(values) is int else sum(values)

        if self.op not in ("==", "!="):
            if type(values) is int:
                return _scale(self.ranks, values)
            prefix = list(accumulate(values, initial=0))
            return map(prefix.__getitem__, self.ranks)

        if type(values) is int:
            sums = Counter(self.keys)
            factor = values
        else:
            sums = {}
            get = sums.get
            for key, value in zip(self.keys, values):
                sums[key] = get(key, 0) + value
            factor = 1
        matches = map(sums.get, self.targets, repeat(0))
        if self.op == "!=":
            matches = map(sub, repeat(sum(sums.values())), matches)
        return _scale(matches, factor)

    def message(self, code):
        if self.uses is None:
            return self.summarize(code)
        remaining = self.uses[code] - 1
        self.uses[code] = remaining
        if code in self.cache:
            return self.cache[code] if remaining else self.cache.pop(code)
        values = self.summarize(code)
        if remaining:
            if type(values) is not int:
                values = tuple(values)
            self.cache[code] = values
        return values


def solve(tables, edges, group, expr):
    if not all(tables):
        return ()
    terms = _polynomial(expr, tables, edges)
    offset = terms.pop(0, 0)
    terms = {k: v for k, v in terms.items() if v}
    nodes = [_Source(rows, i) for i, rows in enumerate(tables)]
    parents = {edge[0] for edge in edges}
    fields = 0
    for code in terms:
        fields |= code
    for i, (p, a, op, b) in enumerate(edges, 1):
        counts_only = i not in parents and not fields & nodes[i].mask
        nodes[i].connect(nodes[p], a, op, b, counts_only)
        if not nodes[i].rows:
            return ()
    for i in range(len(nodes) - 1, 0, -1):
        nodes[edges[i - 1][0]].mask |= nodes[i].mask

    root = nodes[0]
    if terms:
        codes = (0, *terms)
        for child in root.children:
            child.plan(codes)
    n = len(root.rows)
    counts = root.weights(0)
    labels = root.column(group)

    # Add independent contributions once, without broadcasting each to n rows.
    scores = None
    scalar = 0
    for code, coefficient in terms.items():
        part = _scale(root.weights(code), coefficient)
        if type(part) is int:
            scalar += part
        elif scores is None:
            scores = part
        else:
            scores = list(map(add, scores, part))

    if scores is None and type(counts) is int:
        if not counts:
            return ()
        total = scalar + offset * counts
        return tuple((k, c * counts, c * total)
                     for k, c in sorted(Counter(labels).items()))
    if scores is None and not scalar:
        grouped = {}
        for key, count in zip(labels, counts):
            if count:
                grouped[key] = grouped.get(key, 0) + count
        return tuple((k, c, c * offset) for k, c in sorted(grouped.items()))

    if scores is None:
        scores = repeat(scalar, n)
    elif scalar:
        scores = map(add, scores, repeat(scalar))
    grouped = {}
    get = grouped.get
    for label, count, total in zip(labels, _vector(counts, n), scores):
        if count:
            c, s = get(label, (0, 0))
            grouped[label] = c + count, s + total
    return tuple((k, c, s + offset * c) for k, (c, s) in sorted(grouped.items()))
