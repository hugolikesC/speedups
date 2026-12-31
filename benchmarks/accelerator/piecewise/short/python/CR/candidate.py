"""Exact totals for a validated tree on zero through sixteen indices."""


def _point(node, x):
    # Only compound nodes enter here. Follow conditionals in the same frame.
    while node[0] == "if":
        _, relation, a, b, c, yes, no = node
        v = (a * x + b) * x + c
        if v < 0:
            take = relation in ("<", "<=", "!=")
        elif v > 0:
            take = relation in (">", ">=", "!=")
        else:
            take = relation in ("==", "<=", ">=")
        node = yes if take else no
        if type(node) is not tuple:
            return x if node == "x" else node

    op, left, right = node
    if type(left) is tuple:
        left = _point(left, x)
    elif left == "x":
        left = x
    if op == "*" and not left:
        return 0
    if type(right) is tuple:
        right = _point(right, x)
    elif right == "x":
        right = x
    if op == "*":
        return left * right
    return left + right if op == "+" else left - right


def solve(n, expr):
    if not n:
        return 0
    if type(expr) is int:
        return n * expr
    if expr == "x":
        return n * (n - 1) // 2
    if n == 1:
        return _point(expr, 0)

    op = expr[0]
    if op == "+":
        return solve(n, expr[1]) + solve(n, expr[2])
    if op == "-":
        return solve(n, expr[1]) - solve(n, expr[2])
    if op == "*":
        left, right = expr[1], expr[2]
        if type(left) is int:
            return left * solve(n, right) if left else 0
        if type(right) is int:
            return right * solve(n, left) if right else 0
        if left == "x" and right == "x":
            return n * (n - 1) * (2 * n - 1) // 6

    total = x = 0
    while x < n:
        total += _point(expr, x)
        x += 1
    return total
