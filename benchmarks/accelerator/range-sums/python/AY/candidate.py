"""Eliminate affine range bounds by exact sums of sparse polynomials."""


from math import comb


def _forms():
    # Entry k is the denominator and nonzero (exponent, numerator) pairs
    # for the sum of i**k over 0 <= i < n, as a polynomial in n.
    return (
        (1, ((1, 1),)),
        (2, ((2, 1), (1, -1))),
        (6, ((3, 2), (2, -3), (1, 1))),
        (4, ((4, 1), (3, -2), (2, 1))),
        (30, ((5, 6), (4, -15), (3, 10), (1, -1))),
        (12, ((6, 2), (5, -6), (4, 5), (2, -1))),
        (42, ((7, 6), (6, -21), (5, 21), (3, -7), (1, 1))),
        (24, ((8, 3), (7, -12), (6, 14), (4, -7), (2, 2))),
        (90, ((9, 10), (8, -45), (7, 60), (5, -42), (3, 20), (1, -3))),
        (20, ((10, 2), (9, -10), (8, 15), (6, -14), (4, 10), (2, -3))),
    )


def _collect(expr, fixed, result, code=0, scale=1):
    # Pack four bits per exponent. Total degree at most ten prevents carry.
    # Pass isolated factors down to their operands, building temporary
    # dictionaries only for products of two compound expressions.
    while type(expr) is tuple:
        op = expr[0]
        if op == "var":
            if expr[1] < fixed:
                return
            code += 1 << (4 * expr[1])
            break
        _, x, y = expr
        if op != "*":
            _collect(x, fixed, result, code, scale)
            if op == "-":
                scale = -scale
            expr = y
            continue
        if type(x) is int or x[0] == "var":
            leaf, expr = x, y
        elif type(y) is int or y[0] == "var":
            leaf, expr = y, x
        else:
            left, right = {}, {}
            _collect(x, fixed, left, code, scale)
            if not left:
                return
            _collect(y, fixed, right)
            for j, a in left.items():
                for k, b in right.items():
                    key = j + k
                    value = result.get(key, 0) + a * b
                    if value:
                        result[key] = value
                    else:
                        del result[key]
            return
        if type(leaf) is int:
            if not leaf:
                return
            scale *= leaf
        else:
            if leaf[1] < fixed:
                return
            code += 1 << (4 * leaf[1])
    else:
        if not expr:
            return
        scale *= expr
    value = result.get(code, 0) + scale
    if value:
        result[code] = value
    else:
        del result[code]


