"""Exact nested sums using sparse monomials and shared integer power sums."""


def _collect(node, units, out, key=0, weight=1):
    # Carry monomial factors down to the leaves. Only products of two
    # compound expressions need temporary polynomials.
    while type(node) is tuple:
        op = node[0]
        if op == "var":
            key += units[node[1]]
            break
        left, right = node[1], node[2]
        if op != "*":
            if op == "-" and left == right:
                return
            _collect(left, units, out, key, weight)
            if op == "-":
                weight = -weight
            node = right
        elif type(left) is int:
            weight *= left
            node = right
        elif type(right) is int:
            weight *= right
            node = left
        elif left[0] == "var":
            key += units[left[1]]
            node = right
        elif right[0] == "var":
            key += units[right[1]]
            node = left
        else:
            a = {}
            _collect(left, units, a, key, weight)
            if not a:
                return
            if len(a) == 1:
                (key, weight), = a.items()
                node = right
                continue
            b = {}
            _collect(right, units, b)
            for i, c in a.items():
                for j, v in b.items():
                    k = i + j
                    result = out.get(k, 0) + c * v
                    if result:
                        out[k] = result
                    else:
                        del out[k]
            return
    else:
        weight *= node
    if weight:
        result = out.get(key, 0) + weight
        if result:
            out[key] = result
        else:
            del out[key]


def _origin(node):
    if type(node) is int:
        return node
    if node[0] == "var":
        return 0
    left, right = _origin(node[1]), _origin(node[2])
    if node[0] == "+":
        return left + right
    if node[0] == "-":
        return left - right
    return left * right


