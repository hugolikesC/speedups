"""Certified short quotients of large integers, using Python 3.10+ only.

The three operations are exact for signed integer inputs. A positive shift
scales the numerator and a negative shift scales the denominator. The intended
case is a short answer from much larger operands, e.g. 53 or 128 fractional
bits of a ratio of two integers with tens of thousands of bits.

Let U = abs(a)*2**shift, B = abs(b) and h = bit_length(a)+shift-
bit_length(b)+1. If h <= 0 the positive magnitude is strictly below 1.
Otherwise keep p = h+16 leading bits of B and set d = bit_length(B)-p.
For d > 0 use u = floor(U/2**d), v = floor(B/2**d). The numerator
prefix is obtained by one shift of abs(a), with no large left shift first.
Let q,r = divmod(u,v). For positive U,

    q - 1 < u/(v+1) <= U/B < (u+1)/v <= q + 1.

Indeed q < 2**h <= v, so u = q*v+r > (q-1)*(v+1). When r >= q the
lower bound improves to q < U/B, strictly, since B/2**d < v+1.
This certifies both the floor and the absence of an integer tie. For
r < q, a single exact comparison with q*B resolves the ambiguity. No
estimate of the frequency of ties is needed. See scaled_round_even for
the closely related half-integer test.

The prefix path does not speed up every workload. A requested remainder
or a boundary case needs arithmetic on the full operands. Small denominators
and quotients nearly as wide as the denominator use ordinary division.
Repeated calls do not retain either operands or answers.
"""
from operator import index


_GUARD = 16
_MIN_BITS = 384  # Small inputs usually cost less with direct integer division.


def _trial(a, b, shift, drop):
    """Quotient and remainder of two nonnegative, aligned leading parts."""
    cut = drop - shift
    u = a >> cut if cut >= 0 else a << -cut
    return divmod(u, b >> drop)


def _ordinary(a, b, shift):
    if shift >= 0:
        return (a << shift) // b
    # Nested floors with a positive divisor avoid materializing b << -shift.
    if b < 0:
        a, b = -a, -b
    return (a >> -shift) // b


def _comparison(a, b, shift, q):
    """Sign of a*2**shift - b*q on exact nonnegative magnitudes."""
    t = b if q == 1 else b*q
    if shift > 0:
        a <<= shift
    elif shift < 0:
        t <<= -shift
    return (a > t) - (a < t)


def scaled_ratio(a: int, b: int, shift: int = 0) -> int:
    """Return floor(a*2**shift/b) with Python's signed floor convention.

    For shift >= 0 this equals (a << shift) // b. For shift < 0 it equals
    a // (b << -shift). A tiny result need not expand either large input.
    Zero denominators raise ZeroDivisionError.
    """
    a, b, shift = index(a), index(b), index(shift)
    if not b:
        raise ZeroDivisionError("scaled ratio with zero denominator")
    if not a:
        return 0
    n = b.bit_length()
    h = a.bit_length() + shift - n + 1
    neg = (a < 0) != (b < 0)
    if h <= 0:
        return -int(neg)
    if not shift and h == 1:
        x, y = abs(a), abs(b)
        return -1-int(x > y) if neg else int(x >= y)
    drop = n - h - _GUARD
    if n < _MIN_BITS or drop <= 0:
        return _ordinary(a, b, shift)
    x, y = abs(a), abs(b)
    q, r = _trial(x, y, shift, drop)
    if r >= q:
        return ~q if neg else q
    side = _comparison(x, y, shift, q)
    return -q-int(side > 0) if neg else q-int(side < 0)


def scaled_divmod(a: int, b: int, shift: int = 0) -> tuple[int, int]:
    """Exact divmod(a << shift, b) or divmod(a, b << -shift).

    The remainder has the sign of the actual scaled divisor. Unlike the
    quotient-only function, this operation may need a full-sized product
    or a large shifted denominator even for a short quotient.
    """
    a, b, shift = index(a), index(b), index(shift)
    if not b:
        raise ZeroDivisionError("scaled division with zero denominator")
    if not a:
        return 0, 0
    n = b.bit_length()
    h = a.bit_length() + shift - n + 1
    if h <= 0 and (a < 0) == (b < 0):
        return 0, a << shift if shift > 0 else a
    drop = n - h - _GUARD
    if n < _MIN_BITS or drop <= 0 or h <= 0:
        return divmod(a << shift, b) if shift >= 0 else divmod(a, b << -shift)
    q, _ = _trial(abs(a), abs(b), shift, drop)
    if (a < 0) != (b < 0):
        q = -q
    if shift > 0:
        a <<= shift
    elif shift < 0:
        b <<= -shift
    # The exact signed ratio lies strictly within one of q. Its floor
    # is q or q-1. One multiplication gives the exact residual as well.
    r = a - q*b
    if r and (r < 0) != (b < 0):
        return q-1, r+b
    return q, r


