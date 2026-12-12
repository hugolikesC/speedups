"""Exact decisions from one-sided bounds and witnesses. Python integers only."""
from operator import mul


def resolve(data, probe, exact):
    """A probe returns a proven result or None. Zero and False are results."""
    answer = probe(data)
    return exact(data) if answer is None else answer


# Square integer matrices. Two small primes keep field products below 2**30.
_P, _Q = 32749, 32719
_MIN_ORDER = 5


def _direct_matrix(a):
    """Common structural checks shared by all matrix methods."""
    n = len(a)
    if not n or any(len(row) != n for row in a):
        raise ValueError("expected a nonempty square matrix")
    if not any(a[0]) or not any(row[0] for row in a):
        return False
    if ((not a[0][-1] and all(not any(r[i+1:]) for i,r in enumerate(a))) or
            (not a[-1][0] and all(not any(r[:i]) for i,r in enumerate(a)))):
        return all(a[i][i] for i in range(n))
    return None


def nonsingular_exact(a):
    """Pivoted Bareiss elimination over the integers."""
    direct = _direct_matrix(a)
    if direct is not None:
        return direct
    n = len(a)
    m = list(map(list, a))
    d = 1
    for k in range(n-1):
        if not m[k][k]:
            i = next((i for i in range(k+1, n) if m[i][k]), None)
            if i is None:
                return False
            m[k], m[i] = m[i], m[k]
        row, p = m[k], m[k][k]
        cols = range(k+1, n)
        for i in cols:
            r = m[i]
            x = r[k]
            if not x and p == d:
                continue
            if d == 1:
                for j in cols:
                    r[j] = p*r[j] - x*row[j]
            elif d == -1:
                for j in cols:
                    r[j] = x*row[j] - p*r[j]
            else:
                for j in cols:
                    r[j] = (p*r[j] - x*row[j]) // d
        d = p
    return m[-1][-1] != 0


def _field(a, p, save):
    """Stop at the first missing pivot. Optionally retain L and inverse pivots."""
    n = len(a)
    m = [[v % p for v in row] for row in a]
    order = list(range(n)) if save else None
    for k in range(n):
        if not m[k][k]:
            i = next((i for i in range(k+1, n) if m[i][k]), None)
            if i is None:
                return k, m, order
            m[k], m[i] = m[i], m[k]
            if save:
                order[k], order[i] = order[i], order[k]
        if k == n-1:
            break
        row = m[k]
        inv = pow(row[k], -1, p)
        if save:
            row[k] = inv
        cols = range(k+1, n)
        for i in cols:
            r = m[i]
            if r[k]:
                u = r[k]*inv % p
                if save:
                    r[k] = u
                for j in cols:
                    r[j] = (r[j] - u*row[j]) % p
    return n, m, order


def nonsingular_fixed(a, *, second=False):
    """Fixed filter with one or two full-rank tests before exact elimination."""
    direct = _direct_matrix(a)
    if direct is not None:
        return direct
    if _field(a, _P, False)[0] == len(a):
        return True
    if second and _field(a, _Q, False)[0] == len(a):
        return True
    return nonsingular_exact(a)


