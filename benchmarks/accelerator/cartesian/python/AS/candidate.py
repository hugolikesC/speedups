"""Exact sums over independent row choices with table-aware distribution."""

from itertools import groupby, repeat
from math import prod
from operator import add, itemgetter, mul, sub


def _bits(mask):
    while mask:
        bit = mask & -mask
        yield bit.bit_length() - 1
        mask -= bit


def _join(fn, left, right):
    mask = left[0] | right[0]
    if not mask:
        return 0, fn(left[1], right[1])
    if fn is sub and left == right:
        return 0, 0
    if fn is add and left == (0, 0):
        return right
    if fn is not mul and right == (0, 0):
        return left
    if mask.bit_count() == 1:
        return mask, (fn, left[1], right[1])
    return mask, (fn, left, right)


def _plan(expr, tables):
    """Tag mixed subtrees with table masks, retaining local formulas intact."""
    if type(expr) is int:
        return 0, expr
    op, x, y = expr
    if op == "col":
        if len(tables[x]) == 1:
            return 0, tables[x][0][y]
        return 1 << x, expr

    if op != "*":
        return _join(add if op == "+" else sub, _plan(x, tables), _plan(y, tables))

    # Reassociate interleaved products. The groups always have disjoint masks.
    todo = [y, x]
    groups = []
    scalar = 1
    while todo:
        factor = todo.pop()
        if type(factor) is tuple and factor[0] == "*":
            todo.extend((factor[2], factor[1]))
            continue
        part = _plan(factor, tables)
        if not part[0]:
            scalar *= part[1]
            if not scalar:
                return 0, 0
            continue
        for i in reversed(range(len(groups))):
            if part[0] & groups[i][0]:
                part = _join(mul, groups.pop(i), part)
        groups.append(part)
    result = 0, scalar
    for part in groups:
        result = part if result == (0, 1) else _join(mul, result, part)
    return result


def _stream(rows, expr):
    """All column iterators traverse the very same rows in the same order."""
    if type(expr) is int:
        return repeat(expr, len(rows))
    fn, x, y = expr
    if fn == "col":
        return map(itemgetter(y), rows)
    return map(fn, _stream(rows, x), _stream(rows, y))


class _Sum:
    """A term key holds one sorted tuple of local expression IDs per table."""

    def __init__(self, tables):
        self.tables = tables
        self.unit = ((),) * len(tables)
        self.ids = {}
        self.atoms = []
        self.moments = {}

    def volume(self, mask):
        return prod(len(self.tables[i]) for i in _bits(mask)) if mask else 1

    def factors(self, expr):
        # An additive expression local to a single table stays one atom.
        if type(expr) is int:
            return expr, ()
        if expr[0] is mul:
            a, x = self.factors(expr[1])
            b, y = self.factors(expr[2])
            return a * b, tuple(sorted(x + y))
        if expr not in self.ids:
            self.ids[expr] = len(self.atoms)
            self.atoms.append(expr)
        return 1, (self.ids[expr],)

    def moment(self, i, factors):
        if not factors:
            return len(self.tables[i])
        key = i, factors
        if key not in self.moments:
            self.moments[key] = self._scan(i, factors)
        return self.moments[key]

    def _scan(self, i, factors):
        rows = self.tables[i]
        if len(factors) == 1:
            fn, x, y = self.atoms[factors[0]]
            if fn == "col":
                return sum(map(itemgetter(y), rows))
            # A lone additive atom can reuse sums of its constituents.
            a, u = self.factors(x)
            b, v = self.factors(y)
            return fn(a * self.moment(i, u), b * self.moment(i, v))

        stream = None
        for index, copies in groupby(factors):
            values = _stream(rows, self.atoms[index])
            exponent = len(tuple(copies))
            if exponent > 1:
                values = map(pow, values, repeat(exponent))
            stream = values if stream is None else map(mul, stream, values)
        return sum(stream)

    def release(self, terms, mask):
        # Combine equal residual terms after each table, reducing smaller
        # tables first so cancellation can prevent a larger table scan.
        for i in sorted(_bits(mask), key=lambda j: len(self.tables[j])):
            reduced = {}
            for key, coeff in terms.items():
                if coeff:
                    value = coeff * self.moment(i, key[i])
                    tail = key[:i] + ((),) + key[i + 1:]
                    reduced[tail] = reduced.get(tail, 0) + value
            terms = reduced
        return terms

    def contract(self, plan, keep):
        """Sum over all referenced tables except those needed by ancestors."""
        mask, expr = plan
        if not mask:
            return {self.unit: expr}
        if mask.bit_count() == 1:
            i = mask.bit_length() - 1
            coeff, factors = self.factors(expr)
            if keep & mask:
                term = self.unit[:i] + (factors,) + self.unit[i + 1:]
                return {term: coeff}
            return {self.unit: coeff * self.moment(i, factors)}

        fn, a, b = expr
        shared = a[0] & b[0] if fn is mul else 0
        left = self.contract(a, keep | shared)
        if fn is mul and not any(left.values()):
            return {}
        right = self.contract(b, keep | shared)
        result = {}
        if fn is not mul:
            # Each summand is repeated for absent, already discharged tables.
            x = self.volume(b[0] & ~(keep | a[0]))
            y = self.volume(a[0] & ~(keep | b[0]))
            if fn is sub:
                y = -y
            for key, value in left.items():
                result[key] = value * x
            for key, value in right.items():
                result[key] = result.get(key, 0) + value * y
            return result

        if not shared and not (mask & keep):
            return {self.unit: left.get(self.unit, 0) * right.get(self.unit, 0)}

        for u, x in left.items():
            if not x:
                continue
            for v, y in right.items():
                if y:
                    key = tuple(
                        tuple(sorted(p + q)) if p and q else p or q
                        for p, q in zip(u, v)
                    )
                    result[key] = result.get(key, 0) + x * y
        release = shared & ~keep
        return self.release(result, release) if release else result


def solve(tables, expr):
    if not all(tables):
        return 0
    plan = _plan(expr, tables)
    if not plan[0]:
        return plan[1] * prod(map(len, tables))
    engine = _Sum(tables)
    unused = ((1 << len(tables)) - 1) ^ plan[0]
    return engine.contract(plan, 0).get(engine.unit, 0) * engine.volume(unused)
