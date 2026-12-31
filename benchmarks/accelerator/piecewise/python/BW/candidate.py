"""Sum signed charges over runs certified by the active branch decisions."""

from math import isqrt


def _stay(a, b, c, length):
    # At t=0 the active branch is described by a*t*t + b*t + c >= 0.
    # Return the first failing positive integer, capped by length.
    if not a:
        return length if b >= 0 else min(length, c // -b + 1)
    if a < 0:
        last = length - 1
        if (a * last + b) * last + c >= 0:
            return length
        # A concave polynomial starting nonnegative exits at the right root.
        return 1 + (b + isqrt(b * b - 4 * a * c)) // (-2 * a)
    if b >= 0:
        return length
    # A convex polynomial can dip below zero and recover. Find the first
    # integer in the closed set a*t*t + b*t + (c+1) <= 0, if one exists.
    disc = b * b - 4 * a * (c + 1)
    if disc < 0:
        return length
    radius = isqrt(disc)
    first = -((b + radius) // (2 * a))
    if first < length and first <= (radius - b) // (2 * a):
        return first
    return length


def _same_zero(a, b, c, length):
    # Equality and inequality to zero have exactly the same change points.
    if not a and not b:
        return length
    if not c:
        # A second consecutive zero is possible, a third is not.
        return min(2, length) if a + b == 0 else 1
    if not a:
        root, rem = divmod(-c, b)
        return root if not rem and 0 < root < length else length
    disc = b * b - 4 * a * c
    if disc < 0:
        return length
    s = isqrt(disc)
    if s * s != disc:
        return length
    for numerator in (-b - s, -b + s):
        root, rem = divmod(numerator, 2 * a)
        if not rem and 0 < root < length:
            length = root
    return length


def _piece(node, x, length):
    # Return the first three coefficients in t, the active degree bound,
    # and the number of consecutive positions certified from x.
    while type(node) is tuple and node[0] == "if":
        _, test, a, b, c, yes, no = node
        if x:
            c += (a * x + b) * x
            b += 2 * a * x
        if test == "==" or test == "!=":
            node = yes if (c == 0) == (test == "==") else no
            length = _same_zero(a, b, c, length)
        else:
            if test[0] == "<":
                a, b, c = -a, -b, -c
            if len(test) == 1:
                c -= 1
            if c < 0:
                # On integers the complement of Q >= 0 is -Q-1 >= 0.
                node = no
                a, b, c = -a, -b, -c - 1
            else:
                node = yes
            length = _stay(a, b, c, length)
    if type(node) is int:
        return node, 0, 0, 0, length
    if node == "x":
        return x, 1, 0, 1, length
    op, left, right = node
    p, q, r, d, length = _piece(left, x, length)
    if op == "*" and not d and not p:
        # A zero factor makes changes in the other factor immaterial.
        return 0, 0, 0, 0, length
    u, v, w, e, length = _piece(right, x, length)
    if op == "+":
        return p + u, q + v, r + w, max(d, e), length
    if op == "-":
        return p - u, q - v, r - w, max(d, e), length
    if not d:
        return p * u, p * v, p * w, e, length
    if not e:
        if not u:
            return 0, 0, 0, 0, length
        return p * u, q * u, r * u, d, length
    return p * u, p * v + q * u, p * w + q * v + r * u, d + e, length


def _point(node, x):
    while type(node) is tuple and node[0] == "if":
        _, test, a, b, c, yes, no = node
        y = (a * x + b) * x + c
        if y < 0:
            choose = test in ("<", "<=", "!=")
        elif y > 0:
            choose = test in (">", ">=", "!=")
        else:
            choose = test in ("<=", "==", ">=")
        node = yes if choose else no
    if type(node) is int:
        return node
    if node == "x":
        return x
    op, left, right = node
    u = _point(left, x)
    v = _point(right, x)
    if op == "*":
        return u * v
    return u + v if op == "+" else u - v


def _higher(node, x, m, p, q, r, degree, triangle):
    # The omitted polynomial is t³ g(t). Interpolate g at consecutive
    # positive offsets only. For a short span, every missing term is zero
    # on the available integer offsets in the Newton basis.
    count = min(degree - 2, m - 1)
    first = _point(node, x + 1) - p - q - r
    if count == 1:
        return first * triangle * triangle
    second = (_point(node, x + 2) - p - 2 * q - 4 * r) // 8
    if count == 2:
        fourth = triangle * (2 * m - 1) * (6 * triangle - 1) // 15
        return (2 * first - second) * triangle * triangle + (second - first) * fourth

    row = [first, second]
    for t in range(3, count + 1):
        residual = _point(node, x + t) - p - t * (q + t * r)
        row.append(residual // (t * t * t))

    # For k starting at one, t*C(t-1,k-1) = k*C(t,k).
    # Multiply by t twice more, then sum the binomial basis over [0,m).
    # a, b and c track C(m,k+1), C(m,k+2) and C(m,k+3).
    a = triangle
    b = a * (m - 2) // 3
    c = b * (m - 3) // 4
    total = 0
    for k in range(1, count + 1):
        weight = k * (k * k * a + (k + 1) * ((2 * k + 1) * b + (k + 2) * c))
        total += weight * row[0]
        for i in range(count - k):
            row[i] = row[i + 1] - row[i]
        a, b, c = b, c, c * (m - k - 3) // (k + 4)
    return total


def solve(n, expr):
    if n < 2:
        return _point(expr, 0) if n else 0
    if n == 2:
        return _point(expr, 0) + _point(expr, 1)
    x = total = 0
    while x < n:
        p, q, r, degree, m = _piece(expr, x, n - x)
        total += m * p
        if degree and m > 1:
            triangle = m * (m - 1) // 2
            total += triangle * q
            if r:
                total += triangle * (2 * m - 1) * r // 3
            if degree > 2:
                total += _higher(expr, x, m, p, q, r, degree, triangle)
        x += m
    return total
