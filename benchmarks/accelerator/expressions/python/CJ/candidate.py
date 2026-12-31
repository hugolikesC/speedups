"""Exact grouped polynomial sums over a tree of comparison joins."""

from bisect import bisect_left, bisect_right
from collections import Counter
from itertools import accumulate, repeat
from operator import itemgetter, mul


def _polynomial(expr, symbols, fixed):
    """Map each ordered multiset of column IDs to its signed coefficient."""
    if type(expr) is int:
        return {(): expr} if expr else {}
    op, x, y = expr
    if op == "col":
        token = symbols[4 * x + y]
        if token in fixed:
            return {(): fixed[token]} if fixed[token] else {}
        return {(token,): 1}
    left = _polynomial(x, symbols, fixed)
    right = _polynomial(y, symbols, fixed)
    if op == "*":
        out = {}
        for a, p in left.items():
            for b, q in right.items():
                key = a + b
                if a and b and a[-1] > b[0]:
                    key = tuple(sorted(key))
                out[key] = out.get(key, 0) + p * q
    else:
        out = left
        sign = 1 if op == "+" else -1
        for key, q in right.items():
            out[key] = out.get(key, 0) + sign * q
    return {key: c for key, c in out.items() if c}


def _factors(parts):
    """Keep constant multipliers out of row loops. None means all ones."""
    scale, stream = 1, None
    for part in parts:
        if type(part) is int:
            if not part:
                return 0, None
            scale *= part
        elif stream is None:
            stream = part
        else:
            stream = map(mul, stream, part)
    return scale, stream


def _add_to(totals, values, coefficient):
    if coefficient == 1:
        for i, x in enumerate(values):
            totals[i] += x
    elif coefficient == -1:
        for i, x in enumerate(values):
            totals[i] -= x
    else:
        for i, x in enumerate(values):
            totals[i] += coefficient * x


