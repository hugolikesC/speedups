"""Exact grouped integer formulas on a forest of comparison joins."""

from bisect import bisect_left, bisect_right
from collections import Counter
from functools import reduce
from itertools import accumulate, islice, repeat
from operator import add, itemgetter, mul, or_, sub


def _polynomial(expr, tables):
    # Four exponent bytes per table. At most 48 leaves can contribute to
    # a term, so addition of two monomial codes cannot carry between bytes.
    if type(expr) is int:
        return {0: expr} if expr else {}
    op, a, b = expr
    if op == "col":
        if len(tables[a]) == 1:
            value = tables[a][0][b]
            return {0: value} if value else {}
        return {1 << (32 * a + 8 * b): 1}

    left = _polynomial(a, tables)
    if op == "*" and not left:
        return {}
    right = _polynomial(b, tables)
    if op == "*":
        terms = {}
        for i, u in left.items():
            for j, v in right.items():
                k = i + j
                terms[k] = terms.get(k, 0) + u * v
        return {k: v for k, v in terms.items() if v}

    sign = 1 if op == "+" else -1
    for k, v in right.items():
        coeff = left.get(k, 0) + sign * v
        if coeff:
            left[k] = coeff
        else:
            del left[k]
    return left


def _source(rows, i, incoming, children, active):
    """Keep multiplicity when only a few distinct projections are needed."""
    _, _, op, b = incoming[i]
    bag = None
    if len(rows) >= 128:
        live = {c for c in range(4) if (active >> (32 * i + 8 * c)) & 255}
        live.update(incoming[j][1] for j in children[i])
        if op != "*":
            live.add(b)
        if live:
            # Keep four slots for subsequent field accesses. Copy any live
            # field into unused slots so these cannot split a group.
            first = min(live)
            pick = itemgetter(*(j if j in live else first for j in range(4)))
            step = (len(rows) - 32) // 32
            probe = rows[:32] + rows[32::step][:32]
            if len(set(map(pick, probe))) <= 32:
                frequencies = Counter(rows if len(live) == 4 else map(pick, rows))
                if 2 * len(frequencies) <= len(rows):
                    bag = frequencies
                    rows = tuple(bag)
    if op in ("<", "<=", ">", ">="):
        rows = sorted(rows, key=itemgetter(b), reverse=op in ("<", "<="))
    return rows, None if bag is None else list(map(bag.__getitem__, rows))


class _Node:
    """One projection to parent rows, output labels or an independent sum."""

    def __init__(self, table, rows, children, edge, parents, counts, mass):
        _, a, op, b = edge
        self.rows = rows
        self.mass = mass
        self.children = children
        self.shift = table * 32
        self.mask = 0xFFFFFFFF << self.shift
        for child in children:
            self.mask |= child.mask
        self.saved = None
        self.saved_key = 0
        self.op = op
        n = len(rows)
        if op == "*":
            self.count = n if counts is None else sum(counts)
            return

        if op in ("group", "==", "!="):
            bins = {}
            self.slots = [bins.setdefault(row[b], len(bins)) for row in rows]
            self.width = len(bins)
            if self.width == n:
                self.slots = None
            if op == "group":
                self.labels = bins
            else:
                missing = self.width
                self.index = [bins.get(row[a], missing) for row in parents]
        else:
            # Parent < child takes a suffix in ascending order. Store the
            # child in descending order so this too is a prefix length.
            search = bisect_right if op in ("<", ">=") else bisect_left
            if op in ("<", "<="):
                keys = [row[b] for row in reversed(rows)]
                self.index = [n - search(keys, row[a]) for row in parents]
            else:
                keys = [row[b] for row in rows]
                self.index = [search(keys, row[a]) for row in parents]
            # A few distinct cut positions do not need a full prefix vector.
            self.cuts = None
            if n >= 64 and (8 * len(parents) <= n or len(set(self.index[:64])) <= 8):
                positions = set(self.index)
                if 8 * len(positions) <= n:
                    self.cuts = sorted(positions)
            if counts is None:
                self.count = self.index
                return
        self.count = self.project(repeat(1, n) if counts is None else counts)

    def project(self, values):
        if self.op == "*":
            return sum(values)
        if self.op in ("group", "==", "!="):
            if self.slots is None:
                totals = list(values)
            else:
                totals = [0] * self.width
                for slot, value in zip(self.slots, values):
                    totals[slot] += value
            if self.op == "group":
                return totals
            totals.append(0)  # Missing equality key.
            if self.op == "!=":
                totals = list(map(sub, repeat(sum(totals)), totals))
        elif self.cuts is not None:
            stream = iter(values)
            last = running = 0
            totals = {}
            for cut in self.cuts:
                running += sum(islice(stream, cut - last))
                totals[cut] = running
                last = cut
        else:
            totals = list(accumulate(values, initial=0))
        return list(map(totals.__getitem__, self.index))

    def restrict(self, keep):
        """Align both vectors with the parent's surviving rows."""
        shared = self.index is self.count
        self.index = list(map(self.index.__getitem__, keep))
        self.count = self.index if shared else list(map(self.count.__getitem__, keep))

    def moment(self, code, following):
        signature = code & self.mask
        if not signature:
            return self.count
        reuse = signature == (following & self.mask)
        if signature == self.saved_key:
            result = self.saved
        else:
            values = self.mass
            local = (code >> self.shift) & 0xFFFFFFFF
            while local:
                col = ((local & -local).bit_length() - 1) // 8
                power = (local >> (8 * col)) & 255
                local -= power << (8 * col)
                field = map(itemgetter(col), self.rows)
                if power > 1:
                    field = map(pow, field, repeat(power))
                values = field if values is None else map(mul, values, field)
            for child in self.children:
                # When the parent result is saved its child vectors can go.
                vector = child.moment(code, 0 if reuse else following)
                values = vector if values is None else map(mul, values, vector)
            result = self.project(values)

        # Reuse only on an identical subtree monomial. Keep at most one
        # non-count vector here regardless of the number of terms.
        if reuse:
            self.saved_key, self.saved = signature, result
        else:
            self.saved_key, self.saved = 0, None
        return result


