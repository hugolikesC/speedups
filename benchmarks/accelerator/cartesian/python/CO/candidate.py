"""Exact Cartesian sums with early reduction of independent tables."""

from itertools import repeat
from operator import add, itemgetter, mul, sub


def _times(x, y):
    # Read a repeated local factor once. All exponents here are positive ints.
    if x == y:
        if x[0] is pow:
            return pow, x[1], 2 * x[2]
        return pow, x, 2
    return mul, x, y


# A node pairs a table mask with its expression. Inside a single-table node
# the operands are plain local expressions, with no further masks to inspect.
def _combine(op, left, right):
    a, x = left
    b, y = right
    mask = a | b
    if not mask:
        return 0, op(x, y)
    if op is mul:
        if not a and x in (0, 1):
            return right if x else left
        if not b and y in (0, 1):
            return left if y else right
    else:
        if not b and not y:
            return left
        if op is add and not a and not x:
            return right
        if op is sub and left == right:
            return 0, 0
    if mask & (mask - 1):
        return mask, (op, left, right)
    return mask, _times(x, y) if op is mul else (op, x, y)


def _plan(expr):
    if type(expr) is int:
        return 0, expr
    op, a, b = expr
    if op == "col":
        return 1 << a, expr
    fn = mul if op == "*" else add if op == "+" else sub
    return _combine(fn, _plan(a), _plan(b))


def _stream(expr, rows):
    if type(expr) is int:
        return repeat(expr, len(rows))
    op, a, b = expr
    if op == "col":
        return map(itemgetter(b), rows)
    return map(op, _stream(a, rows), _stream(b, rows))


def _volume(sizes, mask):
    result = 1
    while mask:
        bit = mask & -mask
        result *= sizes[bit.bit_length() - 1]
        mask ^= bit
    return result


def _coupled(node, found):
    # Keep all internal product overlaps in the same reduction. Closing just
    # one could turn a compact expression into a long polynomial in the rest.
    mask, body = node
    if mask & ~found and mask & (mask - 1):
        op, left, right = body
        if op is mul:
            found |= left[0] & right[0]
        if mask & ~found:
            found = _coupled(left, found)
            found = _coupled(right, found)
    return found


class _Reduction:
    __slots__ = ("tables", "sizes", "moments", "parts")

    def __init__(self, tables, sizes):
        self.tables = tables
        self.sizes = sizes
        self.moments = {}
        self.parts = [None] * len(tables)

    def moment(self, i, local):
        # Every local expression contains a column with its table index.
        value = self.moments.get(local)
        if value is None:
            value = sum(_stream(local, self.tables[i]))
            self.moments[local] = value
        return value

    def contract(self, node, drop, pending=None):
        # The only tables still present are in drop. A linked stack holds
        # remaining factors. Distribute only the mixed-table sums.
        mask, body = node
        if mask & (mask - 1):
            op, left, right = body
            if op is mul:
                return self.contract(left, drop, (right, pending))
            return op(self.contract(left, drop, pending),
                      self.contract(right, drop, pending))
        if mask:
            index = mask.bit_length() - 1
            previous = self.parts[index]
            self.parts[index] = body if previous is None else _times(previous, body)

        if pending is not None:
            rest = self.contract(pending[0], drop, pending[1])
        else:
            # Emit a scalar immediately instead of storing a list of terms.
            remaining = drop
            rest = 1
            while remaining and rest:
                bit = remaining & -remaining
                i = bit.bit_length() - 1
                part = self.parts[i]
                rest *= self.sizes[i] if part is None else self.moment(i, part)
                remaining ^= bit

        if mask:
            self.parts[index] = previous
            return rest
        return body * rest

    def fold(self, node, keep):
        # Sum exactly the tables in this subtree that no outer product needs.
        mask, body = node
        drop = mask & ~keep
        if not drop:
            return node
        if mask & (mask - 1) == 0:
            return 0, self.moment(mask.bit_length() - 1, body)
        op, left, right = body
        if op is not mul:
            a = self.fold(left, keep)
            b = self.fold(right, keep)
            # A table absent from an operand supplies one copy per row.
            if drop & ~left[0]:
                a = _combine(mul, (0, _volume(self.sizes, drop & ~left[0])), a)
            if drop & ~right[0]:
                b = _combine(mul, (0, _volume(self.sizes, drop & ~right[0])), b)
            return _combine(op, a, b)

        if not keep and left[0] & right[0]:
            shared = _coupled(node, 0)
            reduced = self.fold(node, shared)
            if reduced[0] == shared and shared & (shared - 1) == 0:
                return 0, self.moment(shared.bit_length() - 1, reduced[1])
            return 0, self.contract(reduced, shared)

        # With a nonempty keep mask, all product overlaps are already kept.
        a = self.fold(left, keep)
        if a == (0, 0):
            return a
        return _combine(mul, a, self.fold(right, keep))


def solve(tables, expr):
    sizes = tuple(map(len, tables))
    if 0 in sizes:
        return 0
    root = _plan(expr)
    mask, body = root
    copies = _volume(sizes, ((1 << len(tables)) - 1) & ~mask)
    if not mask:
        return copies * body
    if mask & (mask - 1) == 0:
        return copies * sum(_stream(body, tables[mask.bit_length() - 1]))
    return copies * _Reduction(tables, sizes).fold(root, 0)[1]
