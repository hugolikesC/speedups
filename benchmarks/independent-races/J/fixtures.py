"""Exact nonsingularity over the rationals for one integer matrix."""
from functools import partial
from math import isqrt
from random import Random


def _pivot(a, k):
    if not a[k][k]:
        for i in range(k+1, len(a)):
            if a[i][k]:
                a[k], a[i] = a[i], a[k]
                break
    return a[k][k]


def _reduce(a, k, d, first, end):
    """Bareiss update of one strip of the trailing matrix."""
    row = a[k]
    pivot = row[k]
    cols = range(k+1, len(a))
    for i in range(first, end):
        r = a[i]
        x = r[k]
        # Even a zero multiplier normally leaves a pivot scaling to do.
        if not x and pivot == d:
            continue
        if d == 1:
            for j in cols:
                r[j] = pivot*r[j] - x*row[j]
        elif d == -1:
            for j in cols:
                r[j] = x*row[j] - pivot*r[j]
        else:
            for j in cols:
                r[j] = (pivot*r[j] - x*row[j]) // d


def _direct(matrix):
    """Conventional pivoted fraction-free elimination, one loop per pivot."""
    a = list(map(list, matrix))
    d = 1
    for k in range(len(a)-1):
        p = _pivot(a, k)
        if not p:
            return False
        _reduce(a, k, d, k+1, len(a))
        d = p
    return a[-1][-1] != 0


def _bareiss(matrix):
    """Same integer recurrence, with at most three trailing rows per block."""
    a = list(map(list, matrix))
    d, n = 1, len(a)
    yield None
    for k in range(n-1):
        p = _pivot(a, k)
        if not p:
            return False
        for i in range(k+1, n, 3):
            _reduce(a, k, d, i, min(n, i+3))
            if k < n-2:
                yield None
        d = p
    return a[-1][-1] != 0


def _rank_mod(matrix, p):
    """Test nonsingularity in the prime field."""
    a = [[x % p for x in row] for row in matrix]
    n = len(a)
    yield None
    for k in range(n-1):
        v = _pivot(a, k)
        if not v:
            return False
        inv = pow(v, -1, p)
        row = a[k]
        cols = range(k+1, n)
        for i in range(k+1, n):
            r = a[i]
            if r[k]:
                factor = r[k]*inv % p
                for j in cols:
                    r[j] = (r[j] - factor*row[j]) % p
            if (i-k) % 4 == 0:
                yield None
        if k < n-2 and (n-k-1) % 4:
            yield None
    return a[-1][-1] != 0


def _modular(matrix):
    """Full rank in one field suffices. Combine failed tests using a norm bound."""
    # Choose small primes so products in a field update fit in 30 bits.
    # Try at most four odd candidates per primality-testing block.
    product, bound2 = 1, None
    for p in range(32767, 30000, -2):
        if all(p % d for d in range(3, isqrt(p)+1, 2)):
            if (yield from _rank_mod(matrix, p)):
                return True
            product *= p
            if bound2 is None:
                bound2 = 1
                for row in matrix:
                    bound2 *= sum(x*x for x in row)
            if product*product > bound2:
                return False
            yield None
        elif p % 8 == 1:
            yield None
    return (yield from _bareiss(matrix))


def _matrix(rng, n, bits, deficient):
    # Multiply two triangular factors. Permuting rows of the factors
    # scrambles both axes of the product. Only the product is retained.
    def factor():
        m = (1 << bits)-1
        a = []
        for i in range(n):
            row = [rng.randint(-m, m) for _ in range(i)]
            row.append(rng.choice((-1, 1))*rng.randint(1, m))
            a.append(row)
        return a

    left, right = factor(), factor()
    if deficient:
        left[-1][-1] = 0
    rng.shuffle(left)
    rng.shuffle(right)
    return tuple(tuple(sum(x*y for x, y in zip(u,v)) for v in right) for u in left)


def _inputs(seed):
    rng = Random(seed)
    yield "j-dense", _matrix(rng, 16, 14, False)
    yield "j-linked", _matrix(rng, 16, 14, True)
    yield "j-small", _matrix(rng, 16, 1, False)


def cases(seed):
    """Return three nonsingularity tests with identical procedure labels."""
    for name, a in _inputs(seed):
        yield name, partial(_direct, a), {
            "bareiss": partial(_bareiss, a),
            "modular": partial(_modular, a),
        }
