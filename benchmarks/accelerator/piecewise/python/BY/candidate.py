"""Sum stable intervals using local forward differences."""

from math import comb, isqrt


def _branch(node, x, stop):
    """Choose a branch and find its first possible change after x."""
    _, rel, a, b, c, yes, no = node
    # Recenter the test at x. The new argument is a nonnegative offset.
    c = (a * x + b) * x + c
    b += 2 * a * x

    if rel == "==" or rel == "!=":
        if rel == "!=":
            yes, no = no, yes
        if c == 0:
            if not a and not b:
                return yes, stop
            # The next offset may be a second, adjacent root.
            return yes, min(stop, x + (2 if a + b == 0 else 1))
        if stop == x + 1:
            return no, stop
        if not a:
            if b:
                t, rem = divmod(-c, b)
                if not rem and t > 0:
                    return no, min(stop, x + t)
            return no, stop
        if a < 0:
            a, b, c = -a, -b, -c
        disc = b * b - 4 * a * c
        if disc >= 0:
            s = isqrt(disc)
            if s * s == disc:
                for numerator in (-b - s, -b + s):
                    t, rem = divmod(numerator, 2 * a)
                    if not rem and t > 0:
                        return no, min(stop, x + t)
        return no, stop

    # Reduce the next change to finding the first nonpositive value
    # of a polynomial with a strictly positive constant.
    if rel == ">" or rel == ">=":
        yes, no = no, yes
    if rel == "<" or rel == ">=":
        c += 1
    if c <= 0:
        a, b, c = -a, -b, 1 - c
        chosen = yes
    else:
        chosen = no

    if stop == x + 1:
        return chosen, stop
    if not a:
        if b >= 0:
            return chosen, stop
        t = 1 + (c - 1) // (-b)
    elif a < 0:
        # The unique positive root rounds up. ceil(sqrt(D))-1 = isqrt(D-1).
        t = 1 + (b + isqrt(b * b - 4 * a * c - 1)) // (-2 * a)
    else:
        if a + b >= 0:
            return chosen, stop
        disc = b * b - 4 * a * c
        if disc < 0:
            return chosen, stop
        s = isqrt(disc)
        t = -((b + s) // (2 * a))
        if 2 * a * t + b > s:
            return chosen, stop
    return chosen, min(stop, x + t)


def _multiply(u, v, width):
    """Multiply two owned difference vectors at a common origin."""
    if len(u) > len(v):
        u, v = v, u
    if len(u) == 1:
        scale = u[0]
        if not scale:
            return u
        if scale != 1:
            for j in range(len(v)):
                v[j] *= scale
        return v

    size = min(width, len(u) + len(v) - 1)
    if len(u) == 2:
        base, step = u
        if size > len(v):
            v.append(0)
        for j in range(size - 1, 0, -1):
            v[j] = base * v[j] + j * step * (v[j] + v[j - 1])
        v[0] *= base
        return v

    # At iteration i, v[j] is the jth difference at offset i.
    out = [0] * size
    for i, term in enumerate(u):
        if term:
            for j in range(min(len(v), size - i)):
                out[i + j] += comb(i + j, i) * term * v[j]
        if i + 1 < len(u):
            for j in range(min(len(v) - 1, size - i - 1)):
                v[j] += v[j + 1]
    return out


def _run(tree, x, stop):
    """Return the exclusive end and forward differences based at x."""
    while type(tree) is tuple and tree[0] == "if":
        tree, stop = _branch(tree, x, stop)
    if type(tree) is int:
        return stop, [tree]
    if tree == "x":
        return stop, [x] if stop == x + 1 else [x, 1]

    op, first, second = tree
    stop, u = _run(first, x, stop)
    if op == "*" and len(u) == 1 and u[0] == 0:
        return stop, u
    stop, v = _run(second, x, stop)
    width = stop - x
    # Higher differences cannot contribute on this short common run.
    if len(u) > width:
        del u[width:]
    if op == "*":
        u = _multiply(u, v, width)
    else:
        if len(u) < len(v):
            u.extend([0] * (len(v) - len(u)))
        if op == "+":
            for j, value in enumerate(v):
                u[j] += value
        else:
            for j, value in enumerate(v):
                u[j] -= value
    while len(u) > 1 and not u[-1]:
        u.pop()
    return stop, u


def solve(n, expr):
    if not n:
        return 0
    if type(expr) is int:
        return n * expr
    if expr == "x":
        return n * (n - 1) // 2
    # Independent summands need not agree on their change points.
    if expr[0] == "+":
        return solve(n, expr[1]) + solve(n, expr[2])
    if expr[0] == "-":
        return solve(n, expr[1]) - solve(n, expr[2])

    total = x = 0
    while x < n:
        stop, diffs = _run(expr, x, n)
        width = stop - x
        weight = width
        total += diffs[0] * width
        for j in range(1, len(diffs)):
            weight = weight * (width - j) // (j + 1)
            total += weight * diffs[j]
        x = stop
    return total
