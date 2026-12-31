"""Exact short totals with scalar, quadratic and pointwise representations."""


def _values(value, n):
    if type(value) is list:
        return value
    if type(value) is int:
        return [value] * n
    c, b, a = value
    if not a:
        return range(c, c + b * n, b) if b else [c] * n
    return [(a * x + b) * x + c for x in range(n)]


def _fold(node, n):
    while type(node) is tuple:
        op = node[0]
        if op != "if":
            left = _fold(node[1], n)
            if op == "*" and left == 0:
                return 0
            right = _fold(node[2], n)
            if type(left) is int and type(right) is int:
                if op == "*":
                    return left * right
                return left + right if op == "+" else left - right

            if type(left) is not list and type(right) is not list:
                p, q, r = (left, 0, 0) if type(left) is int else left
                u, v, w = (right, 0, 0) if type(right) is int else right
                if op == "+":
                    return p + u, q + v, r + w
                if op == "-":
                    return p - u, q - v, r - w
                # A quadratic factor may only multiply a constant here.
                if not (r and (v or w) or w and q):
                    return p * u, p * v + q * u, p * w + q * v + r * u

            pairs = zip(_values(left, n), _values(right, n))
            if op == "*":
                return [x * y for x, y in pairs]
            if op == "+":
                return [x + y for x, y in pairs]
            return [x - y for x, y in pairs]

        _, test, a, b, c, yes, no = node
        if n == 1 or not (a or b):
            if not c:
                selected = test in ("==", "<=", ">=")
            elif c > 0:
                selected = test in ("!=", ">", ">=")
            else:
                selected = test in ("!=", "<", "<=")
            node = yes if selected else no
            continue

        # Reduce the test to equality or a nonnegative integer comparison.
        equality = test == "==" or test == "!="
        if equality:
            if test == "!=":
                yes, no = no, yes
        else:
            if test[0] == "<":
                a, b, c = -a, -b, -c
            if len(test) == 1:
                c -= 1

        last = n - 1
        end = (a * last + b) * last + c
        low, high = (c, end) if c <= end else (end, c)
        if a:
            # Nearest integer to the vertex, with half ties rounded up.
            k = (a - b) // (2 * a)
            if 0 < k < last:
                value = (a * k + b) * k + c
                if a > 0:
                    low = value
                else:
                    high = value

        if high < 0 or (equality and low > 0):
            node = no
        elif low >= 0 and (not equality or high == 0):
            node = yes
        elif equality:
            # Straddling zero need not imply an integral root.
            roots = [x for x in range(n) if (a * x + b) * x + c == 0]
            if not roots:
                node = no
                continue
            result = _values(_fold(no, n), n)
            if type(result) is range:
                result = list(result)
            matches = _values(_fold(yes, n), n)
            for x in roots:
                result[x] = matches[x]
            return result
        else:
            if type(yes) is int and type(no) is int:
                return [yes if (a * x + b) * x + c >= 0 else no for x in range(n)]
            hit = _values(_fold(yes, n), n)
            miss = _values(_fold(no, n), n)
            return [hit[x] if (a * x + b) * x + c >= 0 else miss[x]
                    for x in range(n)]
    if type(node) is int:
        return node
    return (0, 1, 0) if n > 1 else 0


def solve(n, expr):
    if not n:
        return 0
    result = _fold(expr, n)
    if type(result) is int:
        return n * result
    if type(result) is list:
        return sum(result)
    c, b, a = result
    t = n * (n - 1) // 2
    return n * c + b * t + a * t * (2 * n - 1) // 3
