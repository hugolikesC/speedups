"""Exact scalar polynomial sums over a forest of joined tables."""

from bisect import bisect_left, bisect_right
from collections import Counter
from itertools import accumulate, repeat
from operator import add, eq, ge, gt, itemgetter, le, lt, mul, ne, sub


# At most 48 leaves. Six bits per column suffice even if equality
# substitutions make every occurrence refer to the same field.
_BLOCK = (1 << 24) - 1
_TEST = {"==": eq, "!=": ne, "<": lt, "<=": le, ">": gt, ">=": ge}


def _poly(expr, symbols, fixed):
    """Collect signed products. Adding packed exponents multiplies monomials."""
    if type(expr) is int:
        return {0: expr} if expr else {}
    op, x, y = expr
    if op == "col":
        token = symbols[4 * x + y]
        if token in fixed:
            v = fixed[token]
            return {0: v} if v else {}
        return {1 << (6 * token): 1}
    left = _poly(x, symbols, fixed)
    if op == "*":
        if not left:
            return {}
        right = _poly(y, symbols, fixed)
        out = {}
        for a, u in left.items():
            for b, v in right.items():
                key = a + b
                out[key] = out.get(key, 0) + u * v
        return {k: c for k, c in out.items() if c}
    sign = 1 if op == "+" else -1
    for k, v in _poly(y, symbols, fixed).items():
        new = left.get(k, 0) + sign * v
        if new:
            left[k] = new
        else:
            left.pop(k, None)
    return left


def _one(expr, tables, axis, rows):
    """Evaluate an expression with at most one varying table."""
    if type(expr) is int:
        return expr
    op, x, y = expr
    if op == "col":
        return map(itemgetter(y), rows) if x == axis else tables[x][0][y]
    left = _one(x, tables, axis, rows)
    right = _one(y, tables, axis, rows)
    operation = mul if op == "*" else add if op == "+" else sub
    if type(left) is int:
        if type(right) is int:
            return operation(left, right)
        left = repeat(left)
    elif type(right) is int:
        right = repeat(right)
    return map(operation, left, right)


def _narrow(tables, edges, expr, axis):
    rows = tables[0] if axis is None else tables[axis]
    for i, (p, a, op, b) in enumerate(edges, 1):
        if op == "*":
            continue
        test = _TEST[op]
        if i == axis:
            key = tables[p][0][a]
            rows = [r for r in rows if test(key, r[b])]
        elif p == axis:
            key = tables[i][0][b]
            rows = [r for r in rows if test(r[a], key)]
        elif not test(tables[p][0][a], tables[i][0][b]):
            return 0
        if not rows:
            return 0
    values = _one(expr, tables, axis, rows)
    return values * len(rows) if type(values) is int else sum(values)


