"""Many exact scaled quotients with one integer denominator.

scaled_ratios(xs, b, s) returns [floor(x*2**s/b) for x in xs]. The
function accepts signed integers, including signed shifts. Each call
sets up a new reciprocal for this batch. No denominators or results are
cached between calls. This is useful, for example, when converting many
large signed weights to fixed-point shares of their common total.

Proof of the prefix guard
-------------------------
Write B=abs(b), n=bit_length(B), L=max(bit_length(x)), h=L+s-n+1 and
g=16. For each nonzero X=abs(x), the positive magnitude F=X*2**s/B
is strictly below 2**h. When h<=0 only the requested sign matters.

For h>0 set p=h+g+2, d=max(0,L-p), e=max(0,n-p-1). Truncate X down
to X0=(X>>d)<<d. Round B up to D=v*2**e, with v=(B>>e)+int(e>0).
Define T=2**(L+s+g+2) and R=floor((T/2**e-1)/v). Then

    0 < T/D - R <= 1,   R < 2**p.

Use Y=floor(X0*R/2**(L+2)), computed by multiplying only X>>d by R.
We have Y < F*2**g < Y+2. The first inequality follows from the
strictly downward reciprocal. For the second, bound each loss separately.

* Rounding B to D costs less than 2**(h+g)*2**(e-n+1) = 1/4
  when e>0. When e=0 the denominator is exact.
* Rounding T/D to R costs at most X/2**(L+2) < 1/4.
* Discarding X-X0 costs less than 2**(d+p-L-2) = 1/4 when d>0.
  When d=0 the numerator is exact.
* Flooring the last product costs less than one.

Thus q=Y>>g satisfies q < F < q+1 unless all g low bits of Y are
ones. In that case q < F < q+2, and one exact comparison with q+1
settles both signs and exact integer ties. The full product used for
that comparison is avoided on the certified path.

Limitations
-----------
The input iterable is materialized once. A very long outlier sets the
precision for the batch. Setup can outweigh the savings on tiny batches,
and many inputs on a rounding boundary force full comparisons. Small
denominators use ordinary division. So do batches of one or two wide
quotients where the entire divisor would enter the reciprocal. A large
power-of-two denominator can use exact shifts directly.

Run "python3 -B quotient_batch.py" for checks and short measurements.
The optional "--full" flag widens the examples. The benchmark imports
the adjacent ratios.py for an additional scalar baseline. The calculation
and checks themselves require only Python 3.10+ and its standard library.
"""
from collections.abc import Iterable
from operator import index


_GUARD = 16
_MASK = (1 << _GUARD)-1
_MIN_BITS = 384


def _direct(b, n, h, count):
    return n < _MIN_BITS or (count <= 2 and h+_GUARD+3 >= n and b.bit_count() != 1)


def _plan(b, n, length, shift, h):
    """Return (numerator drop, reciprocal, output drop) or None for dyadics."""
    p = h+_GUARD+2
    d = max(0, length-p)
    e = max(0, n-p-1)
    v = b >> e
    if v & (v-1) == 0 and b.bit_count() == 1:
        return None
    v += int(e > 0)
    r = ((1 << (length+shift+_GUARD+2-e))-1)//v
    return d, r, length-d+2


def _boundary(x, b, shift, k, negative):
    """Resolve a magnitude strictly between k-1 and k+1, k an integer."""
    target = k*b
    if shift > 0:
        x <<= shift
    elif shift < 0:
        target <<= -shift
    return -k-int(x > target) if negative else k-int(x < target)


