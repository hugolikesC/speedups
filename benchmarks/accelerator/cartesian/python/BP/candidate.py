"""Sum an expression, eliminating tables when their row identity expires."""

from itertools import repeat
from math import prod
from operator import itemgetter, mul


def _plan(expr, tables):
    # A monomial is (table mask, packed powers, coefficient). Other nodes
    # are (table mask, operation, left plan, right plan).
    if type(expr) is int:
        return 0, 0, expr
    op, a, b = expr
    if op == "col":
        if len(tables[a]) == 1:
            return 0, 0, tables[a][0][b]
        # At most 64 leaves. Adding seven-bit exponents cannot carry.
        return 1 << a, 1 << (28 * a + 7 * b), 1
    if op == "-" and a == b:
        return 0, 0, 0

    x = _plan(a, tables)
    if op == "*" and x == (0, 0, 0):
        return x
    y = _plan(b, tables)
    if op == "*":
        if y == (0, 0, 0):
            return y
        if type(x[1]) is int and type(y[1]) is int:
            return x[0] | y[0], x[1] + y[1], x[2] * y[2]
    elif type(x[1]) is int and x[1] == y[1]:
        coeff = x[2] + y[2] if op == "+" else x[2] - y[2]
        return (x[0], x[1], coeff) if coeff else (0, 0, 0)
    return x[0] | y[0], op, x, y


def _moment(rows, powers):
    """Sum a nonconstant monomial, keeping the column streams in row order."""
    stream = None
    field = 0
    while powers:
        exponent = powers & 127
        if exponent:
            values = map(itemgetter(field), rows)
            if exponent > 1:
                values = map(pow, values, repeat(exponent))
            stream = values if stream is None else map(mul, stream, values)
        field += 1
        powers >>= 7
    return sum(stream)


def _emit(out, key, coeff, close, state):
    # Replace each closed table's product by its sum before storing anything.
    while close:
        i = close.bit_length() - 1
        shift = 28 * i
        powers = (key >> shift) & 0xfffffff
        rows, cache = state[i]
        value = cache.get(powers)
        if value is None:
            value = cache[powers] = _moment(rows, powers)
        if not value:
            return out
        coeff *= value
        key ^= powers << shift
        close ^= 1 << i
    if type(out) is int:
        return out + coeff
    combined = out.get(key, 0) + coeff
    if combined:
        out[key] = combined
    else:
        out.pop(key, None)
    return out


def _choices(mask, state):
    count = 1
    while mask:
        i = mask.bit_length() - 1
        count *= len(state[i][0])
        mask ^= 1 << i
    return count


def _scale(poly, factor):
    # A fresh dictionary has one consumer, so scaling it needs no second copy.
    if not factor:
        return {}
    if factor != 1:
        for key in poly:
            poly[key] *= factor
    return poly


def _reduce(node, keep, state):
    # Return a polynomial in kept fields or a single integer for an empty mask.
    # Every other table in this subtree is summed out exactly once.
    scope, op = node[0], node[1]
    if not scope:
        return node[2]
    if type(op) is int:
        return _emit({} if keep else 0, op, node[2], scope & ~keep, state)

    left, right = node[2], node[3]
    shared = left[0] & right[0] if op == "*" else 0
    need_left = (keep | shared) & left[0]
    need_right = (keep | shared) & right[0]
    x = _reduce(left, need_left, state)
    if op == "*" and not x:
        return {} if keep else 0
    y = _reduce(right, need_right, state)

    if op != "*":
        # Linearity permits separate sums. Missing rows multiply a branch
        # by their number of choices unless an ancestor still needs them.
        sx = _choices(scope & ~(left[0] | keep), state)
        sy = _choices(scope & ~(right[0] | keep), state)
        if op == "-":
            sy = -sy
        if not keep:
            return x * sx + y * sy
        out = _scale(x, sx) if need_left else ({0: x * sx} if x else {})
        if not need_right:
            return _emit(out, 0, y * sy, 0, state)
        for key, coeff in y.items():
            _emit(out, key, coeff * sy, 0, state)
        return out

    if not need_left:
        return _scale(y, x) if need_right else x * y
    if not need_right:
        return _scale(x, y)
    close = shared & ~keep
    out = {} if keep else 0
    for a, ca in x.items():
        for b, cb in y.items():
            out = _emit(out, a + b, ca * cb, close, state)
    return out


def solve(tables, expr):
    if not all(tables):
        return 0
    root = _plan(expr, tables)
    if not root[0]:
        return root[2] * prod(map(len, tables))
    if type(root[1]) is int:
        # A single monomial uses each local sum once. Skip all cache setup.
        _, key, answer = root
        for rows in tables:
            powers = key & 0xfffffff
            answer *= _moment(rows, powers) if powers else len(rows)
            if not answer:
                return 0
            key >>= 28
        return answer

    # A zero exponent on every field means one constant per physical row.
    state = tuple((rows, {0: len(rows)}) for rows in tables)
    unused = ((1 << len(tables)) - 1) ^ root[0]
    return _reduce(root, 0, state) * _choices(unused, state)
