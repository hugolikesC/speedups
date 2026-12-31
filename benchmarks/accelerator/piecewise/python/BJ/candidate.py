"""Sweep exact predicate transitions and update packed polynomial values."""

from math import isqrt
from operator import add, eq, ge, gt, le, lt, mul, ne, sub


_COMPARE = {"<": lt, "<=": le, "==": eq, "!=": ne, ">": gt, ">=": ge}
_REVERSE = {"<": ">", "<=": ">=", "==": "==", "!=": "!=", ">": "<", ">=": "<="}
_ARITH = {"+": add, "-": sub, "*": mul}


def _switches(n, relation, a, b, c):
    """The indices in (0, n) where this predicate changes truth value."""
    if not a and not b:
        return ()
    if a < 0 or (not a and b < 0):
        a, b, c = -a, -b, -c
        relation = _REVERSE[relation]

    if relation in ("==", "!="):
        if a:
            disc = b * b - 4 * a * c
            if disc < 0:
                return ()
            s = isqrt(disc)
            if s * s != disc:
                return ()
            numerators = (-b - s, -b + s) if s else (-b,)
            denominator = 2 * a
        else:
            numerators, denominator = (-c,), b
        cuts = set()
        for numerator in numerators:
            x, remainder = divmod(numerator, denominator)
            if not remainder and 0 <= x < n:
                # Adjacent integer roots share a boundary and cancel it.
                cuts.symmetric_difference_update((x, x + 1))
        cuts.discard(0)
        cuts.discard(n)
        return cuts

    # A predicate and its complement have identical switch points.
    strict = relation in ("<", ">=")
    if a:
        # For strict comparison, an integer square must be at most D-1.
        limit = b * b - 4 * a * c - strict
        if limit < 0:
            return ()
        s = isqrt(limit)
        start = -((b + s) // (2 * a))
        stop = (s - b) // (2 * a) + 1
    else:
        start = 0
        stop = (-c - strict) // b + 1
    if stop <= start:
        return ()
    return tuple(x for x in (start, stop) if 0 < x < n)


class _Cell:
    __slots__ = ("value", "parent", "op", "left", "right")

    def __init__(self, value, op=None, left=None, right=None):
        self.value = value
        self.parent = -1
        self.op = op
        self.left = left
        self.right = right

    def read(self):
        if self.op is None:
            return self.left.value
        return self.op(self.left.value, self.right.value)


def _plan(tree, n, cells, schedule):
    """Build in postorder and bound the sum of absolute coefficients."""
    if type(tree) is int:
        cell = _Cell(tree)
        cells.append(cell)
        return cell, abs(tree)
    if tree == "x":
        cell = _Cell(None)
        cells.append(cell)
        return cell, 1

    tag = tree[0]
    if tag == "if":
        _, relation, a, b, c, left, right = tree
        cuts = _switches(n, relation, a, b, c)
        if not _COMPARE[relation](c, 0):
            left, right = right, left
        if not cuts:
            return _plan(left, n, cells, schedule)
        op = None
    else:
        _, left, right = tree
        op = _ARITH[tag]

    first, u = _plan(left, n, cells, schedule)
    second, v = _plan(right, n, cells, schedule)
    first.parent = second.parent = len(cells)
    cell = _Cell(None, op, first, second)
    cells.append(cell)
    if op is None:
        for x in cuts:
            schedule.setdefault(x, []).append(cell)
        return cell, max(u, v)
    return cell, u * v if op is mul else u + v


def _prefix(code, n, shift, half):
    """Sum a packed polynomial on [0,n) by extracting signed digits."""
    if -half < code < half:
        return code * n
    c = [0] * 9
    size = 0
    while code:
        upper = (code + half) >> shift
        c[size] = code - (upper << shift)
        size += 1
        code = upper

    # Factored sums of powers through degree eight, with u = n(n-1).
    u = n * (n - 1)
    t = u // 2
    result = c[0] * n + c[1] * t
    if size <= 2:
        return result
    squares = u * (2 * n - 1) // 6
    cubes = t * t
    result += c[2] * squares + c[3] * cubes
    if size <= 4:
        return result
    result += c[4] * (squares * (3 * u - 1) // 5)
    result += c[5] * (cubes * (2 * u - 1) // 3)
    if size <= 6:
        return result
    result += c[6] * (squares * (3 * u * (u - 1) + 1) // 7)
    result += c[7] * (cubes * ((3 * u - 4) * u + 2) // 6)
    result += c[8] * (squares * (((5 * u - 10) * u + 9) * u - 3) // 15)
    return result


def _point(tree, x):
    if type(tree) is int:
        return tree
    if tree == "x":
        return x
    if tree[0] == "if":
        _, relation, a, b, c, yes, no = tree
        return _point(yes if _COMPARE[relation]((a * x + b) * x + c, 0) else no, x)
    op, left, right = tree
    return _ARITH[op](_point(left, x), _point(right, x))


def solve(n, expr):
    if not n:
        return 0
    if type(expr) is int:
        return n * expr
    if expr == "x":
        return n * (n - 1) // 2
    if n <= 3:
        return sum(_point(expr, x) for x in range(n))

    cells = []
    schedule = {}
    root, norm = _plan(expr, n, cells, schedule)
    if not norm:
        return 0
    # One extra sign bit and one bit for the difference of two answers.
    shift = norm.bit_length() + 2
    base = 1 << shift
    half = base >> 1
    for cell in cells:
        if cell.left is not None:
            cell.value = cell.read()
        elif cell.value is None:
            cell.value = base

    correction = 0
    for x in sorted(schedule):
        old = root.value
        for gate in schedule[x]:
            gate.left, gate.right = gate.right, gate.left
            cell = gate
            while True:
                updated = cell.read()
                if updated == cell.value:
                    break
                cell.value = updated
                if cell.parent < 0:
                    break
                cell = cells[cell.parent]
        if root.value != old:
            correction += _prefix(old - root.value, x, shift, half)
    return correction + _prefix(root.value, n, shift, half)
