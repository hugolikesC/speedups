"""Sum an integer expression across independently chosen rows."""

from itertools import repeat
from math import prod
from operator import add, itemgetter, mul, sub


def _portable_dot(left, right):
    return sum(map(mul, left, right))


try:
    from math import sumprod
except ImportError:  # Python 3.10 and 3.11
    sumprod = _portable_dot


def _single(tables, expr):
    """A singleton product needs neither dependency analysis nor moments."""
    if type(expr) is int:
        return expr
    op, a, b = expr
    if op == "col":
        return tables[a][0][b]
    x = _single(tables, a)
    y = _single(tables, b)
    if op == "+":
        return x + y
    if op == "-":
        return x - y
    return x * y


def _dependencies(node, coupled):
    """Find table dependencies and term counts before collecting duplicates."""
    if type(node) is int:
        return 0, 1
    op, a, b = node
    if op == "col":
        return 1 << a, 1
    left, m = _dependencies(a, coupled)
    right, n = _dependencies(b, coupled)
    if op != "*":
        return left | right, m + n
    if left & right:
        coupled[id(node)] = (left | right, m * n)
    return left | right, m * n


def _stream(rows, node):
    """Evaluate a single-table expression as one stream, without distribution."""
    if type(node) is int:
        return repeat(node, len(rows))
    op, a, b = node
    if op == "col":
        return map(itemgetter(b), rows)
    left = _stream(rows, a)
    if op == "*" and a is b:
        return map(pow, left, repeat(2))
    function = add if op == "+" else sub if op == "-" else mul
    return map(function, left, _stream(rows, b))


# There are at most 64 leaves, so seven bits per field suffice even for
# the highest power. Adding two codes multiplies their monomials.
def _expand(node):
    if type(node) is int:
        return {0: node} if node else {}
    op, a, b = node
    if op == "col":
        return {1 << (28 * a + 7 * b): 1}
    left = _expand(a)
    if op == "*" and not left:
        return {}
    right = left if op == "*" and a is b else _expand(b)
    if op == "*":
        if len(left) == len(right) == 1:
            (i, x), = left.items()
            (j, y), = right.items()
            return {i + j: x * y}
        terms = {}
        for i, x in left.items():
            for j, y in right.items():
                key = i + j
                terms[key] = terms.get(key, 0) + x * y
        return {k: v for k, v in terms.items() if v}
    sign = 1 if op == "+" else -1
    for k, v in right.items():
        coefficient = left.get(k, 0) + sign * v
        if coefficient:
            left[k] = coefficient
        else:
            left.pop(k, None)
    return left


def _moment(rows, powers):
    """Each stream advances through the same rows in the same order."""
    first = ((powers & -powers).bit_length() - 1) // 7
    powers >>= 7 * first
    if powers == 1:
        return sum(map(itemgetter(first), rows))
    if powers == 2:
        get = itemgetter(first)
        return sumprod(map(get, rows), map(get, rows))

    streams = []
    while powers:
        degree = powers & 127
        if degree:
            values = map(itemgetter(first), rows)
            if degree > 1:
                values = map(pow, values, repeat(degree))
            streams.append(values)
        first += 1
        powers >>= 7
    if len(streams) == 1:
        return sum(streams[0])
    while len(streams) > 2:
        streams.append(map(mul, streams.pop(), streams.pop()))
    return sumprod(*streams)


class _Batch:
    __slots__ = ("tables", "sizes", "choices", "cache", "coupled")

    def __init__(self, tables, sizes, choices, expr):
        self.tables = tables
        self.sizes = sizes
        self.choices = choices
        self.cache = [{} for _ in tables]
        self.coupled = {}
        _dependencies(expr, self.coupled)

    def moment(self, i, powers):
        known = self.cache[i]
        value = known.get(powers)
        if value is None:
            value = known[powers] = _moment(self.tables[i], powers)
        return value

    def expanded(self, node):
        total = 0
        for key, coefficient in _expand(node).items():
            unused = self.choices
            while key and coefficient:
                i = ((key & -key).bit_length() - 1) // 28
                local = (key >> (28 * i)) & ((1 << 28) - 1)
                coefficient *= self.moment(i, local)
                unused //= self.sizes[i]
                key ^= local << (28 * i)
            total += coefficient * unused
        return total

    def aggregate(self, node):
        if type(node) is int:
            return self.choices * node
        op, a, b = node
        if op == "col":
            return self.moment(a, 1 << (7 * b)) * (self.choices // self.sizes[a])
        if op == "+":
            return self.aggregate(a) + self.aggregate(b)
        if op == "-":
            return 0 if a == b else self.aggregate(a) - self.aggregate(b)
        info = self.coupled.get(id(node))
        if info is not None:
            mask, terms = info
            if terms >= 4 and mask.bit_count() == 1:
                i = mask.bit_length() - 1
                return sum(_stream(self.tables[i], node)) * (self.choices // self.sizes[i])
            return self.expanded(node)
        # For disjoint tables the product of the two full sums contains
        # one extra factor of the total number of row combinations.
        left = self.aggregate(a)
        return left * self.aggregate(b) // self.choices if left else 0


def solve(tables, expr):
    sizes = tuple(map(len, tables))
    choices = prod(sizes)
    if not choices:
        return 0
    if type(expr) is int:
        return choices * expr
    if choices == 1:
        return _single(tables, expr)
    op, a, b = expr
    if op == "col":
        i, k = a, b
        return sum(map(itemgetter(k), tables[i])) * (choices // sizes[i])
    if op == "*" and type(a) is tuple and type(b) is tuple and a[0] == b[0] == "col":
        i, j = a[1], b[1]
        left = map(itemgetter(a[2]), tables[i])
        right = map(itemgetter(b[2]), tables[j])
        if i == j:
            return sumprod(left, right) * (choices // sizes[i])
        return sum(left) * sum(right) * (choices // sizes[i] // sizes[j])
    return _Batch(tables, sizes, choices, expr).aggregate(expr)
