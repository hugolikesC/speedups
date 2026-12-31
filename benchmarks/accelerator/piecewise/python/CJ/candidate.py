"""Exact sums of integer expressions with quadratic guards."""

from math import isqrt


def _point(tree, x):
    """Evaluate one index directly, without constructing any intervals."""
    while type(tree) is tuple:
        op = tree[0]
        if op != "if":
            left = _point(tree[1], x)
            right = _point(tree[2], x)
            if op == "+":
                return left + right
            if op == "-":
                return left - right
            return left * right
        _, test, a, b, c, yes, no = tree
        v = (a * x + b) * x + c
        if v < 0:
            take = test in ("<", "<=", "!=")
        elif v > 0:
            take = test in (">", ">=", "!=")
        else:
            take = test in ("==", "<=", ">=")
        tree = yes if take else no
    return x if tree == "x" else tree


def _choose(tree, x, stop):
    """Select the branch at x and a safe exclusive end for this choice."""
    _, test, a, b, c, yes, no = tree
    equal = test in ("==", "!=")
    if test in ("!=", ">", ">="):
        yes, no = no, yes
    # The surviving tests are equality, <= and <. For integers P < 0
    # is P + 1 <= 0. A negative leading term is handled by complementing.
    if test in ("<", ">="):
        c += 1
    if (a or b) < 0:
        a, b, c = -a, -b, -c
        if not equal:
            c += 1
            yes, no = no, yes

    if not a:
        if not b:
            take = c == 0 if equal else c <= 0
            return (yes if take else no), stop
        if equal:
            root, rem = divmod(-c, b)
            if rem or root < x:
                return no, stop
            if root == x:
                return yes, x + 1
            return no, min(stop, root)
        end = (-c) // b + 1
        if x < end:
            return yes, min(stop, end)
        return no, stop

    # 4aP(x) = (2ax+b)^2 - disc. The left square has an integer base.
    disc = b * b - 4 * a * c
    if disc < 0:
        return no, stop
    s = isqrt(disc)
    den = 2 * a
    if equal:
        if s * s == disc:
            for num in (-b - s, -b + s):
                root, rem = divmod(num, den)
                if not rem and root >= x:
                    if root == x:
                        return yes, x + 1
                    return no, min(root, stop)
        return no, stop
    first = -((b + s) // den)
    end = (s - b) // den + 1
    if first >= end or x >= end:
        return no, stop
    if x < first:
        return no, min(stop, first)
    return yes, min(stop, end)


def _active(tree, x, stop):
    """Reduce just the live branches, passing shorter spans to siblings."""
    while type(tree) is tuple:
        if stop == x + 1:
            return _point(tree, x), 0, stop
        op = tree[0]
        if op == "if":
            tree, stop = _choose(tree, x, stop)
            continue
        left, dl, stop = _active(tree[1], x, stop)
        if op == "*" and left == 0:
            return 0, 0, stop
        right, dr, stop = _active(tree[2], x, stop)
        if not dl and not dr:
            if op == "+":
                return left + right, 0, stop
            if op == "-":
                return left - right, 0, stop
            return left * right, 0, stop
        if op == "*":
            if right == 0:
                return 0, 0, stop
            if left == 1:
                return right, dr, stop
            if right == 1:
                return left, dl, stop
            degree = dl + dr
        else:
            if right == 0:
                return left, dl, stop
            if op == "+" and left == 0:
                return right, dr, stop
            if op == "-" and left == right:
                return 0, 0, stop
            degree = max(dl, dr)
        if left is not tree[1] or right is not tree[2]:
            tree = (op, left, right)
        return tree, degree, stop
    return tree, int(tree == "x"), stop


def _span(tree, degree, x, stop):
    length = stop - x
    if not degree:
        return tree * length
    if tree == "x":
        return (x + stop - 1) * length // 2
    if length == 1:
        return _point(tree, x)
    if degree == 1:
        return (_point(tree, x) + _point(tree, stop - 1)) * length // 2
    if length <= degree + 1:
        return sum(_point(tree, i) for i in range(x, stop))

    # The sum of the j-th Newton basis term is binomial(length, j+1).
    values = [_point(tree, x + j) for j in range(degree + 1)]
    weight = length
    total = weight * values[0]
    for j in range(1, degree + 1):
        for i in range(degree + 1 - j):
            values[i] = values[i + 1] - values[i]
        weight = weight * (length - j) // (j + 1)
        total += weight * values[0]
    return total


def _total(tree, x, stop):
    if stop == x + 1:
        return _point(tree, x)
    if type(tree) is int:
        return tree * (stop - x)
    if tree == "x":
        return (x + stop - 1) * (stop - x) // 2
    op = tree[0]
    # Independent addends do not force one another to split at their cuts.
    if op == "+":
        return _total(tree[1], x, stop) + _total(tree[2], x, stop)
    if op == "-":
        if tree[1] is tree[2]:
            return 0
        return _total(tree[1], x, stop) - _total(tree[2], x, stop)
    if op == "*":
        if type(tree[1]) is int:
            return tree[1] * _total(tree[2], x, stop) if tree[1] else 0
        if type(tree[2]) is int:
            return tree[2] * _total(tree[1], x, stop) if tree[2] else 0
    total = 0
    if op == "if":
        while x < stop:
            selected, end = _choose(tree, x, stop)
            total += _total(selected, x, end)
            x = end
    else:
        while x < stop:
            part, degree, end = _active(tree, x, stop)
            total += _span(part, degree, x, end)
            x = end
    return total


def solve(n, expr):
    """Return the sum of expr at indices 0 through n-1."""
    if n == 0:
        return 0
    if n == 2:
        return _point(expr, 0) + _point(expr, 1)
    return _total(expr, 0, n)