def _compact(values):
    """A uniform column becomes a scalar only after exact verification."""
    first = values[0]
    if first == values[-1] == values[len(values) // 2] and values.count(first) == len(values):
        return first
    return values


def _boundaries(op, keys, targets):
    # For a parent value p, p < child starts strictly after p.
    bound = bisect_right if op in ("<", ">=") else bisect_left
    if len(targets) > 64 and len(set(targets[:64])) <= 32:
        cuts = {p: bound(keys, p) for p in dict.fromkeys(targets)}
        return list(map(cuts.__getitem__, targets))
    return [bound(keys, p) for p in targets]


def _leaf_count(rows, by, op, targets):
    if by is None:
        return len(rows)
    raw = map(itemgetter(by), rows)
    if op in ("==", "!="):
        lookup = Counter(raw).get
        if op == "==":
            return _compact([lookup(p, 0) for p in targets])
        n = len(rows)
        return _compact([n - lookup(p, 0) for p in targets])
    cuts = _boundaries(op, sorted(raw), targets)
    if op in ("<", "<="):
        n = len(rows)
        cuts = [n - k for k in cuts]
    return _compact(cuts)


def _hash_sum(raw, values, targets, exclude):
    """One equality moment can use a single dictionary, without slot arrays."""
    sums = {}
    get = sums.get
    for key, v in zip(raw, values):
        sums[key] = get(key, 0) + v
    if exclude:
        total = sum(sums.values())
        return _compact([total - get(p, 0) for p in targets])
    return _compact([get(p, 0) for p in targets])


class _Route:
    """Group child rows and reuse comparison boundaries across moments."""
    __slots__ = ("keys", "op", "positions", "slots")

    def __init__(self, raw, op, targets):
        self.op = op
        keys = self.keys = list(dict.fromkeys(raw))
        ordered = op not in ("==", "!=")
        if ordered:
            keys.sort()
        indices = None
        if len(keys) == len(raw) and (not ordered or keys == raw):
            self.positions = None
        else:
            indices = {k: j for j, k in enumerate(keys)}
            self.positions = list(map(indices.__getitem__, raw))
        if ordered:
            self.slots = _compact(_boundaries(op, keys, targets))
        elif op == "==" and keys == targets:
            self.slots = None
        else:
            if indices is None:
                indices = {k: j for j, k in enumerate(keys)}
            get = indices.get
            self.slots = _compact([get(p, -1) for p in targets])

    def impossible(self):
        k = self.slots
        if type(k) is not int:
            return False
        if self.op == "==":
            return k == -1
        if self.op == "!=":
            return k == 0 and len(self.keys) == 1
        return k == (len(self.keys) if self.op in ("<", "<=") else 0)

    def group(self, values):
        positions = self.positions
        size = len(self.keys)
        if values is None:
            if positions is None:
                return [1] * size
            if size == 1:
                return [len(positions)]
            counts = [0] * size
            for j in positions:
                counts[j] += 1
            return counts
        if positions is None:
            return values if type(values) is list else list(values)
        if size == 1:
            return [sum(values)]
        sums = [0] * size
        for j, value in zip(positions, values):
            sums[j] += value
        return sums

    def send(self, values):
        op, slots = self.op, self.slots
        if slots is None:
            return _compact(values)
        if type(slots) is int:
            if op in ("==", "!="):
                equal = values[slots] if slots >= 0 else 0
                return equal if op == "==" else sum(values) - equal
            return sum(values[slots:]) if op in ("<", "<=") else sum(values[:slots])
        if op == "==":
            lookup = values + [0]
        elif op == "!=":
            total = sum(values)
            lookup = [total - v for v in values]
            lookup.append(total)
        elif op in ("<", "<="):
            lookup = list(accumulate(reversed(values), initial=0))
            lookup.reverse()
        else:
            lookup = list(accumulate(values, initial=0))
        return _compact(list(map(lookup.__getitem__, slots)))


def _power(values, degree):
    if degree == 1:
        return values
    if degree == 2:
        return map(mul, values, values)
    return map(pow, values, repeat(degree))


class _Node:
    __slots__ = ("rows", "shift", "by", "op", "children", "mask", "columns")

    def __init__(self, rows, index, by=None, op=None):
        self.rows = rows
        self.shift = 24 * index
        self.by = by
        self.op = op
        self.children = []
        self.mask = _BLOCK << self.shift
        self.columns = [None] * 4

    def column(self, k):
        values = self.columns[k]
        if values is None:
            values = self.columns[k] = list(map(itemgetter(k), self.rows))
        return values

    def factors(self, key, early, once):
        """Multiply aligned columns. None denotes an implicit column of ones."""
        code = (key >> self.shift) & _BLOCK
        stream = None
        while code:
            k = (code.bit_length() - 1) // 6
            power = code >> (6 * k)
            code -= power << (6 * k)
            if once and power == 1 and self.columns[k] is None:
                part = map(itemgetter(k), self.rows)
            else:
                part = _power(self.column(k), power)
            stream = part if stream is None else map(mul, stream, part)
        for mask, answers in early:
            part = answers[key & mask]
            if type(part) is not int:
                stream = part if stream is None else map(mul, stream, part)
        return stream

    def run(self, weights, targets=None, final=False):
        """Return requested nonzero moments, or their weighted scalar sum."""
        by = self.by
        count_only = not self.children and len(weights) == 1 and 0 in weights
        if by is not None:
            parent = _compact(targets)
            if type(parent) is int:
                # This node is local to one call and has exactly one parent.
                # A common probe makes all its replies independent of row.
                test = _TEST[self.op]
                if count_only:
                    raw = map(itemgetter(by), self.rows)
                    count = sum(map(test, repeat(parent), raw))
                    return {0: count} if count else {}
                self.rows = [row for row in self.rows if test(parent, row[by])]
                if not self.rows:
                    return {}
                by = None
        if count_only:
            count = _leaf_count(self.rows, by, self.op, targets)
            if final:
                return weights[0] * count
            return {0: count} if count != 0 else {}

        row_mask = _BLOCK << self.shift
        single_hash = False
        if by is not None:
            single_hash = (len(weights) == 1 and self.op in ("==", "!=")
                           and all(a != by for a, _ in self.children))
            if not single_hash:
                key_shift = self.shift + 6 * by
                row_mask ^= 63 << key_shift
                route = _Route(self.column(by), self.op, targets)
                if route.impossible():
                    return {}

        early, late = [], []
        for field, child in self.children:
            mask = child.mask
            delayed = field == by
            needed = {k & mask: 1 for k in weights}
            values = child.run(needed, route.keys if delayed else self.column(field))
            if not values:
                return 0 if final else {}
            variable = False
            for k in tuple(weights):
                v = values.get(k & mask, 0)
                if type(v) is int:
                    if v:
                        weights[k] *= v
                    else:
                        del weights[k]
                else:
                    variable = True
            if not weights:
                return 0 if final else {}
            if variable:
                if delayed:
                    late.append((mask, values))
                else:
                    row_mask |= mask
                    early.append((mask, values))
            elif final and len(values) > 1:
                # The whole child is constant over this parent. Removing
                # its exponents can cancel terms before the next sibling.
                combined = {}
                for k, v in weights.items():
                    base = k & ~mask
                    combined[base] = combined.get(base, 0) + v
                weights = {k: v for k, v in combined.items() if v}
                if not weights:
                    return 0

        if final:
            # No grouping key, sorted labels, root counts or per-row totals.
            total = 0
            for k, scale in weights.items():
                xs = self.factors(k, early, len(weights) == 1)
                total += scale * (len(self.rows) if xs is None else sum(xs))
            return total

        if single_hash:
            key, scale = next(iter(weights.items()))
            xs = self.factors(key, early, True)
            if xs is None:
                v = _leaf_count(self.rows, by, self.op, targets)
            else:
                raw = self.columns[by]
                if raw is None:
                    raw = map(itemgetter(by), self.rows)
                v = _hash_sum(raw, xs, targets, self.op == "!=")
            if v == 0:
                return {}
            if scale != 1:
                v = scale * v if type(v) is int else [scale * x for x in v]
            return {key: v}

        # Terms sharing a row product differ only in factors constant
        # within each outgoing key. Sum their shared product just once.
        variants = {}
        for key, scale in weights.items():
            variants.setdefault(key & row_mask, []).append((key, scale))
        result = {}
        for base, versions in variants.items():
            xs = self.factors(base, early, len(variants) == 1)
            if by is None:
                subtotal = len(self.rows) if xs is None else sum(xs)
                if subtotal:
                    for key, scale in versions:
                        result[key] = scale * subtotal
                continue
            folded = route.group(xs)
            for key, scale in versions:
                value = folded
                power = (key >> key_shift) & 63
                if power:
                    value = map(mul, value, _power(route.keys, power))
                for mask, answers in late:
                    part = answers[key & mask]
                    if type(part) is not int:
                        value = map(mul, value, part)
                if type(value) is not list:
                    value = list(value)
                value = route.send(value)
                if type(value) is int:
                    if value:
                        result[key] = scale * value
                else:
                    result[key] = value if scale == 1 else [scale * x for x in value]
        return result


def solve(tables, edges, expr):
    """Sum a polynomial over all physical selections satisfying the joins."""
    if not all(tables) or expr == 0:
        return 0
    axis = None
    for i, rows in enumerate(tables):
        if len(rows) > 1:
            if axis is not None:
                break
            axis = i
    else:
        return _narrow(tables, edges, expr, axis)

    symbols = list(range(4 * len(tables)))
    nodes = [_Node(tables[0], 0)]
    independent = []
    for i, (p, a, op, b) in enumerate(edges, 1):
        if op == "*":
            node = _Node(tables[i], i)
            independent.append(node)
        else:
            if op == "==":
                symbols[4 * i + b] = symbols[4 * p + a]
            node = _Node(tables[i], i, b, op)
            nodes[p].children.append((a, node))
        nodes.append(node)

    fixed = {}
    for i, rows in enumerate(tables):
        if len(rows) == 1:
            for k, value in enumerate(rows[0]):
                token = symbols[4 * i + k]
                if fixed.setdefault(token, value) != value:
                    return 0
    terms = _poly(expr, symbols, fixed)
    if not terms:
        return 0
    for node in reversed(nodes):
        for _, child in node.children:
            node.mask |= child.mask

    # An unconditional edge separates two independent components. Substitute
    # each component's scalar sums and combine the remaining like products.
    for root in independent:
        mask = root.mask
        values = root.run({k & mask: 1 for k in terms})
        if not values:
            return 0
        merged = {}
        for key, coeff in terms.items():
            rest = key & ~mask
            merged[rest] = merged.get(rest, 0) + coeff * values.get(key & mask, 0)
        terms = {k: c for k, c in merged.items() if c}
        if not terms:
            return 0
    return nodes[0].run(terms, final=True)
