"""One-shot scalar polynomial sums over comparison trees, adapted from AA."""

from bisect import bisect_left, bisect_right
from collections import Counter
from itertools import accumulate, compress, repeat
from operator import eq, ge, gt, itemgetter, le, lt, mul, ne, sub


# A legal expression has at most 48 leaves. Six bits per exponent suffice.
_BLOCK = (1 << 24) - 1
_REVERSE = {"==": "==", "!=": "!=", "<": ">", "<=": ">=", ">": "<", ">=": "<="}
_COMPARE = {"==": eq, "!=": ne, "<": lt, "<=": le, ">": gt, ">=": ge}


class _Empty(Exception):
    """A structural test or an unweighted count proves there is no selection."""


def _polynomial(expr):
    if type(expr) is int:
        return {0: expr} if expr else {}
    op, a, b = expr
    if op == "col":
        return {1 << (24 * a + 6 * b): 1}
    if op == "-" and a == b:
        return {}
    left = _polynomial(a)
    if op == "*":
        if not left:
            return {}
        right = _polynomial(b)
        if not right:
            return {}
        if len(left) == 1:
            x, u = next(iter(left.items()))
            return {x + y: u * v for y, v in right.items()}
        if len(right) == 1:
            y, v = next(iter(right.items()))
            return {x + y: u * v for x, u in left.items()}
        result = {}
        for x, u in left.items():
            for y, v in right.items():
                result[x + y] = result.get(x + y, 0) + u * v
        return {k: v for k, v in result.items() if v}
    for k, v in _polynomial(b).items():
        value = left.get(k, 0) + (v if op == "+" else -v)
        if value:
            left[k] = value
        else:
            del left[k]
    return left


def _once(child, parent, op, values):
    """One projection needs no reusable arrays of ranks or gather indices."""
    if parent[0] == parent[-1] and parent.count(parent[0]) == len(parent):
        flags = map(_COMPARE[op], repeat(parent[0]), child)
        return sum(flags) if values is None else sum(compress(values, flags))
    if values is None:
        bins = Counter(child)
    else:
        bins = {}
        get = bins.get
        for k, v in zip(child, values):
            bins[k] = get(k, 0) + v

    if op == "==":
        return map(bins.get, parent, repeat(0))
    if op == "!=":
        return map(sub, repeat(sum(bins.values())), map(bins.get, parent, repeat(0)))

    keys = sorted(bins)
    prefix = list(accumulate(map(bins.__getitem__, keys), initial=0))
    cut = bisect_left if op in (">", "<=") else bisect_right
    result = map(prefix.__getitem__, map(cut, repeat(keys), parent))
    if op in ("<", "<="):
        return map(sub, repeat(prefix[-1]), result)
    return result


def _plan(child, parent, op):
    """Build shared buckets and a gather for two or more distinct projections."""
    # With a fixed key on either side, no buckets are needed. A zero width
    # denotes an optional input filter and an optional output selector.
    if parent[0] == parent[-1] and parent.count(parent[0]) == len(parent):
        keep = tuple(map(_COMPARE[op], repeat(parent[0]), child))
        if not any(keep):
            raise _Empty
        return 0, None if all(keep) else keep, None
    if child[0] == child[-1] and child.count(child[0]) == len(child):
        accept = tuple(map(_COMPARE[op], parent, repeat(child[0])))
        if not any(accept):
            raise _Empty
        return 0, None, None if all(accept) else accept

    ckeys = dict.fromkeys(child)
    if op in ("==", "!="):
        rank = {k: i for i, k in enumerate(ckeys)}
        n = len(rank)
        picks = tuple(map(rank.get, parent, repeat(n)))
        if op == "==" and picks[0] == n and picks.count(n) == len(picks):
            raise _Empty
        slots = None if n == len(child) else tuple(map(rank.__getitem__, child))
    else:
        pkeys = dict.fromkeys(parent)
        descending = op in ("<", "<=")
        if len(pkeys) <= len(ckeys):
            # A child enters at the first parent accepting it.
            keys = sorted(pkeys)
            n = len(keys)
            ends = {v: i for i, v in enumerate(reversed(keys) if descending else keys)}
            if descending:
                cut = bisect_left if op == "<" else bisect_right
                start = {v: n - cut(keys, v) for v in ckeys}
            else:
                cut = bisect_right if op == ">" else bisect_left
                start = {v: cut(keys, v) for v in ckeys}
        else:
            # Bucket zero is the prefix containing no children.
            keys = sorted(ckeys)
            n = len(keys)
            start = {v: i for i, v in enumerate(reversed(keys) if descending else keys, 1)}
            if descending:
                cut = bisect_right if op == "<" else bisect_left
                ends = {v: n - cut(keys, v) for v in pkeys}
            else:
                cut = bisect_left if op == ">" else bisect_right
                ends = {v: cut(keys, v) for v in pkeys}
        slots = tuple(map(start.__getitem__, child))
        picks = tuple(map(ends.__getitem__, parent))
    if picks[0] == picks[-1] and picks.count(picks[0]) == len(picks):
        return n + 1, slots, itemgetter(picks[0])
    return n + 1, slots, itemgetter(*picks)


def _gather(plan, op, values):
    width, slots, pick = plan
    if slots is None:
        sums = [1] * (width - 1) if values is None else list(values)
        sums.append(0)
    else:
        sums = [0] * width
        if values is None:
            for slot in slots:
                sums[slot] += 1
        else:
            for slot, value in zip(slots, values):
                sums[slot] += value
    if op == "!=":
        sums = list(map(sub, repeat(sum(sums)), sums))
    elif op != "==":
        sums = list(accumulate(sums))
    return pick(sums)