def scaled_ratios(numerators: Iterable[int], b: int, shift: int = 0) -> list[int]:
    """Exact floors for a finite iterable sharing an integer denominator.

    Return the same list as [(x << shift)//b for x in numerators] if
    shift >= 0, or [x//(b << -shift) for x in numerators] otherwise.
    A zero denominator raises ZeroDivisionError, including for an empty batch.
    """
    b, shift = index(b), index(shift)
    if not b:
        raise ZeroDivisionError("zero common denominator")
    xs = tuple(map(index, numerators))
    length = max(map(int.bit_length, xs), default=0)
    if not length:
        return [0]*len(xs)
    n = b.bit_length()
    h = length+shift-n+1
    negate = b < 0
    if h <= 0:
        return [-int(x != 0 and (x < 0) != negate) for x in xs]
    if _direct(b, n, h, len(xs)):
        if shift >= 0:
            return [(x << shift)//b for x in xs]
        # h>0 bounds the size of this shifted denominator by length.
        divisor = b << -shift
        return [x//divisor for x in xs]

    b = abs(b)
    plan = _plan(b, n, length, shift, h)
    if plan is None:
        delta = shift-n+1
        if negate:
            xs = tuple(-x for x in xs)
        if delta >= 0:
            return [x << delta for x in xs]
        return [x >> -delta for x in xs]

    d, r, cut = plan
    answers = []
    append = answers.append
    for x in xs:
        if not x:
            append(0)
            continue
        negative = (x < 0) != negate
        x = abs(x)
        u = x >> d if d else x
        y = (u*r) >> cut
        q = y >> _GUARD
        if y & _MASK != _MASK:
            append(~q if negative else q)
        else:
            append(_boundary(x, b, shift, q+1, negative))
    return answers


def _ordinary(xs, b, shift):
    if shift >= 0:
        return [(x << shift)//b for x in xs]
    divisor = b << -shift
    return [x//divisor for x in xs]


def check() -> dict:
    """Direct comparisons and independent cross-multiplied interval checks."""
    from random import Random
    if not __debug__:
        raise RuntimeError("run check() with assertions enabled")
    rng = Random(32841)
    cases = batches = direct = certified = boundary = 0
    sides = set()
    drops = set()

    def one(xs, b, s):
        nonlocal cases, batches, direct, certified, boundary
        actual = scaled_ratios(iter(xs), b, s)
        assert actual == _ordinary(xs, b, s)
        cases += len(xs)
        batches += 1
        length = max((abs(x).bit_length() for x in xs), default=0)
        n = b.bit_length()
        h = length+s-n+1
        plan = (_plan(abs(b), n, length, s, h)
                if length and h > 0 and not _direct(b, n, h, len(xs)) else None)
        if plan is None:
            direct += len(xs)
            return
        d, r, cut = plan
        drops.add((d > 0, n > h+_GUARD+3))
        for x in xs:
            if not x:
                direct += 1
                continue
            u = abs(x)
            y = ((u >> d)*r) >> cut
            lhs = u << max(0, s)
            rhs = abs(b) << max(0, -s)
            assert y*rhs < lhs << _GUARD < (y+2)*rhs
            if y & _MASK != _MASK:
                certified += 1
            else:
                boundary += 1
                target = ((y >> _GUARD)+1)*rhs
                sides.add((lhs > target)-(lhs < target))

    one([], 2, 0)
    one([0, 0], -3, 0)
    for bits in (17, 383, 384, 385, 512, 1023, 1024, 2048, 4096):
        top = 1 << (bits-1)
        b = rng.getrandbits(bits-1) | top | 1
        xs = [0, 1, -1, b, -b, top, -top, b-1, b+1]
        xs += [rng.getrandbits(bits+i)*(-1)**i for i in range(8)]
        for divisor in (b, -b, top, -top, (top << 1)-1):
            for shift in (-bits-12, -7, 0, 1, 53, bits//2, bits+13):
                one(xs, divisor, shift)
        # Exact and near boundaries for positive and negative shifts.
        edges = [sign*(b*k+step) for sign in (-1,1)
                 for k in (1, 2, (1 << 52)+5) for step in (-1,0,1)]
        one([b], b, bits)
        one([-b, top], -b, bits)
        one(edges, b << 53, 53)
        one(edges, -b << 53, 53)
        one([(x << 41)+i%3-1 for i,x in enumerate(edges)], b, -41)
        one([1,-3,5,-7,9], b, bits+8)
        one([1, -1, b << bits, -(b << bits)-1], -b, 3)
        one([1, -1, (b << 2)+1, -(b << 2)-1], b, -2)
    assert scaled_ratios([0, 1, -1], -7, -(10**30)) == [0, -1, 0]
    assert scaled_ratios([0,0], 7, 10**30) == [0,0]
    assert sides == {-1, 0, 1} and direct and certified
    assert len(drops) == 4
    for args, error in ((([], 0, 0), ZeroDivisionError),
                        (([1.5], 3, 0), TypeError), (([1], 2, 0.5), TypeError)):
        try:
            scaled_ratios(*args)
        except error:
            pass
        else:
            raise AssertionError("invalid argument accepted")
    return {"cases": cases, "batches": batches, "certified": certified,
            "boundary": boundary, "direct_or_zero": direct}


def bench(quick=True) -> list[dict]:
    """Median CPU ns per quotient, including setup and materialized results.

    Three functions time identical inputs with rotating start order and
    alternating direction. The reported baseline is the faster median of
    native division and individual scaled_ratio calls. Inputs are prepared
    outside the timed regions, and all measured results are compared.
    """
    from random import Random
    from statistics import median
    from time import process_time_ns
    if __package__:
        from .ratios import scaled_ratio
    else:
        from ratios import scaled_ratio

    def scalar(xs, b, s):
        return [scaled_ratio(x, b, s) for x in xs]

    rng = Random(435931)
    funcs = (_ordinary, scalar, scaled_ratios)
    rows = []
    width = 4096 if quick else 81920
    wide = 16384 if quick else 131072
    trials = 6
    for n, shift, count, label in (
        (wide, 53, 64, "short quotients"),
        (width, width, 12, "full-width quotients"),
        (width, width, 1, "one wide quotient, direct dispatch"),
    ):
        high = 1 << (n-1)
        xs = [high | rng.getrandbits(n-1) for _ in range(count)]
        b = high | rng.getrandbits(n-1) | 1
        times = [[], [], []]
        for trial in range(trials):
            answers = [None]*3
            direction = 1 if trial%2 == 0 else -1
            for j in range(3):
                method = (trial+direction*j)%3
                fn = funcs[method]
                start = process_time_ns()
                answers[method] = fn(xs, b, shift)
                elapsed = process_time_ns()-start
                times[method].append(elapsed/count)
            if not answers[0] == answers[1] == answers[2]:
                raise ArithmeticError("batch comparison failed")
        base, scalar_ns, fast = map(median, times)
        note = " including reciprocal setup" if count > 1 else ""
        rows.append({"name": "scaled_ratios", "bits": n, "shift": shift,
                     "case": label+", ns per quotient"+note,
                     "batch": count, "trials": trials,
                     "base_ns": float(min(base,scalar_ns)), "fast_ns": float(fast),
                     "native_ns": float(base), "scalar_ns": float(scalar_ns)})
    return rows


if __name__ == "__main__":
    import argparse
    import json
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--full", action="store_true")
    options = parser.parse_args()
    print(json.dumps({"check":check(), "bench":bench(not options.full)}, indent=2))
