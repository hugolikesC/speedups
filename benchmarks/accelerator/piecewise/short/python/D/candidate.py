"""Exact one-shot totals for validated integer cost trees of length 0 to 16."""


def _at(node, x):
    while type(node) is tuple:
        op = node[0]
        if op == "if":
            _, test, a, b, v, yes, no = node
            if x:
                v += a + b if x == 1 else (a * x + b) * x
            if v < 0:
                match = test in ("<", "<=", "!=")
            elif v:
                match = test in (">", ">=", "!=")
            else:
                match = test in ("==", "<=", ">=")
            node = yes if match else no
            continue

        _, left, right = node
        if op == "*" and x < 2 and (left == "x" or right == "x"):
            if not x:
                return 0
            node = right if left == "x" else left
            continue
        if type(left) is not int:
            left = x if left == "x" else _at(left, x)
        if type(right) is not int:
            right = x if right == "x" else _at(right, x)
        return left + right if op == "+" else left - right if op == "-" else left * right
    return x if node == "x" else node


def solve(n, expr):
    if n < 2:
        return _at(expr, 0) if n else 0

    while type(expr) is tuple:
        op = expr[0]
        if op == "if":
            _, test, a, b, c, yes, no = expr
            negative = yes if test in ("<", "<=", "!=") else no
            positive = yes if test in (">", ">=", "!=") else no
            zero = yes if test in ("==", "<=", ">=") else no
            step = a + b
            if n == 2:
                first = negative if c < 0 else positive if c else zero
                v = c + step
                second = negative if v < 0 else positive if v else zero
                if first is second:
                    expr = first
                    continue
                lo = first if type(first) is int else _at(first, 0)
                hi = second if type(second) is int else _at(second, 1)
                return lo + hi

            # Successive values of a quadratic have constant second difference.
            change = a + a
            total = 0
            for x in range(n):
                arm = negative if c < 0 else positive if c else zero
                total += arm if type(arm) is int else _at(arm, x)
                c += step
                step += change
            return total

        _, left, right = expr
        if op == "+":
            return solve(n, left) + solve(n, right)
        if op == "-":
            return solve(n, left) - solve(n, right)
        if type(left) is int:
            return left * solve(n, right) if left else 0
        if type(right) is int:
            return right * solve(n, left) if right else 0

        # Multiplication by x removes position zero and preserves position one.
        if left == "x" or right == "x":
            child = right if left == "x" else left
            if n == 2:
                return _at(child, 1)
            if child == "x":
                return n * (n - 1) * (2 * n - 1) // 6
            total = _at(child, 1)
            for x in range(2, n):
                total += x * _at(child, x)
            return total

        # A general product needs aligned point values.
        if n == 2:
            return _at(left, 0) * _at(right, 0) + _at(left, 1) * _at(right, 1)
        total = 0
        for x in range(n):
            total += _at(expr, x)
        return total

    return n * (n - 1) // 2 if expr == "x" else n * expr