def scaled_round_even(a: int, b: int, shift: int = 0) -> int:
    """Round a*2**shift/b to the nearest integer, with ties to even.

    A prefix trial on twice the magnitude gives an integer q less than
    one unit away from that doubled value. For even q the nearest integer
    is q//2. For odd q, equality is a half-integer tie. The same short
    certificate or one full comparison decides which side to take.
    """
    a, b, shift = index(a), index(b), index(shift)
    if not b:
        raise ZeroDivisionError("scaled rounding with zero denominator")
    if not a:
        return 0
    neg = (a < 0) != (b < 0)
    a, b = abs(a), abs(b)
    n = b.bit_length()
    h = a.bit_length() + shift - n + 2
    if h <= 0:
        return 0
    drop = n - h - _GUARD
    if n < _MIN_BITS or drop <= 0:
        if shift > 0:
            a <<= shift
        elif shift < 0:
            b <<= -shift
        k, r = divmod(a, b)
        twice = r << 1
        k += (twice > b) or (twice == b and (k & 1))
    else:
        q, r = _trial(a, b, shift+1, drop)
        k = q >> 1
        if q & 1:
            cmp = 1 if r >= q else _comparison(a, b, shift+1, q)
            k += (cmp > 0) or (cmp == 0 and (k & 1))
    return -k if neg else k


def _reference(a, b, shift):
    return divmod(a << shift, b) if shift >= 0 else divmod(a, b << -shift)


def _nearest_reference(a, b, shift):
    """Independent nearest rule from the signed floor and remainder."""
    q, r = _reference(a, b, shift)
    d = abs(b) << max(0, -shift)
    twice = 2*abs(r)
    return q + int(twice > d or (twice == d and q % 2 == 1))