class _Node:
    __slots__ = ("rows", "shift", "mask", "children", "columns", "plan",
                 "uses", "many", "cache", "edge")

    def __init__(self, rows, index):
        self.rows = rows
        self.shift = 24 * index
        self.mask = _BLOCK << self.shift
        self.children = []
        self.columns = [None] * 4
        self.plan = self.uses = None
        self.many = False

    def column(self, k, save=True):
        values = self.columns[k]
        if values is None:
            source = map(itemgetter(k), self.rows)
            if not save:
                return source
            values = self.columns[k] = tuple(source)
        return values

    def prepare(self, terms):
        # A child is asked once per distinct projection at its parent.
        if len(terms) > 1:
            self.many = True
            for child in self.children:
                uses = Counter(term & child.mask for term in terms)
                if len(uses) < len(terms):
                    child.uses = uses
                    child.cache = {}
                child.prepare(uses)

    def factors(self, term):
        # Keep constants out of the row stream, including scalar child factors.
        scale = 1
        values = None
        for child in self.children:
            weight, vector = child.send(term, self)
            if not weight:
                return 0, None
            scale *= weight
            if vector is not None:
                values = vector if values is None else map(mul, values, vector)
        local = (term >> self.shift) & _BLOCK
        k = 0
        while local:
            power = local & 63
            if power:
                col = self.column(k, self.many or power == 2)
                if power == 2:
                    col = map(mul, col, col)
                elif power > 2:
                    col = map(pow, col, repeat(power))
                values = col if values is None else map(mul, values, col)
            local >>= 6
            k += 1
        return scale, values

    def send(self, term, parent):
        key = term & self.mask
        keep = False
        if self.uses is not None:
            self.uses[key] -= 1
            keep = self.uses[key] > 0
            if key in self.cache:
                return self.cache[key] if keep else self.cache.pop(key)

        scale, values = self.factors(key)
        result = None
        if scale:
            a, op, b = self.edge
            if not self.many:
                result = _once(self.column(b, False), parent.column(a), op, values)
                if (keep or not key) and type(result) is not int:
                    result = tuple(result)
            else:
                if self.plan is None:
                    self.plan = _plan(self.column(b), parent.column(a), op)
                if self.plan[0]:
                    result = _gather(self.plan, op, values)
                else:
                    _, selected, result = self.plan
                    if selected is None:
                        scale *= len(self.rows) if values is None else sum(values)
                    else:
                        scale *= sum(selected) if values is None else sum(compress(values, selected))

            if type(result) is tuple and (keep or not key):
                first = result[0]
                if first == result[-1] and result.count(first) == len(result):
                    result = first
            if type(result) is int:
                scale *= result
                result = None
        if not scale and not key:
            raise _Empty
        answer = (scale, result)
        if keep:
            self.cache[key] = answer
        return answer

    def scalar(self, term):
        scale, values = self.factors(term)
        total = scale * (len(self.rows) if values is None else sum(values))
        if not total and not term:
            raise _Empty
        return total


def _forest(tables, edges, terms):
    nodes = [_Node(rows, i) for i, rows in enumerate(tables)]
    links = [None] + [edge if edge[2] != "*" else None for edge in edges]
    for i in range(len(edges), 0, -1):
        if links[i]:
            nodes[links[i][0]].mask |= nodes[i].mask

    if len(terms) == 1:
        roots = [i for i, link in enumerate(links) if not link]
    else:
        # Reversing one edge changes only that edge's set of projections.
        # Score a projected pass by the number of rows on both sides.
        origin = list(range(len(nodes)))
        best = {}
        score = [0] * len(nodes)
        for i, link in enumerate(links):
            if not link:
                best[i] = i
                continue
            p = link[0]
            root = origin[i] = origin[p]
            down = nodes[i].mask
            up = nodes[root].mask ^ down
            change = len({t & up for t in terms}) - len({t & down for t in terms})
            score[i] = score[p] + change * (len(tables[p]) + len(tables[i]))
            if score[i] < score[best[root]]:
                best[root] = i

        roots = list(best.values())
        for root in roots:
            if not links[root]:
                continue
            # Reverse just the path to the old root. Each new child side
            # contains the complement of the original side of that edge.
            whole = nodes[origin[root]].mask
            i, replacement, mask = root, None, whole
            while links[i]:
                p, a, op, b = links[i]
                links[i] = replacement
                replacement = (i, b, _REVERSE[op], a)
                nodes[i].mask, mask = mask, whole ^ nodes[i].mask
                i = p
            nodes[i].mask, links[i] = mask, replacement

    for i, link in enumerate(links):
        if link:
            p, a, op, b = link
            nodes[i].edge = (a, op, b)
            nodes[p].children.append(nodes[i])
    return [nodes[i] for i in roots]


def solve(tables, edges, expr):
    if not all(tables):
        return 0
    terms = _polynomial(expr)
    if not terms:
        return 0
    roots = _forest(tables, edges, terms)
    try:
        if len(terms) == 1:
            term, coeff = next(iter(terms.items()))
            for root in roots:
                coeff *= root.scalar(term & root.mask)
                if not coeff:
                    return 0
            return coeff

        # Eliminate independent components. Equal residual monomials can
        # coalesce or cancel before the next component is even visited.
        for root in roots[:-1]:
            projections = dict.fromkeys(t & root.mask for t in terms)
            root.prepare(projections)
            for key in projections:
                projections[key] = root.scalar(key)
            reduced = {}
            for term, coeff in terms.items():
                key = term & root.mask
                outside = term ^ key
                reduced[outside] = reduced.get(outside, 0) + coeff * projections[key]
            terms = {k: v for k, v in reduced.items() if v}
            if not terms:
                return 0
        root = roots[-1]
        root.prepare(terms)
        return sum(coeff * root.scalar(term) for term, coeff in terms.items())
    except _Empty:
        return 0