def _moments(n, degree):
    # The same power sums at a numeric stop, factored using t = n(n-1).
    if not degree:
        return (n,)
    if n <= 2:
        return (n,) + (int(n == 2),) * degree
    t = n * (n - 1)
    first = t // 2
    if degree == 1:
        return n, first
    second = first * (2 * n - 1) // 3
    if degree == 2:
        return n, first, second
    third = first * first
    sums = [n, first, second, third]
    if degree >= 4:
        sums.append(second * (3 * t - 1) // 5)
    if degree >= 5:
        sums.append(third * (2 * t - 1) // 3)
    if degree >= 6:
        square = t * t
        sums.append(second * (3 * square - 3 * t + 1) // 7)
    if degree >= 7:
        sums.append(third * (3 * square - 4 * t + 2) // 6)
    if degree >= 8:
        sums.append(second * ((5 * t - 10) * square + 9 * t - 3) // 15)
    if degree >= 9:
        sums.append(third * ((2 * t - 5) * square + 6 * t - 3) // 5)
    return sums


def _unit(poly, shift, bit, offset, scale):
    # Including x adds x**k, reversing the coefficient of degree k for
    # k > 0. A second extra endpoint contributes the expansion of (x+1)**k.
    forms = _forms()
    mask = (1 << shift) - 1
    result = {}
    get = result.get
    for code, value in poly.items():
        k = code >> shift
        other = code & mask
        if not k:
            amount = value * scale
            result[other + bit] = get(other + bit, 0) + amount
            if offset:
                result[other] = get(other, 0) + amount * offset
            continue
        divisor, terms = forms[k]
        amount = value * (scale // divisor)
        for exponent, factor in terms:
            dest = other + bit * exponent
            if offset and exponent == k:
                factor = -factor
            result[dest] = get(dest, 0) + amount * factor
        if offset == 2:
            amount = value * scale
            for j in range(k + 1):
                dest = other + bit * j
                result[dest] = get(dest, 0) + amount * comb(k, j)
    return {k: v for k, v in result.items() if v}


def _affine(poly, shift, factors, degree, scale):
    # Combine like powers of the entire stop before substituting it.
    # A Horner step then only needs multiplication by an affine form.
    buckets = [{} for _ in range(degree + 2)]
    forms = _forms()
    mask = (1 << shift) - 1
    for code, value in poly.items():
        divisor, terms = forms[code >> shift]
        amount = value * (scale // divisor)
        other = code & mask
        for exponent, weight in terms:
            bucket = buckets[exponent]
            bucket[other] = bucket.get(other, 0) + amount * weight

    high = buckets.pop()
    while buckets:
        low = buckets.pop()
        get = low.get
        for code, value in high.items():
            if value:
                for bit, weight in factors:
                    dest = code + bit
                    low[dest] = get(dest, 0) + value * weight
        high = low
    return {k: v for k, v in high.items() if v}


def _last_pair(poly, shift, outer, inner, linked):
    # Apply the remaining two sums straight to each monomial. No further
    # symbolic polynomial is needed once the outer bound is numeric.
    low = shift - 4
    degree = 0
    for code in poly:
        power = (code >> low) & 15
        if linked:
            power += (code >> shift) + 1
        if power > degree:
            degree = power
    xs = _moments(outer, degree)
    total = 0
    if not linked:
        if not inner:
            return 0
        ys = _moments(inner, max(poly) >> shift)
        for code, value in poly.items():
            total += value * xs[(code >> low) & 15] * ys[code >> shift]
        return total

    forms = _forms()
    for code, value in poly.items():
        a = (code >> low) & 15
        b = code >> shift
        divisor, terms = forms[b]
        mass = 0
        for e, w in terms:
            mass += w * xs[a + e]
        # Sum x**a * S_b(x) first, then include the extra endpoints.
        mass //= divisor
        if inner:
            mass += xs[a + b]
            if inner == 2:
                for j in range(b + 1):
                    mass += comb(b, j) * xs[a + j]
        total += value * mass
    return total


def solve(bounds, expr):
    # Any leading loops of length one bind their variables to zero.
    fixed = 0
    for row in bounds:
        if not row[0]:
            return 0
        if row[0] != 1:
            break
        fixed += 1
    poly = {}
    _collect(expr, fixed, poly)
    if fixed == len(bounds):
        return poly.get(0, 0)

    multiplier = denominator = 1
    for i in range(len(bounds) - 1, fixed, -1):
        if not poly:
            return 0
        row = bounds[i]
        n = row[0]
        shift = i * 4
        if i == fixed + 1:
            slope = row[fixed + 1]
            if not slope or (slope == 1 and n <= 2):
                answer = _last_pair(poly, shift, bounds[fixed][0], n, slope)
                return answer * multiplier // denominator
        degree = max(poly) >> shift
        factors = [(1 << (4 * j), row[j + 1]) for j in range(fixed, i) if row[j + 1]]
        if not factors:
            if not n:
                return 0
            if not degree:
                multiplier *= n
                continue
            weights = _moments(n, degree)
            reduced = {}
            mask = (1 << shift) - 1
            for code, value in poly.items():
                other = code & mask
                reduced[other] = reduced.get(other, 0) + value * weights[code >> shift]
            poly = {k: v for k, v in reduced.items() if v}
            continue

        # Common multiple of all required power-sum denominators.
        scale = (1, 2, 6, 12, 60, 60, 420, 840, 2520, 2520)[degree]
        if len(factors) == 1 and factors[0][1] == 1 and n <= 2:
            poly = _unit(poly, shift, factors[0][0], n, scale)
        else:
            if n:
                factors.append((0, n))
            poly = _affine(poly, shift, factors, degree, scale)
        denominator *= scale

    if not poly:
        return 0
    shift = 4 * fixed
    weights = _moments(bounds[fixed][0], max(poly) >> shift)
    total = 0
    for code, coefficient in poly.items():
        total += coefficient * weights[code >> shift]
    return total * multiplier // denominator