def check() -> dict:
    """Exercise signed identities, prefix bounds, ties and exact fallbacks."""
    from fractions import Fraction
    from random import Random

    if not __debug__:
        raise RuntimeError("run check() with assertions enabled")
    rng = Random(981427)
    cases = negative = ties = direct = certified = ambiguous = 0
    sides = set()

    def one(a, b, s, fraction=False):
        nonlocal cases, negative, ties, direct, certified, ambiguous
        want, rem = _reference(a, b, s)
        rounded = _nearest_reference(a, b, s)
        assert scaled_ratio(a, b, s) == want
        assert scaled_divmod(a, b, s) == (want, rem)
        assert scaled_round_even(a, b, s) == rounded
        if fraction:
            assert round(Fraction(a, b)*Fraction(2)**s) == rounded
        cases += 1
        negative += (a < 0) != (b < 0)
        ties += 2*abs(rem) == abs(b) << max(0, -s)
        n = b.bit_length()
        h = a.bit_length()+s-n+1
        d = n-h-_GUARD
        if not a or h <= 0 or n < _MIN_BITS or d <= 0 or (not s and h == 1):
            direct += 1
            return
        q, r = _trial(abs(a), abs(b), s, d)
        side = _comparison(abs(a), abs(b), s, q)
        if r >= q:
            assert side > 0
            certified += 1
        else:
            sides.add(side)
            ambiguous += 1

    for a in range(-9, 10):
        for b in range(-8, 9):
            if b:
                for s in (-5, -1, 0, 1, 5):
                    one(a, b, s, True)
    for bits in (383, 384, 385, 512, 1024, 4096, 16384):
        for _ in range(8):
            a = rng.getrandbits(bits) | (1 << (bits-1))
            b = rng.getrandbits(bits) | (1 << (bits-1))
            for s in (-bits, -3, -1, 0, 1, 17, 53, bits//2, bits-_GUARD-1, bits):
                one(a, b, s)
                one(-a, b, s)
                one(a, -b, s)
                one(-a, -b, s)
        # Just below, at and just above integer and half-integer boundaries.
        m = ((1 << (bits-1)) | rng.getrandbits(bits-1) | 1)
        for k in (1, 2, 3, (1 << 52)-1, 1 << 52, (1 << 53)+1):
            for sign in (1, -1):
                for step in (-1, 0, 1):
                    one(sign*(m*k+step), m << 53, 53)
                    one(sign*(m*k+step), m << 54, 53)
                    one(sign*((m*k << 37)+step), m, -37)
                    one(sign*(m*k+step), 1 << bits, 2)
        # A retained numerator may require left alignment.
        one(9, m, bits+7)
        one(-9, m, bits+7)
        one(m, m, 0)
        one(-m, m, 0)
    assert ambiguous and certified and direct and ties and sides == {-1, 0, 1}
    for fn in (scaled_ratio, scaled_divmod, scaled_round_even):
        try:
            fn(1, 0, 10)
        except ZeroDivisionError:
            pass
        else:
            raise AssertionError("zero denominator accepted")
        try:
            fn(1, 2, 1.5)
        except TypeError:
            pass
        else:
            raise AssertionError("noninteger shift accepted")
    assert scaled_ratio(-1, 3, -(10**30)) == -1
    assert scaled_round_even(1, 3, -(10**30)) == 0
    return {"cases": cases, "direct_or_trivial": direct, "certified": certified,
            "boundary": ambiguous, "negative": negative, "half_ties": ties}


def _time_pair(base, fast, data, quick):
    """Median process CPU nanoseconds per call, alternating equal batches."""
    from statistics import median
    from time import process_time_ns

    def elapsed(fn, repeat):
        start = process_time_ns()
        for _ in range(repeat):
            for a, b, s in data:
                fn(a, b, s)
        return process_time_ns()-start

    sample = elapsed(base, 1) + elapsed(fast, 1)
    target = 2_000_000 if quick else 45_000_000
    reps = max(1, min(5000, target//max(1, sample)))
    values = [[], []]
    funcs = (base, fast)
    for i in range(4 if quick else 6):
        for j in (i & 1, 1-(i & 1)):
            values[j].append(elapsed(funcs[j], reps)/(reps*len(data)))
    for a, b, s in data:
        if base(a, b, s) != fast(a, b, s):
            raise ArithmeticError("ratio benchmark mismatch")
    return float(median(values[0])), float(median(values[1]))


def bench(quick=True) -> list[dict]:
    """Deterministic ratios with equal timed inputs and no cached answers.

    The baseline uses ordinary Python signed division, divmod, or the
    equivalent integer tie-to-even rule. Both input preparation and final
    differential checks are outside the timed regions.
    """
    from random import Random

    rng = Random(185241)
    bits = 16384 if quick else 131072
    count = 16
    results = []

    def sample(n):
        return rng.getrandbits(n) | (1 << (n-1))

    def floor(a, b, s):
        return (a << s)//b

    def remainder(a, b, s):
        return divmod(a << s, b)

    def row(name, width, base, fast, data, case):
        base_ns, fast_ns = _time_pair(base, fast, data, quick)
        results.append({"name": name, "bits": width, "shift": data[0][2],
                        "case": case, "base_ns": base_ns, "fast_ns": fast_ns})

    pairs = [(sample(bits), sample(bits), 53) for _ in range(count)]
    signed = [(-a if i%2 else a, -b if i%3 else b, 128)
              for i, (a, b, _) in enumerate(pairs)]
    edges = []
    for i in range(count):
        m = sample(bits-53) | 1
        k = sample(53)
        edges.append((m*k+(i%3-1), m << 53, 53))
    small = [(sample(192), sample(192), 53) for _ in range(count)]
    row("scaled_ratio", bits, floor, scaled_ratio, pairs,
        "near-equal bit lengths, positive quotient")
    row("scaled_ratio", bits, floor, scaled_ratio, signed,
        "signed quotient with 128 fractional bits")
    row("scaled_ratio", bits, floor, scaled_ratio, edges,
        "at or within one numerator unit of an integer, exact fallback")
    row("scaled_divmod", bits, remainder, scaled_divmod, pairs,
        "full signed quotient and remainder")
    row("scaled_round_even", bits, _nearest_reference, scaled_round_even, pairs,
        "nearest integer, half ties to even")
    row("scaled_ratio", 192, floor, scaled_ratio, small,
        "small denominator, ordinary division plus dispatch")
    return results
