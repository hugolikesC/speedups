"""Integer interval sums with exact branch runs and symmetric sampling."""


def _runs(node, lo, hi):
    """Return (exclusive end, chosen arm) pairs, with no empty runs."""
    _, op, a, b, c, yes, no = node
    equal = op == "==" or op == "!="
    if op in (">", ">=", "!="):
        yes, no = no, yes
    if op in ("<", ">="):
        c += 1
    # Select yes at zeros for equality, or on the nonpositive set otherwise.
    if not a:
        if not b:
            keep = c == 0 if equal else c <= 0
            return ((hi, yes if keep else no),)
        if equal:
            first, rem = divmod(-c, b)
            if rem or first < lo or first >= hi:
                return ((hi, no),)
            last = first
        elif b > 0:
            first, last = lo, min(hi - 1, -c // b)
        else:
            first, last = max(lo, -(c // b)), hi - 1
        if last < first:
            return ((hi, no),)
    else:
        if a < 0:
            a, b, c = -a, -b, -c
            if not equal:
                c += 1
                yes, no = no, yes

        # The first nonnegative forward difference locates the minimum.
        bottom = max(lo, min(hi - 1, -((a + b) // (2 * a))))
        minimum = (a * bottom + b) * bottom + c
        if minimum > 0:
            return ((hi, no),)
        if minimum == 0:
            first = last = bottom
            if bottom + 1 < hi and a * (2 * bottom + 1) + b == 0:
                last += 1
        elif equal:
            # A negative minimum gives a positive discriminant. Test for
            # a perfect square by descending integer Newton iteration.
            disc = b * b - 4 * a * c
            root = 1 << ((disc.bit_length() + 1) // 2)
            while True:
                smaller = (root + disc // root) // 2
                if smaller >= root:
                    break
                root = smaller
            if root * root != disc:
                return ((hi, no),)
            first, r1 = divmod(-b - root, 2 * a)
            last, r2 = divmod(-b + root, 2 * a)
            if r1 or not lo <= first < hi:
                if r2 or not lo <= last < hi:
                    return ((hi, no),)
                first = last
            elif r2 or not lo <= last < hi:
                last = first
        else:
            first, last = lo, hi - 1
            if (a * lo + b) * lo + c > 0:
                # Only bisect a side whose endpoints disagree.
                outside, first = lo, bottom
                while first - outside > 1:
                    mid = (outside + first) // 2
                    if (a * mid + b) * mid + c > 0:
                        outside = mid
                    else:
                        first = mid
            if (a * last + b) * last + c > 0:
                last, outside = bottom, last
                while outside - last > 1:
                    mid = (last + outside) // 2
                    if (a * mid + b) * mid + c > 0:
                        outside = mid
                    else:
                        last = mid

    runs = []
    if first > lo:
        runs.append((first, no))
    if equal and last > first + 1:
        runs.append((first + 1, yes))
        runs.append((last, no))
    runs.append((last + 1, yes))
    if last + 1 < hi:
        runs.append((hi, no))
    return runs


def _degree(node, lo, hi, cuts):
    """Visit only reachable arms and record changes inside a product."""
    if type(node) is int:
        return 0
    if node == "x":
        return 1
    if node[0] == "if":
        degree = 0
        for end, child in _runs(node, lo, hi):
            if end < hi:
                cuts.add(end)
            degree = max(degree, _degree(child, lo, end, cuts))
            lo = end
        return degree
    d = _degree(node[1], lo, hi, cuts)
    e = _degree(node[2], lo, hi, cuts)
    return d + e if node[0] == "*" else max(d, e)


def _value(node, x):
    while type(node) is tuple and node[0] == "if":
        _, op, a, b, c, yes, no = node
        v = (a * x + b) * x + c
        if v > 0:
            take = op in (">", ">=", "!=")
        elif v < 0:
            take = op in ("<", "<=", "!=")
        else:
            take = op in ("==", "<=", ">=")
        node = yes if take else no
    if type(node) is int:
        return node
    if node == "x":
        return x
    op, left, right = node
    p = _value(left, x)
    q = _value(right, x)
    if op == "*":
        return p * q
    if op == "+":
        return p + q
    return p - q


def _integrate(node, lo, hi, degree):
    length = hi - lo
    if not degree or length == 1:
        return length * _value(node, lo)
    if degree == 1:
        if length & 1:
            return length * _value(node, lo + length // 2)
        return length // 2 * (_value(node, lo) + _value(node, hi - 1))

    if degree == 2 and length > 3:
        # Sum the three Lagrange basis functions on nodes 0, 1 and length-1.
        return length * ((5 - length) * _value(node, lo)
                         + (length - 1) * _value(node, lo + 1)
                         + 2 * _value(node, hi - 1)) // 6

    # The reflected pair is a polynomial of degree <= degree//2 in
    # q(j) = j*(length-1-j). Its nodes are distinct on the left half.
    width = degree // 2 + 1
    if length <= 2 * width:
        return sum(_value(node, x) for x in range(lo, hi))
    row = [_value(node, lo + j) + _value(node, hi - 1 - j) for j in range(width)]
    if width == 2:
        return length * (6 * row[0] + (length - 1) * (row[1] - row[0])) // 12

    # Each divided difference is integral. The k-th Newton basis has
    # sum (k!)^2 * C(length,2 * k+1) over the whole range.
    weight = length
    total = row[0] * weight
    for k in range(1, width):
        for j in range(width - k):
            gap = k * (length - 1 - 2 * j - k)
            row[j] = (row[j + 1] - row[j]) // gap
        weight = weight * k * (length - 2 * k + 1) * (length - 2 * k) // (4 * k + 2)
        total += weight * row[0]
    return total // 2


def _total(node, lo, hi):
    if type(node) is int:
        return node * (hi - lo)
    if node == "x":
        return (lo + hi - 1) * (hi - lo) // 2
    op = node[0]
    if op == "if":
        total = 0
        for end, child in _runs(node, lo, hi):
            total += _total(child, lo, end)
            lo = end
        return total
    p, q = node[1], node[2]
    if op == "+":
        return _total(p, lo, hi) + _total(q, lo, hi)
    if op == "-":
        return _total(p, lo, hi) - _total(q, lo, hi)
    if type(p) is int:
        return p * _total(q, lo, hi) if p else 0
    if type(q) is int:
        return q * _total(p, lo, hi) if q else 0

    # A conditional factor often selects a scalar. Expose it before
    # gathering any boundaries in the other factor.
    if q[0] == "if":
        p, q = q, p
    if p[0] == "if":
        total = 0
        for end, child in _runs(p, lo, hi):
            total += _total(("*", child, q), lo, end)
            lo = end
        return total

    cuts = set()
    degree = _degree(node, lo, hi, cuts)
    if not cuts:
        return _integrate(node, lo, hi, degree)
    total = 0
    for end in sorted(cuts):
        total += _integrate(node, lo, end, degree)
        lo = end
    return total + _integrate(node, lo, hi, degree)


def solve(n, expr):
    if n <= 3:
        return sum(_value(expr, x) for x in range(n))
    return _total(expr, 0, n)