def _center(x, p):
    return (x + p//2) % p - p//2


def _triangular(rows, x, p, *, upper, unit):
    """Solve the leading triangular system in place, fixing the last entry."""
    k = len(x)-1
    for i in reversed(range(k)) if upper else range(k):
        row = rows[i]
        cols = range(i+1, k+1) if upper else range(i)
        t = x[i] - sum(row[j]*x[j] for j in cols)
        x[i] = _center(t if unit else t*row[i], p)
    return x


def _lift(rows, v, residual, m, p, *, left):
    # Solve for the correction modulo p with fixed last coordinate zero.
    # On the left the factors are U^T and L^T. On the right they are L and U.
    x = [-r//m for r in residual]
    x[-1] = 0
    _triangular(rows, x, p, upper=False, unit=not left)
    _triangular(rows, x, p, upper=True, unit=left)
    return [_center(a+m*b, m*p) for a,b in zip(v,x)]


def _matvec(rows, v):
    return [sum(map(mul, row, v)) for row in rows]


def _witness(a, p, lifts):
    """Look for a proof using one field elimination and bounded lifting."""
    k, lu, order = _field(a, p, True)
    n = len(a)
    if k == n:
        return True

    # In B = P A the first missing pivot gives a relation on columns 0..k.
    # Omitted suffix coordinates are zero. Verify over the integers.
    b = [a[i] for i in order]
    v = _triangular(lu, [0]*k+[1], p, upper=True, unit=False)
    rv = _matvec(b, v)
    if not any(rv):
        return False
    if k != n-1:
        return None

    # Now the leading block of B is invertible modulo every power of p.
    # Compute w in the row order of B. Both last coordinates remain 1.
    transposed = tuple(zip(*lu))
    w = _triangular(transposed, [0]*k+[1], p, upper=True, unit=True)
    m = p
    for step in range(lifts+1):
        # Bv and w^T B vanish modulo m. Singularity would force m^2 | w^T Bv.
        if sum(map(mul, w, rv)) % (m*m):
            return True
        rw = _matvec(zip(*b), w)
        if not any(rw):
            return False
        if step == lifts:
            return None
        v = _lift(lu, v, rv, m, p, left=False)
        rv = _matvec(b, v)
        if not any(rv):
            return False
        w = _lift(transposed, w, rw, m, p, left=True)
        m *= p


def matrix_probe(a):
    """Return True, False or None for a nonempty square integer matrix."""
    direct = _direct_matrix(a)
    if direct is not None:
        return direct
    return _witness(a, _P, 2)


def nonsingular(a):
    """Is this nonempty square integer matrix invertible over the rationals?"""
    # For very small matrices the field setup can exceed the full calculation.
    if len(a) < _MIN_ORDER:
        return nonsingular_exact(a)
    return resolve(a, matrix_probe, nonsingular_exact)


# Floor of a total of signed fractions. Terms are pairs of Python integers.
def _direct_total(terms):
    """Common-denominator totals need only additions and one division."""
    if not terms:
        return 0
    d = terms[0][1]
    if len(terms) == 1:
        return terms[0][0] // d
    if terms[1][1] == d and all(b == d for _,b in terms):
        return sum(a for a,_ in terms) // d
    return None


def floor_exact(terms):
    """Add fractions in a balanced tree and divide once at the end."""
    direct = _direct_total(terms)
    if direct is not None:
        return direct
    level = terms
    while len(level) > 1:
        it = iter(level)
        nxt = [(a+c, b) if b == d else (a*d+c*b, b*d)
               for (a,b), (c,d) in zip(it, it)]
        if len(level) & 1:
            nxt.append(level[-1])
        level = nxt
    a, b = level[0]
    return a // b


def _interval(terms, shift):
    low = sum((a << shift)//b for a,b in terms)
    answer = low >> shift
    if (low + len(terms)-1) >> shift == answer:
        return answer
    return None


def floor_fixed(terms, *, bits=64):
    """One fixed guard precision before exact summation."""
    direct = _direct_total(terms)
    if direct is not None:
        return direct
    value = _interval(terms, bits+(len(terms)-1).bit_length())
    return floor_exact(terms) if value is None else value


def floor_probe(terms):
    """Try a short bound followed by one based on the denominator sizes."""
    direct = _direct_total(terms)
    if direct is not None:
        return direct
    extra = (len(terms)-1).bit_length()
    result = _interval(terms, 12+extra)
    if result is not None:
        return result
    bits = min(256, max(b.bit_length() for _,b in terms)+1)
    return _interval(terms, bits+extra) if bits > 12 else None


def floor_total(terms):
    """Return floor(sum(a/b)) for a sequence of signed pairs, b nonzero."""
    return resolve(terms, floor_probe, floor_exact)