def _moments(n, top):
    # Entry p is the sum of i**p over range(n). Use triangular and
    # square sums as common factors, extending only as far as requested.
    if not top:
        return (n,)
    t = n * (n - 1) // 2
    if top == 1:
        return n, t
    u = t * (2 * n - 1) // 3
    v = t * t
    sums = [n, t, u, v]
    if top >= 4:
        sums.append(u * (6 * t - 1) // 5)
    if top >= 5:
        sums.append(v * (4 * t - 1) // 3)
    if top >= 6:
        sums.append(u * (12 * v - 6 * t + 1) // 7)
    if top >= 7:
        sums.append(v * (6 * v - 4 * t + 1) // 3)
    if top >= 8:
        sums.append(u * ((40 * t - 40) * v + 18 * t - 3) // 15)
    if top >= 9:
        sums.append(v * ((16 * t - 20) * v + 12 * t - 3) // 5)
    return sums


def _rows(offset):
    # Row p contains (degree, coefficient) for 2520 * S_p(x + offset).
    # S_p(0) = 0 and S_p(x + 1) - S_p(x) = x**p. A dependent axis
    # always has at least one outer loop, hence p <= 8.
    if offset == 0:
        return (
            ((1, 2520),),
            ((1, -1260), (2, 1260)),
            ((1, 420), (2, -1260), (3, 840)),
            ((2, 630), (3, -1260), (4, 630)),
            ((1, -84), (3, 840), (4, -1260), (5, 504)),
            ((2, -210), (4, 1050), (5, -1260), (6, 420)),
            ((1, 60), (3, -420), (5, 1260), (6, -1260), (7, 360)),
            ((2, 210), (4, -735), (6, 1470), (7, -1260), (8, 315)),
            ((1, -84), (3, 560), (5, -1176), (7, 1680), (8, -1260), (9, 280)),
        )
    if offset == 1:
        return (
            ((0, 2520), (1, 2520)),
            ((1, 1260), (2, 1260)),
            ((1, 420), (2, 1260), (3, 840)),
            ((2, 630), (3, 1260), (4, 630)),
            ((1, -84), (3, 840), (4, 1260), (5, 504)),
            ((2, -210), (4, 1050), (5, 1260), (6, 420)),
            ((1, 60), (3, -420), (5, 1260), (6, 1260), (7, 360)),
            ((2, 210), (4, -735), (6, 1470), (7, 1260), (8, 315)),
            ((1, -84), (3, 560), (5, -1176), (7, 1680), (8, 1260), (9, 280)),
        )
    return (
        ((0, 5040), (1, 2520)),
        ((0, 2520), (1, 3780), (2, 1260)),
        ((0, 2520), (1, 5460), (2, 3780), (3, 840)),
        ((0, 2520), (1, 7560), (2, 8190), (3, 3780), (4, 630)),
        ((0, 2520), (1, 9996), (2, 15120), (3, 10920), (4, 3780), (5, 504)),
        ((0, 2520), (1, 12600), (2, 24990), (3, 25200), (4, 13650), (5, 3780), (6, 420)),
        ((0, 2520), (1, 15180), (2, 37800), (3, 49980), (4, 37800),
         (5, 16380), (6, 3780), (7, 360)),
        ((0, 2520), (1, 17640), (2, 53130), (3, 88200), (4, 87465),
         (5, 52920), (6, 19110), (7, 3780), (8, 315)),
        ((0, 2520), (1, 20076), (2, 70560), (3, 141680), (4, 176400),
         (5, 139944), (6, 70560), (7, 21840), (8, 3780), (9, 280)),
    )


def _affine(terms, bound):
    # Collect coefficients of the same power of the stop across all
    # monomials, then multiply by the sparse linear form using Horner.
    rows = _rows(0)
    top = max(k & 15 for k in terms) + 1
    layers = [{} for _ in range(top + 1)]
    for k, c in terms.items():
        base = k >> 4
        for power, factor in rows[k & 15]:
            layer = layers[power]
            layer[base] = layer.get(base, 0) + c * factor
    form = [(1 << (4 * j), v) for j, v in enumerate(bound[:0:-1]) if v]
    if bound[0]:
        form.append((0, bound[0]))
    acc = layers[top]
    for power in range(top - 1, -1, -1):
        layer = layers[power]
        for k, c in acc.items():
            if c:
                for unit, multiplier in form:
                    index = k + unit
                    layer[index] = layer.get(index, 0) + multiplier * c
        acc = layer
    return acc


def solve(bounds, expr):
    n = bounds[0][0]
    if not n or expr == 0:
        return 0
    last = len(bounds) - 1
    if n == 1:
        # As long as each constant is one the only prefix is all zeros.
        for row in bounds[1:]:
            if not row[0]:
                return 0
            if row[0] != 1:
                break
        else:
            return _origin(expr)
    if not last:
        if type(expr) is int:
            return n * expr
        if expr[0] == "var":
            return n * (n - 1) // 2
    elif last == 1 and type(expr) is int:
        a, b = bounds[1]
        return expr * n * (2 * a + b * (n - 1)) // 2
    # Four bits per exponent, with the innermost loop in the low bits.
    units = (65536, 4096, 256, 16, 1)[4 - last:]
    terms = {}
    _collect(expr, units, terms)
    scale = 1
    previous, sums = -1, ()
    for axis in range(last, 0, -1):
        if not terms:
            return 0
        bound = bounds[axis]
        offset, slopes = bound[0], bound[1:]
        count = axis - slopes.count(0)
        reduced = {}
        if not count:
            if not offset:
                return 0
            top = max(k & 15 for k in terms)
            if axis == 1:
                outer = max(terms) >> 4
                if n == offset:
                    top = max(top, outer)
                if offset != previous or len(sums) <= top:
                    sums = _moments(offset, top)
                outer_sums = sums if n == offset else _moments(n, outer)
                total = 0
                for k, c in terms.items():
                    total += c * outer_sums[k >> 4] * sums[k & 15]
                return total // scale
            if offset != previous or len(sums) <= top:
                previous, sums = offset, _moments(offset, top)
            for k, c in terms.items():
                if c:
                    base = k >> 4
                    reduced[base] = reduced.get(base, 0) + c * sums[k & 15]
        elif count == 1 and offset <= 2 and 1 in slopes:
            scale *= 2520
            rows = _rows(offset)
            if axis == 1:
                # Contract the last two axes without building a new map.
                top = max((k >> 4) + (k & 15) for k in terms) + 1
                if n != previous or len(sums) <= top:
                    sums = _moments(n, top)
                total = 0
                for k, c in terms.items():
                    base = k >> 4
                    for p, a in rows[k & 15]:
                        total += c * a * sums[base + p]
                return total // scale
            unit = 1 << (4 * (axis - 1 - slopes.index(1)))
            for k, c in terms.items():
                base = k >> 4
                for p, a in rows[k & 15]:
                    index = base + p * unit
                    reduced[index] = reduced.get(index, 0) + c * a
        else:
            scale *= 2520
            reduced = _affine(terms, bound)
        terms = reduced

    if not terms:
        return 0
    top = max(terms)
    if n != previous or len(sums) <= top:
        sums = _moments(n, top)
    total = 0
    for k, c in terms.items():
        total += c * sums[k]
    return total // scale