def _plan(i, tables, incoming, children, active, parents=()):
    rows, mass = _source(tables[i], i, incoming, children, active)
    branches = []
    for j in children[i]:
        child = _plan(j, tables, incoming, children, active, rows)
        if child is None or not any(child.count):
            return None
        if child.mask & active:
            branches.append(child)
        else:
            # An expression-free branch needs only its multiplicity.
            mass = child.count if mass is None else list(map(mul, mass, child.count))
            del child

    # Only the count can certify that no extension of a row exists.
    weights = mass
    for branch in branches:
        weights = branch.count if weights is None else list(map(mul, weights, branch.count))
    if weights is not None and 0 in weights:
        keep = [k for k, v in enumerate(weights) if v]
        if not keep:
            return None
        rows = list(map(rows.__getitem__, keep))
        weights = list(map(weights.__getitem__, keep))
        if mass is not None:
            mass = list(map(mass.__getitem__, keep))
        for child in branches:
            child.restrict(keep)
    return _Node(i, rows, branches, incoming[i], parents, weights, mass)


def _moments(root, codes):
    ordered = sorted(codes)
    for i, code in enumerate(ordered):
        following = ordered[i + 1] if i + 1 < len(ordered) else 0
        yield code, root.moment(code, following)


def _eliminate(component, terms):
    # An independent component contributes a scalar for each local monomial.
    mask = component.mask
    scalars = dict(_moments(component, {k & mask for k in terms}))
    reduced = {}
    for code, coeff in terms.items():
        local = code & mask
        rest = code ^ local
        reduced[rest] = reduced.get(rest, 0) + coeff * scalars[local]
    return {k: v for k, v in reduced.items() if v}


def solve(tables, edges, group, expr):
    if not all(tables):
        return ()
    incoming = ((0, 0, "group", group),) + edges
    children = [[] for _ in tables]
    independent = []
    for i, (parent, _, op, _) in enumerate(edges, 1):
        if op == "*":
            independent.append(i)
        else:
            children[parent].append(i)

    terms = _polynomial(expr, tables)
    copies = 1
    for i in sorted(independent, key=lambda j: len(tables[j])):
        component = _plan(i, tables, incoming, children, reduce(or_, terms, 0))
        if component is None:
            return ()
        copies *= component.count
        terms = _eliminate(component, terms)
        del component

    root = _plan(0, tables, incoming, children, reduce(or_, terms, 0))
    if root is None:
        return ()
    constant = terms.pop(0, 0)
    totals = [n * constant for n in root.count]
    for code, values in _moments(root, terms):
        factor = terms[code]
        if factor != 1:
            values = map(mul, values, repeat(factor))
        totals = list(map(add, totals, values))

    return tuple(
        (key, root.count[slot] * copies, totals[slot])
        for key, slot in sorted(root.labels.items())
    )
