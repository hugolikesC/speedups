"""Scalar tree sums with independent component elimination and lazy projections."""

from bisect import bisect_left, bisect_right
from collections import Counter
from itertools import accumulate, repeat
from math import prod
from operator import eq, ge, gt, itemgetter, le, lt, mul, ne, sub


_TEST = {"==": eq, "!=": ne, "<": lt, "<=": le, ">": gt, ">=": ge}
_LOCAL = (1 << 24) - 1


def _expand(expr, aliases, fixed):
    # At most 48 column leaves fit in 95 nodes. Six bits per exponent
    # let integer addition multiply products without carrying across fields.
    if type(expr) is int:
        return {0: expr} if expr else {}
    op, a, b = expr
    if op == "col":
        field = aliases[4 * a + b]
        if field in fixed:
            value = fixed[field]
            return {0: value} if value else {}
        return {1 << (6 * field): 1}
    if op == "-" and a == b:
        return {}
    if op == "*" and b == 0:
        return {}

    left = _expand(a, aliases, fixed)
    if op == "*" and not left:
        return {}
    right = _expand(b, aliases, fixed)
    if op != "*":
        for word, value in right.items():
            v = left.get(word, 0) + (value if op == "+" else -value)
            if v:
                left[word] = v
            else:
                del left[word]
        return left

    if not right:
        return {}
    if len(left) > len(right):
        left, right = right, left
    if len(left) == 1:
        word, value = next(iter(left.items()))
        return {word + other: value * weight for other, weight in right.items()}
    result = {}
    for x, c in left.items():
        for y, d in right.items():
            key = x + y
            result[key] = result.get(key, 0) + c * d
    return {word: c for word, c in result.items() if c}


def _grouped(slots, size, ranks, mode):
    # Slot size is reserved for a missing key or a row beyond every cutoff.
    take = itemgetter(*ranks)

    def gather(values):
        if slots is None:
            sums = [1] * size if values is None else list(values)
            sums.append(0)
        else:
            sums = [0] * (size + 1)
            if values is None:
                for slot in slots:
                    sums[slot] += 1
            else:
                for slot, v in zip(slots, values):
                    sums[slot] += v
        if mode == "!=":
            total = sum(sums)
            sums = [total - v for v in sums]
        elif mode == "prefix":
            sums = list(accumulate(sums))
        return take(sums)

    return gather


def _hash_edge(rows, b, exclude, probes, single):
    if not exclude and len(rows) > 2 * len(probes):
        allowed = set(probes)
        rows = tuple(row for row in rows if row[b] in allowed)
        if not rows:
            return (), None

    if single:
        # One projection needs no slot map or rank vector. Stream the lookups.
        def stream(values):
            if values is None:
                sums = Counter(map(itemgetter(b), rows))
            else:
                sums = {}
                get = sums.get
                for row, v in zip(rows, values):
                    key = row[b]
                    sums[key] = get(key, 0) + v
                if not any(sums.values()):
                    return None
            matches = map(sums.get, probes, repeat(0))
            if exclude:
                return map(sub, repeat(sum(sums.values())), matches)
            return matches

        return rows, stream

    index = {}
    slots = [index.setdefault(row[b], len(index)) for row in rows]
    missing = len(index)
    ranks = tuple(map(index.get, probes, repeat(missing)))
    if min(ranks) == missing:
        return (rows if exclude else ()), None
    if missing == len(rows):
        slots = None
    return rows, _grouped(slots, missing, ranks, "!=" if exclude else "==")


def _thresholds(rows, b, op, probes, domain):
    # Few parent thresholds and many child rows. Each child enters the
    # running sum at the first qualifying parent in increasing or decreasing order.
    keys = sorted(domain)
    size = len(keys)
    cut = bisect_right if op in (">", "<=") else bisect_left
    positions = map(cut, repeat(keys), map(itemgetter(b), rows))
    if op in ("<", "<="):
        slots = tuple(map(sub, repeat(size), positions))
        keys.reverse()
    else:
        slots = tuple(positions)
    if max(slots) == 0:
        return rows, None
    if min(slots) == size:
        return (), None
    index = {value: i for i, value in enumerate(keys)}
    ranks = tuple(map(index.__getitem__, probes))
    return rows, _grouped(slots, size, ranks, "prefix")


def _edge(rows, b, op, probes, single):
    first = probes[0]
    if first == probes[-1] and probes.count(first) == len(probes):
        test = _TEST[op]
        return tuple(row for row in rows if test(first, row[b])), None
    if op == "==" or op == "!=":
        return _hash_edge(rows, b, op == "!=", probes, single)

    domain = None
    if len(rows) >= 8 * len(probes) or (len(probes) >= 128 and len(set(probes[:32])) <= 12):
        domain = set(probes)
        if len(rows) >= 8 * len(domain):
            return _thresholds(rows, b, op, probes, domain)
    getter = itemgetter(b)
    ordered = sorted(rows, key=getter)
    keys = tuple(map(getter, ordered))
    cut = bisect_left if op in (">", "<=") else bisect_right
    if domain is not None:
        unique = {x: cut(keys, x) for x in domain}
        ranks = map(unique.__getitem__, probes)
    else:
        ranks = map(cut, repeat(keys), probes)
    if op in ("<", "<="):
        ordered.reverse()
        ranks = map(sub, repeat(len(rows)), ranks)
    ranks = tuple(ranks)
    end = max(ranks)
    del ordered[end:]
    if min(ranks) == end:
        return ordered, None
    take = itemgetter(*ranks)

    def prefix(values):
        return ranks if values is None else take(list(accumulate(values, initial=0)))

    return ordered, prefix


