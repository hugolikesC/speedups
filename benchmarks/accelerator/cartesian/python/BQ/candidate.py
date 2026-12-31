"""Sum an integer expression by eliminating sources at their last product."""

from itertools import repeat
from operator import add, itemgetter, mul, sub


# A plan is (source mask, packed powers, coefficient) for a monomial,
# or (source mask, operator, pair of child plans) for an unresolved operation.
_ZERO = (0, 0, 0)
_ONE = (0, 0, 1)
_LOCAL_MASK = (1 << 28) - 1


def _plan(expr, tables):
    """Collapse constants, singleton sources, pure products and like terms."""
    if type(expr) is int:
        return 0, 0, expr
    op, x, y = expr
    if op == "col":
        if len(tables[x]) == 1:
            return 0, 0, tables[x][0][y]
        # At most 64 leaves fit in an expression. Seven bits per exponent
        # let addition multiply monomials without carries across fields.
        return 1 << x, 1 << (28 * x + 7 * y), 1
    a = _plan(x, tables)
    if op == "*" and a == _ZERO:
        return a
    b = a if x == y else _plan(y, tables)
    if op == "*":
        if b == _ZERO or a == _ONE:
            return b
        if b == _ONE:
            return a
        if type(a[1]) is int and type(b[1]) is int:
            return a[0] | b[0], a[1] + b[1], a[2] * b[2]
    elif b == _ZERO:
        return a
    elif op == "+" and a == _ZERO:
        return b
    elif op == "-" and a == b:
        return _ZERO
    elif type(a[1]) is int and a[1] == b[1]:
        coeff = a[2] + b[2] if op == "+" else a[2] - b[2]
        return (a[0], a[1], coeff) if coeff else _ZERO
    return a[0] | b[0], op, (a, b)


def _products(rows, powers):
    """Stream a nonconstant monomial over aligned fields from the same rows."""
    values = None
    field = 0
    while powers:
        exponent = powers & 127
        powers >>= 7
        if exponent:
            column = map(itemgetter(field), rows)
            if exponent == 2:
                column = (v * v for v in column)
            elif exponent > 1:
                column = map(pow, column, repeat(exponent))
            values = column if values is None else map(mul, values, column)
        field += 1
    return values


def _local(rows, shift, plan):
    """Stream a closed single-source expression without distributing it."""
    _, op, value = plan
    if type(op) is int:
        if not op:
            return repeat(value, len(rows))
        values = _products(rows, op >> shift)
        return values if value == 1 else map(mul, values, repeat(value))
    a, b = value
    if op == "*" and a is b:
        exponent = 2
        while a[1] == "*" and a[2][0] is a[2][1]:
            a = a[2][0]
            exponent *= 2
        return map(pow, _local(rows, shift, a), repeat(exponent))
    fn = add if op == "+" else sub if op == "-" else mul
    return map(fn, _local(rows, shift, a), _local(rows, shift, b))


def _items(value):
    return ((0, value),) if type(value) is int else value.items()


class _Sums:
    """Per-call counts and local products for expressions with several terms."""

    __slots__ = ("tables", "sizes", "moments")

    def __init__(self, tables):
        self.tables = tables
        self.sizes = {0: 1}
        self.moments = [{0: len(table)} for table in tables]

    def ways(self, mask):
        if mask not in self.sizes:
            i = mask.bit_length() - 1
            self.sizes[mask] = len(self.tables[i]) * self.ways(mask ^ (1 << i))
        return self.sizes[mask]

    def moment(self, i, key):
        cache = self.moments[i]
        if key not in cache:
            rows = self.tables[i]
            stream = _products(rows, key) if type(key) is int else _local(rows, 28 * i, key)
            cache[key] = sum(stream)
        return cache[key]

    def visit(self, plan, keep):
        # Sum over exactly the sources of this node outside the keep mask.
        # A closed result is a scalar. Open results retain only needed powers.
        mask, tag, value = plan
        keep &= mask
        summed = mask ^ keep
        if type(tag) is int:
            while summed:
                i = summed.bit_length() - 1
                summed ^= 1 << i
                shift = 28 * i
                local = (tag >> shift) & _LOCAL_MASK
                value *= self.moment(i, local)
                if not value:
                    return 0
                tag ^= local << shift
            return {tag: value} if keep else value

        op, (a, b) = tag, value
        if op != "*":
            x = self.visit(a, keep)
            y = x if a is b else self.visit(b, keep)
            # An addend missing a summed source repeats once per physical row.
            sx = self.ways(summed & ~a[0])
            sy = self.ways(summed & ~b[0])
            if op == "-":
                sy = -sy
            if not keep:
                return sx * x + sy * y
            out = {key: sx * v for key, v in _items(x) if v}
            for key, v in _items(y):
                coeff = out.get(key, 0) + sy * v
                if coeff:
                    out[key] = coeff
                else:
                    out.pop(key, None)
            return out

        # Retain sources used by both operands until their factors meet.
        shared = a[0] & b[0] & ~keep
        if shared and not keep and mask.bit_count() == 1:
            return self.moment(mask.bit_length() - 1, plan)
        x = self.visit(a, keep | shared)
        if not x:
            return 0
        y = x if a is b else self.visit(b, keep | shared)
        if not y:
            return 0
        if not (keep or shared):
            return x * y

        # Eliminate shared sources as each pair is formed. No expanded
        # polynomial on the union of both sets of variables is needed.
        drop = []
        while shared:
            i = shared.bit_length() - 1
            shared ^= 1 << i
            drop.append((i, 28 * i))
        total = 0
        out = {}
        right = _items(y)
        for p, u in _items(x):
            for q, v in right:
                key = p + q
                coeff = u * v
                for i, shift in drop:
                    local = (key >> shift) & _LOCAL_MASK
                    coeff *= self.moment(i, local)
                    if not coeff:
                        break
                    key ^= local << shift
                if not coeff:
                    continue
                if keep:
                    coeff += out.get(key, 0)
                    if coeff:
                        out[key] = coeff
                    else:
                        del out[key]
                else:
                    total += coeff
        return out if keep else total


def solve(tables, expr):
    if not all(tables):
        return 0
    root = _plan(expr, tables)
    if type(root[1]) is int:
        # A single monomial uses each local product once. Skip all caches.
        _, key, result = root
        for table in tables:
            if not result:
                return 0
            powers = key & _LOCAL_MASK
            result *= sum(_products(table, powers)) if powers else len(table)
            key >>= 28
        return result

    sums = _Sums(tables)
    unused = ((1 << len(tables)) - 1) ^ root[0]
    return sums.ways(unused) * sums.visit(root, 0)
