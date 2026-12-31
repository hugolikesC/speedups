"""Grouped exact polynomial sums over a tree of row comparisons."""

from bisect import bisect_left, bisect_right
from itertools import accumulate
from operator import itemgetter, mul


def _add(poly, term, value):
    value += poly.get(term, 0)
    if value:
        poly[term] = value
    else:
        poly.pop(term, None)


def _expand(expr, tables):
    if type(expr) is int:
        return {(): expr} if expr else {}
    op, a, b = expr
    if op == "col":
        if len(tables[a]) == 1:
            v = tables[a][0][b]
            return {(): v} if v else {}
        return {((a, b),): 1}
    left = _expand(a, tables)
    if op == "*" and not left:
        return left
    right = _expand(b, tables)
    if op == "*":
        out = {}
        for x, c in left.items():
            for y, d in right.items():
                _add(out, tuple(sorted(x + y)), c * d)
        return out
    for term, c in right.items():
        _add(left, term, c if op == "+" else -c)
    return left


def _products(rows, cols):
    if len(cols) == 1:
        return map(itemgetter(cols[0]), rows)
    if len(cols) == 2:
        a, b = cols
        return (r[a] * r[b] for r in rows)
    if len(cols) == 3:
        a, b, c = cols
        return (r[a] * r[b] * r[c] for r in rows)
    if cols[0] == cols[-1]:
        a, degree = cols[0], len(cols)
        return (r[a] ** degree for r in rows)
    if len(cols) == 4:
        a, b, c, d = cols
        return (r[a] * r[b] * r[c] * r[d] for r in rows)
    i, j, k, m = (cols.count(t) for t in range(4))
    return (a**i * b**j * c**k * d**m for a, b, c, d in rows)


class _Stage:
    """Reduce rows to one column per distinct product in this subtree."""

    def __init__(self, rows, children, key, op=None, parent=None, field=None):
        self.rows = rows
        self.op = op
        self.children = children
        self.counts = None
        if op == "*":
            return  # Independent component, reduced to one scalar per term.

        keys = list(map(itemgetter(key), rows))
        ordered = op in ("<", "<=", ">", ">=")
        distinct = sorted(set(keys)) if ordered else dict.fromkeys(keys)
        ids = {k: i for i, k in enumerate(distinct)}
        self.size = len(ids)
        self.buckets = None
        if ordered or self.size != len(rows):
            self.buckets = list(map(ids.__getitem__, keys))
        if op is None:
            self.labels = tuple(ids)
        elif ordered:
            # The comparison is parent OP child. Strict greater takes a
            # prefix before ties. Strict less takes a suffix after ties.
            cut = bisect_left if op in (">", "<=") else bisect_right
            self.route = [cut(distinct, row[field]) for row in parent]
            self.miss = 0 if op in (">", ">=") else self.size
        else:
            self.route = [ids.get(row[field], -1) for row in parent]
            # Inequality fails only if the sole surviving key equals the parent.
            self.miss = -1 if op == "==" else (0 if self.size == 1 else None)

    def _fold(self, values):
        if self.op == "*":
            return len(self.rows) if values is None else sum(values)
        if self.buckets is None:
            totals = [1] * self.size if values is None else list(values)
        else:
            totals = [0] * self.size
            if values is None:
                for index in self.buckets:
                    totals[index] += 1
            else:
                for index, v in zip(self.buckets, values):
                    totals[index] += v

        if self.op is None or self.op == "==":
            return totals
        if self.op == "!=":
            whole = sum(totals)
            totals = [whole - x for x in totals]
            totals.append(whole)
        elif self.op in (">", ">="):
            totals = list(accumulate(totals, initial=0))
        else:
            totals = list(accumulate(reversed(totals), initial=0))
            totals.reverse()
        return totals

    def evaluate(self, fields):
        # Reuse a result when local columns and all child projections agree.
        # Slot zero is always the product of no fields.
        unique = {}
        keys = zip(fields, *(child.slots for child in self.children))
        self.slots = [unique.setdefault(key, len(unique)) for key in keys]
        self.values = []
        uses = {}
        if self.children:
            for key in unique:
                cols = key[0]
                uses[cols] = uses.get(cols, 0) + 1
        products = {}
        for key, slot in unique.items():
            if slot == 0 and self.counts is not None:
                self.values.append(self.counts)
                continue
            cols = key[0]
            values = None
            if cols:
                values = products.get(cols)
                if values is None:
                    values = _products(self.rows, cols)
                    if uses.get(cols, 0) > 1:
                        products[cols] = values = list(values)
            for child, index in zip(self.children, key[1:]):
                lookup = child.values[index].__getitem__
                stream = map(lookup, child.route)
                values = stream if values is None else map(mul, values, stream)
            self.values.append(self._fold(values))
        self.counts = self.values[0]
        for child in self.children:
            child.values = None


def _supported(rows, children):
    # Each remaining child key has at least one whole subtree behind it.
    # A marked route therefore proves failure without inspecting any weights.
    keep = None
    for child in children:
        miss, route = child.miss, child.route
        if miss is None or miss not in route:
            continue
        if keep is None:
            keep = range(len(rows))
        keep = [i for i in keep if route[i] != miss]
        if not keep:
            return ()
    if keep is None:
        return rows
    for child in children:
        child.route = list(map(child.route.__getitem__, keep))
    return tuple(map(rows.__getitem__, keep))


def solve(tables, edges, group, expr):
    if not all(tables):
        return ()
    stages = [None] * len(tables)
    pending = [[] for _ in tables]
    for i in reversed(range(len(tables))):
        children = pending.pop()
        rows = _supported(tables[i], children)
        if not rows:
            return ()
        if i:
            p, a, op, b = edges[i - 1]
            stages[i] = _Stage(rows, children, b, op, tables[p], a)
            if op != "*":
                pending[p].append(stages[i])
        else:
            stages[0] = _Stage(rows, children, group)

    root = stages[0]
    poly = _expand(expr, [stage.rows for stage in stages])
    constant = poly.pop((), 0)
    terms = []
    for factors, coefficient in poly.items():
        local = [[] for _ in tables]
        for source, column in factors:
            local[source].append(column)
        terms.append((tuple(map(tuple, local)), coefficient))

    # Bound the number of live columns on wide inputs. Counts and key
    # positions are shared across blocks, including the constant-only case.
    width = max(1, 524_288 // sum(map(len, tables)))
    empty = ((),) * len(tables)
    for offset in range(0, max(1, len(terms)), width):
        batch = terms[offset:offset + width]
        projections = [empty] + [term for term, _ in batch]
        scales = [1] + [coeff for _, coeff in batch]
        for i in reversed(range(len(stages))):
            stage = stages[i]
            stage.evaluate(term[i] for term in projections)
            if stage.op == "*":
                for j, slot in enumerate(stage.slots):
                    scales[j] *= stage.values[slot]
                stage.values = None

        if not offset:
            counts = [x * scales[0] for x in root.counts]
            totals = [x * constant for x in counts]
        # Independent components can leave several terms with the same
        # root projection. Combine their scalar factors before touching labels.
        weights = [0] * len(root.values)
        for slot, coefficient in zip(root.slots[1:], scales[1:]):
            weights[slot] += coefficient
        for weight, column in zip(weights, root.values):
            if weight:
                for j, value in enumerate(column):
                    totals[j] += weight * value
        root.values = None

    return tuple(sorted((label, count, total)
                        for label, count, total in zip(root.labels, counts, totals)
                        if count))