def _compact(values):
    """Only an exact uniform result may replace a column with a scalar."""
    x = values[0]
    if x == values[-1] == values[len(values) // 2] and values.count(x) == len(values):
        return x
    return values


def _boundaries(op, keys, targets):
    # Comparisons read parent op child. Strict < needs the upper bound.
    bound = bisect_right if op in ("<", ">=") else bisect_left
    if len(targets) > 64 and len(set(targets[:64])) <= 32:
        positions = {x: bound(keys, x) for x in dict.fromkeys(targets)}
        return list(map(positions.__getitem__, targets))
    return [bound(keys, x) for x in targets]


def _leaf_count(rows, by, op, targets):
    """An unused leaf needs no moments or general grouping plan."""
    if op == "*":
        return len(rows)
    raw = map(itemgetter(by), rows)
    if op in ("==", "!="):
        get = Counter(raw).get
        n = len(rows)
        if op == "==":
            return _compact([get(x, 0) for x in targets])
        return _compact([n - get(x, 0) for x in targets])
    positions = _boundaries(op, sorted(raw), targets)
    if op in ("<", "<="):
        n = len(rows)
        positions = [n - p for p in positions]
    return _compact(positions)


class _Buckets:
    """Group by one output field, or collapse all rows for a free edge."""

    def __init__(self, raw, op):
        self.positions = None
        self.index = None
        self.raw = raw
        if raw is None:
            self.keys = None
            return
        counts = Counter(raw)
        self.keys = list(counts)
        if op in ("<", "<=", ">", ">="):
            self.keys.sort()
        self.direct = self.keys == raw
        self.counts = list(map(counts.__getitem__, self.keys))

    def indices(self):
        if self.index is None:
            self.index = {k: i for i, k in enumerate(self.keys)}
        return self.index

    def fold(self, parts, n):
        scale, values = _factors(parts)
        if not scale:
            return 0
        if self.keys is None:
            return scale * (n if values is None else sum(values))
        if values is None:
            totals = self.counts
        elif self.direct:
            totals = values if type(values) is list else list(values)
        elif len(self.keys) == 1:
            totals = [sum(values)]
        else:
            if self.positions is None:
                self.positions = list(map(self.indices().__getitem__, self.raw))
            totals = [0] * len(self.keys)
            for i, v in zip(self.positions, values):
                totals[i] += v
        return totals if scale == 1 else [scale * v for v in totals]


class _Lookup:
    """Find the boundaries once for every sum passed through this edge."""

    def __init__(self, op, buckets, targets):
        self.op = op
        if op == "==" and targets == buckets.keys:
            self.slots = None
            return
        if op in ("==", "!="):
            get = buckets.indices().get
            slots = [get(x, -1) for x in targets]
        else:
            slots = _boundaries(op, buckets.keys, targets)
        self.slots = _compact(slots)

    def impossible(self, size):
        # Every parent probes the same empty interval, even before descendants
        # can remove additional child rows.
        k = self.slots
        if type(k) is not int:
            return False
        if self.op == "==":
            return k == -1
        if self.op == "!=":
            return size == 1 and k == 0
        return k == (size if self.op in ("<", "<=") else 0)

    def send(self, values):
        if self.slots is None:
            return _compact(values)
        if type(self.slots) is int:
            k = self.slots
            if self.op in ("==", "!="):
                equal = 0 if k < 0 else values[k]
                return equal if self.op == "==" else sum(values) - equal
            return sum(values[k:]) if self.op in ("<", "<=") else sum(values[:k])
        if self.op == "==":
            lookup = list(values)
            lookup.append(0)
        elif self.op == "!=":
            total = sum(values)
            lookup = [total - v for v in values]
            lookup.append(total)
        elif self.op in ("<", "<="):
            lookup = list(accumulate(reversed(values), initial=0))
            lookup.reverse()
        else:
            lookup = list(accumulate(values, initial=0))
        return _compact(list(map(lookup.__getitem__, self.slots)))


class _Node:
    def __init__(self, rows, by, op):
        self.rows = rows
        self.by = by
        self.op = op
        self.early = []
        self.late = []
        self.columns = [None] * 4
        self.jobs = {}

    def column(self, field):
        values = self.columns[field]
        if values is None:
            values = self.columns[field] = list(map(itemgetter(field), self.rows))
        return values

    def request(self, fields):
        # Every child contributes, even if the term needs only its count.
        local = tuple(f for f in fields if f != self.by)
        early = tuple(child.slot for _, child in self.early)
        late = tuple(child.slot for child in self.late)
        signature = ((local, early), len(fields) - len(local), late)
        self.slot = self.jobs.setdefault(signature, len(self.jobs))

    def local_factors(self, fields):
        if len(fields) < 3:
            return [self.column(k) for k in fields]
        parts = []
        for k in dict.fromkeys(fields):
            xs = self.column(k)
            power = fields.count(k)
            if power == 1:
                parts.append(xs)
            elif power == 2:
                parts.extend((xs, xs))
            else:
                parts.append(map(pow, xs, repeat(power)))
        return parts

    def run(self, targets=None, coefficients=None):
        if coefficients is None and len(self.jobs) == 1 and not (self.early or self.late):
            count = _leaf_count(self.rows, self.by, self.op, targets)
            return None if count == 0 else [count]
        raw = self.column(self.by) if self.by is not None else None
        buckets = _Buckets(raw, self.op)
        lookup = _Lookup(self.op, buckets, targets) if targets is not None else None
        if lookup is not None and lookup.impossible(len(buckets.keys)):
            return None

        early = []
        for field, child in self.early:
            answers = child.run(self.column(field))
            if answers is None:
                return None
            early.append(answers)
        late = []
        for child in self.late:
            answers = child.run(None if child.op == "*" else buckets.keys)
            if answers is None:
                return None
            late.append(answers)

        # Fold once for each row-dependent product. Other factors are fixed
        # within a bucket and can be applied after summing that bucket.
        variants = {}
        for (base, power, choices), slot in self.jobs.items():
            variants.setdefault(base, []).append((slot, power, choices))
        if coefficients is None:
            results = [None] * len(self.jobs)
        for (fields, row_choices), versions in variants.items():
            parts = self.local_factors(fields)
            parts.extend(child[j] for child, j in zip(early, row_choices))
            folded = buckets.fold(parts, len(self.rows))
            combined = 0
            for slot, power, choices in versions:
                parts = [folded]
                parts.extend(child[j] for child, j in zip(late, choices))
                if power > 2:
                    parts.append(map(pow, buckets.keys, repeat(power)))
                elif power:
                    parts.extend([buckets.keys] * power)
                scale, stream = _factors(parts)
                if coefficients is not None and slot:
                    # Independent children may differ only by a scalar.
                    if scale:
                        if stream is folded:
                            combined += coefficients[slot] * scale
                        else:
                            _add_to(totals, stream, coefficients[slot] * scale)
                    continue
                if not scale or stream is None:
                    value = scale
                else:
                    if scale != 1:
                        stream = [scale * x for x in stream]
                    elif type(stream) is not list:
                        stream = list(stream)
                    value = lookup.send(stream) if lookup is not None else stream

                if slot == 0 and not (value if type(value) is int else any(value)):
                    return None
                if coefficients is None:
                    results[slot] = value
                else:
                    # Slot zero is first and supplies every root count.
                    counts = value
                    c = coefficients[0]
                    totals = [c * n for n in counts] if c else [0] * len(counts)
            if combined:
                _add_to(totals, folded, combined)

        if coefficients is None:
            return results
        return tuple(sorted(
            (key, count, total)
            for key, count, total in zip(buckets.keys, counts, totals)
            if count
        ))


def solve(tables, edges, group, expr):
    if not all(tables):
        return ()
    nodes = [_Node(tables[0], group, None)]
    symbols = list(range(4 * len(tables)))
    for i, (p, a, op, b) in enumerate(edges, 1):
        rows = tables[i]
        # Every valid choice has the same value on either side of equality.
        if op == "==":
            symbols[4 * i + b] = symbols[4 * p + a]
        node = _Node(rows, None if op == "*" else b, op)
        parent = nodes[p]
        if op == "*" or a == parent.by:
            parent.late.append(node)
        else:
            parent.early.append((a, node))
        nodes.append(node)

    fixed = {}
    for i, rows in enumerate(tables):
        if len(rows) == 1:
            for f, v in enumerate(rows[0]):
                if fixed.setdefault(symbols[4 * i + f], v) != v:
                    return ()
    terms = _polynomial(expr, symbols, fixed)
    constant = terms.pop((), 0)

    # Slot zero is always the empty product, hence the physical choice count.
    for term in ((), *terms):
        fields = [[] for _ in nodes]
        for token in term:
            fields[token >> 2].append(token & 3)
        for i in reversed(range(len(nodes))):
            nodes[i].request(fields[i])
    result = nodes[0].run(coefficients=(constant, *terms.values()))
    return () if result is None else result