class _Node:
    __slots__ = ("rows", "shift", "mask", "work", "children", "columns", "lift", "cache", "reuse")

    def __init__(self, i, rows):
        self.rows = rows
        self.shift = 24 * i
        self.mask = _LOCAL << self.shift
        self.work = len(rows)
        self.children = []
        self.columns = [None] * 4
        self.lift = self.cache = None
        self.reuse = 0

    def column(self, k):
        col = self.columns[k]
        if col is None:
            col = self.columns[k] = tuple(map(itemgetter(k), self.rows))
        return col

    def prepare(self, words):
        # Record only fields that participate in two or more projections.
        if len(words) > 1:
            seen = 0
            for word in words:
                local = (word >> self.shift) & _LOCAL
                while local:
                    k = (local.bit_length() - 1) // 6
                    bit = 1 << k
                    self.reuse |= seen & bit
                    seen |= bit
                    local &= (1 << (6 * k)) - 1

        for a, op, b, child in self.children:
            if len(words) == 1:
                parts = (words[0] & child.mask,)
            else:
                freq = {}
                for word in words:
                    key = word & child.mask
                    freq[key] = freq.get(key, 0) + 1
                parts = tuple(freq)
            child.rows, child.lift = _edge(child.rows, b, op, self.column(a), len(parts) == 1)
            if not child.rows:
                return False
            if len(parts) < len(words):
                shared = [key for key, count in freq.items() if count > 1]
                if child.lift is not None and len(shared) > 4:
                    shared = sorted(shared, key=freq.get, reverse=True)[:4]
                child.cache = dict.fromkeys(shared)
            if (child.children or len(parts) > 1) and not child.prepare(parts):
                return False
        return True

    def message(self, word):
        # A message is a common scalar times an optional aligned vector.
        # None in the vector position means the constant vector of ones.
        save = self.cache is not None and word in self.cache
        if save:
            old = self.cache[word]
            if old is not None:
                return old

        scalar = 1
        values = None
        for _, _, _, child in self.children:
            factor, stream = child.message(word & child.mask)
            if not factor:
                if save:
                    self.cache[word] = (0, None)
                return 0, None
            scalar *= factor
            if stream is not None:
                values = stream if values is None else map(mul, values, stream)

        local = (word >> self.shift) & _LOCAL
        while local:
            k = (local.bit_length() - 1) // 6
            degree = local >> (6 * k)
            local &= (1 << (6 * k)) - 1
            column = self.columns[k]
            if column is None:
                if degree == 2 or self.reuse & (1 << k):
                    column = self.column(k)
                else:
                    column = map(itemgetter(k), self.rows)
            if degree == 2:
                column = map(mul, column, column)
            elif degree > 2:
                column = map(pow, column, repeat(degree))
            values = column if values is None else map(mul, values, column)

        if self.lift is None:
            scalar *= len(self.rows) if values is None else sum(values)
            values = None
        else:
            values = self.lift(values)
            if values is None:
                scalar = 0
            elif save:
                values = tuple(values)
                if not any(values):
                    scalar, values = 0, None

        if save:
            self.cache[word] = (scalar, values)
        return scalar, values


def solve(tables, edges, expr):
    if not all(tables) or expr == 0:
        return 0
    if (type(expr) is int or expr[0] == "col") and all(edge[2] == "*" for edge in edges):
        volume = prod(map(len, tables))
        if type(expr) is int:
            return expr * volume
        rows = tables[expr[1]]
        return (volume // len(rows)) * sum(map(itemgetter(expr[2]), rows))

    # Equal join columns agree on all matches. A singleton fixes its whole class.
    aliases = list(range(4 * len(tables)))
    for child, (p, a, op, b) in enumerate(edges, 1):
        if op == "==":
            aliases[4 * child + b] = aliases[4 * p + a]
    fixed = {}
    for i, rows in enumerate(tables):
        if len(rows) == 1:
            for k, value in enumerate(rows[0]):
                if fixed.setdefault(aliases[4 * i + k], value) != value:
                    return 0
    terms = _expand(expr, aliases, fixed)
    if not terms:
        return 0

    # A free edge cuts the tree into independent components. Process small
    # components first so their scalar moments can cancel remaining terms.
    nodes = [_Node(i, rows) for i, rows in enumerate(tables)]
    roots = [nodes[0]]
    for i in range(len(edges), 0, -1):
        p, a, op, b = edges[i - 1]
        child = nodes[i]
        if op == "*":
            roots.append(child)
        else:
            parent = nodes[p]
            parent.children.append((a, op, b, child))
            parent.mask |= child.mask
            parent.work += child.work

    if len(roots) > 1:
        roots.sort(key=lambda node: node.work, reverse=True)
    del nodes
    common = 1
    while len(roots) > 1:
        root = roots.pop()
        if len(terms) == 1:
            part = next(iter(terms)) & root.mask
            if root.children and not root.prepare((part,)):
                return 0
            common *= root.message(part)[0]
            if not common:
                return 0
            continue
        projected = dict.fromkeys(word & root.mask for word in terms)
        if not root.prepare(tuple(projected)):
            return 0
        if len(projected) == 1:
            # Only the masks of the remaining components will be read.
            common *= root.message(next(iter(projected)))[0]
            if not common:
                return 0
            continue
        for part in projected:
            projected[part] = root.message(part)[0]
        remaining = {}
        for word, coeff in terms.items():
            part = word & root.mask
            rest = word ^ part
            remaining[rest] = remaining.get(rest, 0) + coeff * projected[part]
        terms = {word: c for word, c in remaining.items() if c}
        if not terms:
            return 0

    root = roots[0]
    if (root.children or len(terms) > 1) and not root.prepare(tuple(terms)):
        return 0
    return common * sum(c * root.message(word)[0] for word, c in terms.items())
