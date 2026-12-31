"""Short integer sums with a scalar representation for constant charges."""


def _column(node, xs, last):
    if type(node) is int:
        return node
    if node == "x":
        return xs if last else 0

    op = node[0]
    if op == "if":
        _, test, a, b, c, yes, no = node
        # Reduce to equality or <= 0 over integers, swapping complements.
        if test == "<" or test == ">=":
            c += 1
        if test in (">", ">=", "!="):
            yes, no = no, yes
        equality = test in ("==", "!=")

        low = c
        high = (a * last + b) * last + c
        if high < low:
            low, high = high, low
        if a and last > 1:
            # Nearest integer to the vertex, with either tie equally good.
            k = (a - b) // (2 * a)
            if 0 < k < last:
                extreme = (a * k + b) * k + c
                if a > 0:
                    low = extreme
                else:
                    high = extreme

        if low > 0 or (equality and high < 0):
            return _column(no, xs, last)
        if high <= 0 and (not equality or low == 0):
            return _column(yes, xs, last)

        # Straddling zero does not guarantee an integral root.
        if equality:
            selected = [x for x in xs if (a * x + b) * x + c == 0]
            if not selected:
                return _column(no, xs, last)
        else:
            selected = [x for x in xs if (a * x + b) * x + c <= 0]

        p = _column(yes, xs, last)
        q = _column(no, xs, last)
        if p == q:
            return p
        # Child lists are private to this evaluation. Only the range is shared.
        if type(q) is int:
            values = [q] * (last + 1)
        else:
            values = list(xs) if q is xs else q
        if type(p) is int:
            for x in selected:
                values[x] = p
        else:
            for x in selected:
                values[x] = p[x]
    else:
        p = _column(node[1], xs, last)
        if op == "*" and p == 0:
            return 0
        q = _column(node[2], xs, last)
        if type(p) is int and type(q) is int:
            return p * q if op == "*" else p + q if op == "+" else p - q
        if op == "-" and p == q:
            return 0
        if op == "*" and q == 0:
            return 0

        if type(q) is int and op != "-":
            p, q = q, p
        if type(p) is int:
            if op == "*":
                if p == 1:
                    return q
                values = [p * v for v in q]
            elif op == "+":
                if p == 0:
                    return q
                values = [p + v for v in q]
            else:
                values = [p - v for v in q]
        elif type(q) is int:
            values = [v - q for v in p]
        elif op == "*":
            values = [u * v for u, v in zip(p, q)]
        elif op == "+":
            values = [u + v for u, v in zip(p, q)]
        else:
            values = [u - v for u, v in zip(p, q)]

    first = values[0]
    return first if values.count(first) > last else values


def solve(n, expr):
    if not n:
        return 0
    if type(expr) is int:
        return n * expr
    if expr == "x":
        return n * (n - 1) // 2
    result = _column(expr, range(n), n - 1)
    return n * result if type(result) is int else sum(result)
