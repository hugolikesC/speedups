"""Sum a product-space expression, retaining only fields needed by outer products."""

from itertools import repeat
from math import prod
from operator import add, itemgetter, mul, sub


# A valid formula has at most 64 leaves. Seven bits per exponent prevent
# carries when monomials multiply. Four consecutive fields belong to one row.
_BLOCK = (1 << 28) - 1


def _plan(expr, tables):
    """Return (dependencies, constant or monomial) or a binary node."""
    if type(expr) is int:
        return 0, expr
    op, a, b = expr
    if op == "col":
        if len(tables[a]) == 1:
            return 0, tables[a][0][b]
        return 1 << a, 1 << (28 * a + 7 * b)

    left = _plan(a, tables)
    right = _plan(b, tables)
    mask = left[0] | right[0]
    fn = mul if op == "*" else add if op == "+" else sub
    if not mask:
        return 0, fn(left[1], right[1])
    if fn is mul:
        if left[0] and right[0] and len(left) == len(right) == 2:
            return mask, left[1] + right[1]
        if left == (0, 0) or right == (0, 0):
            return 0, 0
        if left == (0, 1):
            return right
        if right == (0, 1):
            return left
    else:
        if right == (0, 0):
            return left
        if fn is add and left == (0, 0):
            return right
        if fn is sub and left == right:
            return 0, 0
    return mask, fn, left, right


def _values(rows, powers):
    """Stream one monomial, keeping every column at the same row position."""
    values = None
    while powers:
        field = ((powers & -powers).bit_length() - 1) // 7
        shift = 7 * field
        exponent = (powers >> shift) & 127
        lane = map(itemgetter(field), rows)
        if exponent > 1:
            lane = map(pow, lane, repeat(exponent))
        values = lane if values is None else map(mul, values, lane)
        powers -= exponent << shift
    return values


def _local(node, rows, shift):
    """Use aligned iterators for a closed product confined to one table."""
    if not node[0]:
        return repeat(node[1])
    if len(node) == 2:
        return _values(rows, node[1] >> shift)
    _, fn, a, b = node
    left = _local(a, rows, shift)
    if fn is mul and a == b:
        return map(pow, left, repeat(2))
    return map(fn, left, _local(b, rows, shift))


def _scale(value, factor):
    if factor == 1:
        return value
    if type(value) is int:
        return value * factor
    if factor == 0:
        return {}
    # Only scalar statistics are cached. Each open map has a single owner.
    for key in value:
        value[key] *= factor
    return value


def _accumulate(poly, key, amount):
    total = poly.get(key, 0) + amount
    if total:
        poly[key] = total
    else:
        poly.pop(key, None)


class _Reducer:
    __slots__ = ("tables", "moments", "local_sums")

    def __init__(self, tables):
        self.tables = tables
        self.moments = [{0: len(rows)} for rows in tables]
        self.local_sums = {}

    def copies(self, mask):
        count = 1
        while mask:
            bit = mask & -mask
            count *= len(self.tables[bit.bit_length() - 1])
            mask -= bit
        return count

    def project(self, key, remove):
        """Sum the indicated tables out of a monomial, including missing factors."""
        weight = 1
        while remove:
            bit = remove & -remove
            i = bit.bit_length() - 1
            shift = 28 * i
            part = (key >> shift) & _BLOCK
            cache = self.moments[i]
            value = cache.get(part)
            if value is None:
                value = cache[part] = sum(_values(self.tables[i], part))
            if not value:
                return 0, 0
            weight *= value
            key -= part << shift
            remove -= bit
        return key, weight

    def fold(self, node, keep):
        # Return a scalar if closed, otherwise a fresh monomial-to-coefficient map.
        mask = node[0]
        if not mask:
            return node[1]
        private = mask & ~keep
        if len(node) == 2:
            key, factor = self.project(node[1], private)
            if private == mask:
                return factor
            return {key: factor} if factor else {}

        _, fn, left, right = node
        if fn is not mul:
            # A table missing on one side repeats that side once per row.
            a = _scale(self.fold(left, keep), self.copies(private & ~left[0]))
            b = _scale(self.fold(right, keep), self.copies(private & ~right[0]))
            if private == mask:
                return fn(a, b)
            if type(a) is int:
                a = {0: a} if a else {}
            sign = 1 if fn is add else -1
            if type(b) is int:
                _accumulate(a, 0, sign * b)
            else:
                for k, v in b.items():
                    _accumulate(a, k, sign * v)
            return a

        shared = private & left[0] & right[0]
        if shared == mask and mask & (mask - 1) == 0:
            value = self.local_sums.get(node)
            if value is None:
                i = mask.bit_length() - 1
                value = self.local_sums[node] = sum(_local(node, self.tables[i], 28 * i))
            return value

        # Private factors of each operand collapse before the multiplication.
        a = self.fold(left, keep | shared)
        if not a:
            return 0 if private == mask else {}
        # The product reads both maps without changing either. A square
        # therefore needs just one traversal of its operand.
        b = a if left == right else self.fold(right, keep | shared)
        if type(a) is int:
            return _scale(b, a)
        if type(b) is int:
            return _scale(a, b)

        # Immediately eliminate newly closed tables. A square uses only the
        # diagonal and one triangle, doubling cross terms in insertion order.
        if private == mask:
            total = 0
            if a is b:
                for x, u in a.items():
                    for y, v in a.items():
                        term = u * v * self.project(x + y, shared)[1]
                        if x == y:
                            total += term
                            break
                        total += 2 * term
                return total
            for x, u in a.items():
                for y, v in b.items():
                    total += u * v * self.project(x + y, shared)[1]
            return total
        result = {}
        for x, u in a.items():
            for y, v in b.items():
                key, weight = self.project(x + y, shared)
                _accumulate(result, key, u * v * weight)
        return result


def solve(tables, expr):
    """Return the exact integer sum over one physical row from every table."""
    if not all(tables):
        return 0
    root = _plan(expr, tables)
    if not root[0]:
        return root[1] * prod(map(len, tables))
    if len(root) == 2:
        # A single monomial can use each local sum at most once.
        key, result = root[1], 1
        for rows in tables:
            part = key & _BLOCK
            result *= sum(_values(rows, part)) if part else len(rows)
            if not result:
                return 0
            key >>= 28
        return result
    reducer = _Reducer(tables)
    unused = ((1 << len(tables)) - 1) ^ root[0]
    return reducer.copies(unused) * reducer.fold(root, 0)
