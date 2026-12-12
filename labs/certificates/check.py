"""Independent exact oracles, boundary examples and generated workload checks."""
from fractions import Fraction
from itertools import product
from math import isqrt
from random import Random

import certificates as c
from bench import WIDE
from workloads import batches


def rank_reference(a):
    """Rational row reduction, with no modular tests or integer division."""
    rows = [list(map(Fraction, row)) for row in a]
    for k in range(len(rows)):
        i = next((i for i in range(k, len(rows)) if rows[i][k]), None)
        if i is None:
            return False
        rows[i], rows[k] = rows[k], rows[i]
        pivot = rows[k]
        for j in range(k+1, len(rows)):
            factor = rows[j][k]/pivot[k]
            rows[j] = [x-factor*y for x,y in zip(rows[j], pivot)]
    return True


def matrix(a, known=None):
    expected = rank_reference(a)
    assert known is None or known is expected
    assert c.nonsingular_exact(a) is expected
    assert c.nonsingular_fixed(a) is expected
    assert c.nonsingular_fixed(a, second=True) is expected
    assert c.nonsingular(a) is expected
    answer = c.matrix_probe(a)
    assert answer is None or answer is expected
    # Small primes make swaps, rank drops and nontrivial lifts frequent.
    for p in (3, 5):
        answer = c._witness(a, p, 2)
        assert answer is None or answer is expected


def total(terms, known=None):
    value = sum((Fraction(a, b) for a,b in terms), Fraction())
    expected = value.numerator // value.denominator
    assert known is None or expected == known
    assert c.floor_exact(terms) == expected == c.floor_total(terms)
    answer = c.floor_probe(terms)
    assert answer is None or (type(answer) is int and answer == expected)
    for bits in (0, 12, 64, 128, 256):
        assert c.floor_fixed(terms, bits=bits) == expected


def matrix_edges():
    p = c._P
    for prime in (p, c._Q, 65537, WIDE):
        assert prime > 2 and all(prime % i for i in range(2, isqrt(prime)+1))
    # A late pivot swap must also permute saved multipliers. The determinant
    # vanishes modulo p^(2j), but is nonzero, exactly when e >= 2j here.
    for e in range(8):
        a = ((1, 1, 1), (2, 2, 2+p**e), (1, 3, 2))
        for j in range(1, 4):
            expect = True if e < 2*j else None
            assert c._witness(a, p, j-1) is expect
        matrix(a, True)
    # Two late swaps. Only the left kernel has a normalized integral vector.
    u, v, w = (1, 1, 1, 1), (2, 4, 3, 3), (3, 4, 5, 4)
    for j in (1, 2):
        a = (u, tuple(x+p**j*(y+2*z) for x,y,z in zip(u,v,w)), v, w)
        assert c._field(a, p, True)[2] == [0, 2, 3, 1]
        assert c._witness(a, p, j-1) is None
        assert c._witness(a, p, j) is False
        matrix(a, False)
    # Centered integer representative just inside and just outside each bound.
    for j, sign, extra in product((1, 2, 3), (-1, 1), (0, 1)):
        t = sign*(p**j//2 + extra)
        a = ((2, 2*t), (1, t))
        assert c._witness(a, p, j-1) is (None if extra else False)
        matrix(a, False)
    # An early missing pivot cannot justify the two-sided test.
    for t in (0, 1):
        a = ((1, 1, 0), (2, 2+p, 0), (0, 0, t))
        assert c._witness(a, p, 2) is None
        matrix(a, bool(t))
    # No integral normalized vector on either side, even after many lifts.
    a = ((6, 3), (2, 1))
    assert c._witness(a, p, 10) is None
    matrix(a, False)
    # Opposite answers, identical reductions even modulo p^6.
    for delta in (0, p**6):
        a = ((2, 2*p**3), (1, p**3+delta))
        assert c.matrix_probe(a) is None
        matrix(a, bool(delta))


def sample_edges():
    # One long denominator. Rotating identical terms changes which term is
    # sampled, so one fixed precision policy gets only one hit out of eight.
    d = [32769+2*i for i in range(6)] + [2**111+1, 2**111+3]
    terms = [(b-d[i-1], b*d[i-1]) for i,b in enumerate(d)]
    a, b = terms[-1]
    terms[-1] = (a+1, b)
    for _ in d:
        total(terms, 0)
        w = terms[4][1].bit_length()
        assert (c._interval(terms, w+4) == 0) == (terms[4][1] == b)
        assert c.floor_probe(terms) == 0
        terms = terms[1:] + terms[:1]


def main():
    if not __debug__:
        raise RuntimeError("run without -O to enable all checks")
    matrix_edges()
    sample_edges()
    # All ternary 3 by 3 matrices. Test the lift directly, bypassing the
    # small-order gate. The oracle is the explicit determinant polynomial.
    for a,b,d,e,f,g,h,i,j in product((-1, 0, 1), repeat=9):
        mat = ((a, b, d), (e, f, g), (h, i, j))
        det = a*(f*j-g*i) - b*(e*j-g*h) + d*(e*i-f*h)
        result = c._witness(mat, 3, 2)
        assert result is None or result is bool(det)
        assert c.nonsingular_exact(mat) is bool(det)
    rng = Random(4563)
    for _ in range(180):
        n = rng.randrange(1, 9)
        a = [[rng.randint(-17, 17) for _ in range(n)] for _ in range(n)]
        if n > 2 and rng.randrange(3) == 0:
            a[-1] = [x+3*y for x,y in zip(a[0], a[1])]
        before = [r[:] for r in a]
        matrix(a)
        assert a == before
    # Exercise signed floors, shared denominators and odd tree levels.
    total([])
    ratios = [(i,j) for i,j in product(range(-3,4), repeat=2) if j]
    for pair in product(ratios, repeat=2):
        total(pair)
    for _ in range(120):
        terms = [(rng.randint(-10**12, 10**12), rng.choice((-1,1)) *
                  (1+rng.getrandbits(rng.randrange(1,300)))) for _ in range(rng.randrange(1,51))]
        total(terms)
    d = (1 << 60)+1
    for sign in (-1, 1):
        terms = [(sign, d), (-sign, d+1)]
        assert c.floor_probe(terms) is None
        total(terms, 0 if sign > 0 else -1)
    # A proof of False or 0 must not invoke the fallback.
    for value in (False, 0):
        assert c.resolve(value, lambda x: x, lambda _: 1/0) is value
    for fn, data, error in ((c.floor_total, [(1,0)], ZeroDivisionError),
                            (c.nonsingular, [[1,2]], ValueError)):
        try:
            fn(data)
        except error:
            pass
        else:
            raise AssertionError("invalid input accepted")
    count = 0
    for task, group in batches(980731).items():
        verify = matrix if task == "matrix" else total
        for pairs in group.values():
            for x, expected in pairs:
                verify(x, expected)
                count += 1
    print(f"Passed all {count} benchmark requests, {3**9} ternary matrices,"
          f" {len(ratios)**2} signed pairs,"
          " 300 random requests and boundary checks.")


if __name__ == "__main__":
    main()
