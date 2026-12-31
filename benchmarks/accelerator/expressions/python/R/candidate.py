"""Grouped polynomial totals on a tree of comparisons."""

from bisect import bisect_left, bisect_right
from itertools import accumulate, compress, repeat
from operator import eq, ge, gt, itemgetter, le, lt, mul, ne


# Up to 48 factors. Four six-bit exponent fields occupy 24 bits per table.
_MASK = (1 << 24) - 1


def _constant(xs):
    return xs[0] == xs[-1] == xs[len(xs) // 2] and xs.count(xs[0]) == len(xs)


def _expand(expr, nodes):
    if type(expr) is int:
        return {0: expr} if expr else {}
    op, a, b = expr
    if op == "col":
        values = nodes[a].column(b)
        if type(values) is int:
            return {0: values} if values else {}
        return {1 << (24 * a + 6 * b): 1}

    left = _expand(a, nodes)
    if not left and op == "*":
        return {}
    right = _expand(b, nodes)
    if op == "*":
        if not right:
            return {}
        if len(left) > len(right):
            left, right = right, left
        if len(left) == 1:
            key, value = next(iter(left.items()))
            return {key + j: value * y for j, y in right.items()}
        terms = {}
        for i, x in left.items():
            for j, y in right.items():
                k = i + j
                terms[k] = terms.get(k, 0) + x * y
    else:
        terms = left
        sign = 1 if op == "+" else -1
        for i, v in right.items():
            terms[i] = terms.get(i, 0) + sign * v
    return {i: v for i, v in terms.items() if v}


def _ordered(node, parent_node, children, parents, op):
    """Assign one write slot per child and one inclusive prefix per parent."""
    child = dict.fromkeys(children)
    parent = dict.fromkeys(parents)
    ascending = op[0] == ">"
    if ascending:
        first, last = child, parent
    else:
        first, last = parent, child
    test = lt if len(op) == 1 else le
    if test(max(first), min(last)):
        return True
    if not test(min(first), max(last)):
        return False

    # With child keys sorted, write ranks start at 1, reserving prefix 0
    # for no matches. With parent keys sorted, reads start at 0. Each
    # child writes to the first accepting parent rank, or past the end.
    child_small = len(child) <= len(parent)
    small, large = (child, parent) if child_small else (parent, child)
    ordered = sorted(small)
    size = len(ordered)
    for rank, k in enumerate(ordered if ascending else reversed(ordered), int(child_small)):
        small[k] = rank
    # At a tie a strict test reads before the write. Swapping which side
    # supplies ranks or reversing the order swaps the bisection boundary.
    cut = bisect_left if (op in (">", "<=")) == child_small else bisect_right
    if ascending:
        for k in large:
            large[k] = cut(ordered, k)
    else:
        for k in large:
            large[k] = size - cut(ordered, k)
    write = tuple(map(child.__getitem__, children))
    read = tuple(map(parent.__getitem__, parents))
    if child_small:
        read = parent_node.prune(read, 0)
    else:
        write = node.prune(write, size)
    node.write, node.read = write, read
    node.size = size + 1
    node.mode = "prefix"
    return bool(write and read)


def _link(node, parent, a, op, b):
    if op == "*":
        return True
    children, parents = node.column(b), parent.column(a)
    fixed_child, fixed_parent = type(children) is int, type(parents) is int
    if fixed_child or fixed_parent:
        compare = {"==": eq, "!=": ne, "<": lt, "<=": le, ">": gt, ">=": ge}[op]
        if fixed_child and fixed_parent:
            return compare(parents, children)
        # Only one side varies. Filter it once, then cut this edge.
        if fixed_child:
            return parent.restrict(tuple(map(compare, parents, repeat(children))))
        return node.restrict(tuple(map(compare, repeat(parents), children)))
    if op not in ("==", "!="):
        return _ordered(node, parent, children, parents, op)

    # Slot zero holds the unmatched keys on just one side. For != the
    # unmatched child mass contributes to every parent through the total.
    child_small = len(children) <= len(parents)
    small, large = (children, parents) if child_small else (parents, children)
    ranks = {key: i for i, key in enumerate(dict.fromkeys(small), 1)}
    other = tuple(map(ranks.get, large, repeat(0)))
    if not any(other):
        return op == "!="
    if op == "==":
        other = (parent if child_small else node).prune(other, 0)
    own = tuple(map(ranks.__getitem__, small))
    node.write, node.read = (own, other) if child_small else (other, own)
    node.size = len(ranks) + 1
    node.mode = op
    return True


class _Node:
    def __init__(self, i, rows):
        self.rows = rows
        self.shift = 24 * i
        self.mask = _MASK << self.shift
        self.columns = [None] * 4
        self.children = []
        self.write = self.read = None
        self.size = 0
        self.mode = None
        self.keep = ()
        self.cache = {}

    def column(self, j):
        xs = self.columns[j]
        if xs is None:
            xs = tuple(map(itemgetter(j), self.rows))
            if _constant(xs):
                xs = xs[0]
            self.columns[j] = xs
        return xs

    def restrict(self, ok):
        # Edges are planned bottom up. No outgoing slots or polynomial
        # exist yet. Keep earlier children's selectors aligned with rows.
        if not any(ok):
            return False
        if not all(ok):
            self.rows = tuple(compress(self.rows, ok))
            self.columns = [None] * 4
            for child in self.children:
                child.read = tuple(compress(child.read, ok))
        return True

    def prune(self, slots, missing):
        # Avoid copying the table for a few misses. At least half the
        # rows must be unable to participate in this edge to compact it.
        if 2 * slots.count(missing) < len(slots):
            return slots
        ok = slots if not missing else tuple(map(ne, slots, repeat(missing)))
        if not self.restrict(ok):
            return ()
        return tuple(compress(slots, ok))

    def plan_cache(self, codes):
        # Prefer the most reused projections. Bound stored parent-row
        # vectors at 65,536 entries per edge, independent of the key range.
        if len(codes) <= 1:
            return
        for child in self.children:
            uses = {}
            for code in codes:
                sub = code & child.mask
                uses[sub] = uses.get(sub, 0) + 1
            shared = [k for k, count in uses.items() if count > 1]
            if child.read is not None:
                limit = 65536 // len(child.read)
                if len(shared) > limit:
                    shared = sorted(shared, key=uses.get, reverse=True)[:limit]
            child.keep = set(shared)
            child.plan_cache(uses)

    def message(self, code):
        """Return a scalar factor and optional values in parent-row order."""
        if code in self.cache:
            return self.cache[code]
        scale, sums = self._compute(code)
        if self.read is not None and scale:
            sums = map(sums.__getitem__, self.read)
        if code in self.keep:
            if sums is not None:
                sums = tuple(sums)
                if _constant(sums):
                    scale *= sums[0]
                    sums = None
            self.cache[code] = scale, sums
        return scale, sums

    def _compute(self, code):
        scale, values = 1, None
        for child in self.children:
            factor, data = child.message(code & child.mask)
            if not factor:
                return 0, None
            scale *= factor
            if data is not None:
                values = data if values is None else map(mul, values, data)

        local = (code >> self.shift) & _MASK
        field = 0
        while local:
            power = local & 63
            if power:
                data = self.columns[field]
                if power == 2:
                    data = map(mul, data, data)
                elif power > 2:
                    data = map(pow, data, repeat(power))
                values = data if values is None else map(mul, values, data)
            local >>= 6
            field += 1

        if self.write is None:
            total = len(self.rows) if values is None else sum(values)
            return scale * total, None

        sums = [0] * self.size
        if values is None:
            for slot in self.write:
                sums[slot] += 1
        else:
            for slot, value in zip(self.write, values):
                sums[slot] += value
        if self.mode == "prefix":
            sums = list(accumulate(sums))
        elif self.mode == "!=":
            total = sum(sums)
            sums = [total - x for x in sums]
        return scale, sums


def _eliminate(node, terms):
    """Sum out a component whose root makes no distinction between parents."""
    keys = {code & node.mask for code in terms}
    keys.add(0)
    node.plan_cache(keys)
    count = node.message(0)[0]
    if not count or not terms:
        return count, {}
    if len(keys) == 1:
        if count == 1:
            return count, terms
        return count, {k: v * count for k, v in terms.items()}
    sums = {key: node.message(key)[0] for key in keys if key}
    sums[0] = count
    reduced = {}
    for code, coeff in terms.items():
        local = code & node.mask
        rest = code ^ local
        reduced[rest] = reduced.get(rest, 0) + coeff * sums[local]
    return count, {k: v for k, v in reduced.items() if v}


def solve(tables, edges, group, expr):
    if any(not rows for rows in tables):
        return ()
    nodes = [_Node(i, rows) for i, rows in enumerate(tables)]
    independent = []
    for i in range(len(nodes) - 1, 0, -1):
        p, a, op, b = edges[i - 1]
        node, parent = nodes[i], nodes[p]
        if not _link(node, parent, a, op, b):
            return ()
        if node.read is None:
            independent.append(node)
        else:
            parent.mask |= node.mask
            parent.children.append(node)

    terms = _expand(expr, nodes)
    copies = 1
    for node in independent:
        count, terms = _eliminate(node, terms)
        if not count:
            return ()
        copies *= count

    root = nodes[0]
    keys = root.column(group)
    if type(keys) is int:
        labels = [keys]
    else:
        labels = sorted(set(keys))
        ranks = {k: i for i, k in enumerate(labels)}
        root.write = tuple(map(ranks.__getitem__, keys))
        root.size = len(labels)

    constant = terms.pop(0, 0)
    if terms:
        root.plan_cache((0, *terms))
    scale, counts = root.message(0)
    if not scale:
        return ()
    if counts is None:
        counts = [scale]
    elif scale != 1:
        counts = [n * scale for n in counts]
    if not any(counts):
        return ()

    totals = [constant * n for n in counts]
    for code, coefficient in terms.items():
        factor, sums = root.message(code)
        if not factor:
            continue
        factor *= coefficient
        if sums is None:
            totals[0] += factor
        else:
            for i, value in enumerate(sums):
                totals[i] += factor * value
    # _eliminate already applied every component to the polynomial, including
    # its constant term. Only the group counts still need those multiplicities.
    return tuple((k, n * copies, s) for k, n, s in zip(labels, counts, totals) if n)
