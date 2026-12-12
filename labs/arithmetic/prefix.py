"""Floor and nearest-even leading bits of a product, using Python integers.

The useful case is a large product followed by a large right shift. Keep a
prefix of each operand and bound the carry from discarded bits. If these
bounds straddle a quotient boundary, try a two-product decomposition for
an operand with short high and low parts, then fall back to multiplication.

high_product follows Python's arithmetic right shift and rounds down.
high_product_round_even selects the nearest integer, with even ties.
Run time depends on the input.
"""
from operator import index


# One extra common CPython integer digit. Correctness is independent of the
# digit width. A guard only changes how often the exact fallback is needed.
_GUARD = 30
_LOW_MASK = (1 << 30) - 1


def _bounded(a: int, b: int, shift: int, da: int, db: int) -> int | None:
    """Return a certified quotient or None for an ambiguous carry.

    Input preconditions are nonzero signed prefixes, nonnegative discard
    counts da and db, and 0 < da + db <= shift. Write

        a / 2**da = x + u,       b / 2**db = y + v.

    Arithmetic shift gives 0 <= u,v < 1 even with negative operands.
    A zero discard count forces that fraction to zero. The extrema of
    (x+u)(y+v) lie at rectangle corners. An excluded integral upper
    endpoint can be reduced by one before taking the floor. Thus lo and
    hi below bound the floor at scale 2**(da+db). If their final shifts
    match, the exact product must have the same shifted value.
    """
    x = a >> da if da else a
    y = b >> db if db else b
    p = x * y
    if x > 0 and y > 0:
        lo = p
        if da and db:
            hi = p + x + y  # (x+1)(y+1) is excluded.
        else:
            hi = p + (y if da else x) - 1
    elif x < 0 and y < 0:
        lo = p + (x if db else 0) + (y if da else 0) + int(bool(da and db))
        hi = p
    elif x < 0:
        lo = p + (x if db else 0)
        hi = p + (y - 1 if da else 0)
    else:
        lo = p + (y if da else 0)
        hi = p + (x - 1 if db else 0)
    remaining = shift - da - db
    q = lo >> remaining
    return q if q == hi >> remaining else None


def _split(a: int, b: int, shift: int, drop: int) -> int | None:
    """Resolve a carry exactly when a has a short signed residual.

    Require 0 < drop <= shift and drop < a.bit_length(). Round a to
    the nearest multiple of 2**drop. Move trailing zeros of
    that multiple into the exponent up to shift. For a = h*2**d + t,

        floor(a*b / 2**d) = h*b + floor(t*b / 2**d).

    A further arithmetic shift by shift-d gives the required quotient.
    The size test only controls cost. It never controls rounding.
    """
    h = ((a >> (drop - 1)) + 1) >> 1
    trim = min((h & -h).bit_length() - 1, shift - drop)
    h >>= trim
    d = drop + trim
    t = a - (h << d)
    if 4 * (h.bit_length() + t.bit_length()) > a.bit_length():
        return None
    return (h * b + ((t * b) >> d)) >> (shift - d)


def high_product(a: int, b: int, shift: int) -> int:
    """Compute (a*b) >> shift exactly, including signed inputs.

    Accept integer-indexable inputs and raise ValueError on negative shifts.
    With operand widths m,n and k = m+n-shift positive, keep at most k+30
    leading magnitude positions per operand before testing the carry. A
    negative prefix can need one extra bit because right shift rounds down.
    Short shifts use the direct product. An ambiguous carry can sometimes
    be resolved by splitting a sparse operand. In the worst case both
    tests add work to a full multiplication.
    """
    a, b, shift = index(a), index(b), index(shift)
    if shift < 0:
        raise ValueError("negative shift count")
    if shift <= 256:
        return (a * b) >> shift
    if not a or not b:
        return 0
    m, n = a.bit_length(), b.bit_length()
    if shift >= m + n:
        return -int((a < 0) != (b < 0))

    # After clipping at zero, da = max(0, m - (k + guard)), likewise db.
    # Since k > 0, each prefix is nonzero. With both operands truncated,
    # shift - da - db = k + 2*guard. If only da is positive the remaining
    # shift is n + guard. If only db is positive it is m + guard.
    da = shift - n - _GUARD
    db = shift - m - _GUARD
    if da <= 0 and db <= 0:
        return (a * b) >> shift
    q = _bounded(a, b, shift, da if da > 0 else 0, db if db > 0 else 0)
    if q is not None:
        return q
    if 2 * da > m:
        q = _split(a, b, shift, da)
        if q is not None:
            return q
    if 2 * db > n:
        q = _split(b, a, shift, db)
        if q is not None:
            return q
    return (a * b) >> shift


def high_product_round_even(a: int, b: int, shift: int) -> int:
    """Round a*b / 2**shift to the nearest integer, with even ties.

    Inputs follow high_product, including ValueError for a negative shift.
    Set t = floor(a*b / 2**(shift-1)). The expression (t+1)>>1 rounds
    halfway cases upward. Only t congruent to 1 modulo 4 can need a
    correction, since the lower integer in that case is even. The tie
    is exact precisely when 2**(shift-1) divides the signed product.
    """
    a, b, shift = index(a), index(b), index(shift)
    if shift <= 0:
        return high_product(a, b, shift)
    t = high_product(a, b, shift - 1)
    if (t & 3) == 1:
        # Both factors are nonzero. A nonzero low word preserves the
        # operand's trailing-zero count. Each bit length adds one to it.
        x = (a & _LOW_MASK) or a
        y = (b & _LOW_MASK) or b
        if (x & -x).bit_length() + (y & -y).bit_length() >= shift + 1:
            return t >> 1
    return (t + 1) >> 1


def check() -> dict:
    """Run deterministic differential and carry-bound tests, raising on failure."""
    from random import Random

    rng = Random(0x71A6)
    public = boxes = ambiguous = signed = 0
    rounded = ties = negative_ties = 0

    def verify_rounded(a, b, shift, product):
        nonlocal rounded, ties, negative_ties
        # Independent full-product remainder oracle. Avoid building a huge
        # divisor when the magnitude is strictly below half a unit.
        if shift > product.bit_length():
            expected = 0
        else:
            unit = 1 << shift
            q, r = divmod(product, unit)
            if 2 * r == unit:
                ties += 1
                negative_ties += int(product < 0)
            expected = q + int(2 * r > unit or (2 * r == unit and q % 2 == 1))
        if (high_product_round_even(a, b, shift) != expected
                or _nearest_baseline(a, b, shift) != expected):
            raise AssertionError(("wrong rounding", a.bit_length(), b.bit_length(), shift))
        rounded += 1

    def verify(a, b, shift):
        nonlocal public, signed
        product = a * b
        got = high_product(a, b, shift)
        if got != product >> shift:
            raise AssertionError(("wrong quotient", a.bit_length(), b.bit_length(), shift))
        verify_rounded(a, b, shift, product)
        public += 1
        signed += int(a < 0 or b < 0)

    for a in range(-8, 9):
        for b in range(-8, 9):
            for s in range(10):
                verify(a, b, s)

    # Independently derive the certificate from all four corners, including
    # the cases that must decline. Then enumerate every low-bit assignment.
    signs = (-3, -2, -1, 1, 2, 3)
    for x in signs:
        for y in signs:
            for da in range(4):
                for db in range(4):
                    if not da + db:
                        continue
                    corners = [xx * yy for xx in (x, x + bool(da))
                               for yy in (y, y + bool(db))]
                    lower = min(corners)
                    upper = max(corners) - int(max(corners) != x * y)
                    expected = []
                    for rest in range(4):
                        low, high = lower // (1 << rest), upper // (1 << rest)
                        expected.append(low if low == high else None)
                    for u in range(1 << da):
                        for v in range(1 << db):
                            a, b = (x << da) + u, (y << db) + v
                            for rest in range(4):
                                s = da + db + rest
                                q = _bounded(a, b, s, da, db)
                                if q != expected[rest]:
                                    raise AssertionError(("wrong corner decision", x, y, s))
                                if q is None:
                                    ambiguous += 1
                                elif q != (a * b) >> s:
                                    raise AssertionError(("bad carry certificate", a, b, s))
                                boxes += 1

    for m in (29, 30, 31, 63, 255, 256, 257, 511, 1024, 4096, 16384):
        for n in (1, 31, m // 2, m):
            a = rng.getrandbits(m) | (1 << (m - 1))
            b = rng.getrandbits(n) | (1 << (n - 1))
            for x, y in ((a, b), (-a, b), (b, -a), (-a, -b)):
                for s in (0, 29, 256, 257, n + _GUARD, n + _GUARD + 1,
                          m + _GUARD + 1, m + n // 2, m+n-1, m+n, m+n+1):
                    verify(x, y, s)

    # Identical prefixes can lie on opposite sides of a carry. Exercise
    # both a sparse residual and a dense case requiring the full product.
    sparse = dense = split_checks = 0
    for width in (384, 2048, 8192):
        z = 1 << width
        s = 2 * width - 100
        wide = (1 << (width - 161)) | rng.getrandbits(width - 161)
        for a, b in ((z - 1, z + 1), (z - 1, z + 2), (z - wide, z + wide)):
            da = s - b.bit_length() - _GUARD
            db = s - a.bit_length() - _GUARD
            if _bounded(a, b, s, da, db) is not None:
                raise AssertionError("ambiguous prefixes unexpectedly certified")
            if a == z - 1:
                if _split(a, b, s, da) != (a * b) >> s:
                    raise AssertionError("sparse residual mismatch")
                sparse += 1
            else:
                if _split(a, b, s, da) is not None or _split(b, a, s, db) is not None:
                    raise AssertionError("dense case should require a full product")
                dense += 1
            verify(a, b, s)
        for a in (0, 1, z - 1, z, z + 1, -z, -z + 1):
            for b in (z, -z + 1):
                for shift in (width, s, 2 * width - 1, 2 * width, 1 << 100):
                    verify(a, b, shift)

        for h in (-17, -3, 1, 23):
            for t in (-71, -1, 0, 5, 127):
                a = (h << width) + t
                for b in (wide, -wide):
                    for shift in (width - 32, width, 2 * width - 100):
                        if _split(a, b, shift, width - 64) != (a * b) >> shift:
                            raise AssertionError("signed split mismatch")
                        split_checks += 1

    # Exact half ties with all the trailing zeros in either operand or
    # distributed across both. Also perturb one factor in each direction.
    for shift in (1, 2, 29, 30, 31, 59, 60, 61, 256, 258, 1024, 4096):
        for u in sorted({0, (shift - 1) // 2, shift - 1}):
            b = ((1 << 65) + 7) << (shift - 1 - u)
            for h in (-9, -3, 1, 3):
                for delta in (-1, 0, 1):
                    a = (h << u) + delta
                    verify_rounded(a, b, shift, a * b)

    invalid = 0
    for fn in (high_product, high_product_round_even):
        for args, expected in (((1, 2, -1), ValueError), ((0, 0, -1), ValueError),
                               ((2.0, 3, 0), TypeError), ((1, 2, 4.0), TypeError)):
            try:
                fn(*args)
            except expected:
                invalid += 1
            else:
                raise AssertionError(("missing input error", args))
    return {"cases": public + rounded + boxes + split_checks + invalid,
            "quotients": public, "rounded_quotients": rounded,
            "half_ties": ties, "negative_half_ties": negative_ties,
            "signed_quotients": signed, "small_box_checks": boxes,
            "small_box_ambiguities": ambiguous, "split_checks": split_checks,
            "sparse_carries": sparse, "forced_full_products": dense,
            "invalid_inputs": invalid}


def _baseline(a, b, shift):
    return (a * b) >> shift


def _nearest_baseline(a, b, shift):
    """Direct multiplication with an exact trailing-zero test on the result."""
    p = a * b
    if not shift:
        return p
    t = p >> (shift - 1)
    if (t & 3) == 1:
        v = (p & _LOW_MASK) or p
        if (v & -v).bit_length() >= shift:
            return t >> 1
    return (t + 1) >> 1


def bench(quick=True) -> list[dict]:
    """Compare exact operations on identical inputs using alternating CPU trials.

    All operand generation and validation occur outside the timing loop.
    There are no product caches. The short-shift and dense-carry workloads
    exercise the direct path. The nearest-even trials include signed ties.
    """
    from random import Random
    from statistics import median
    from time import process_time_ns

    rng = Random(0x40D1)
    w = 32768 if quick else 131072
    k = 8192 if quick else 32768
    floor = (_baseline, high_product)
    nearest = (_nearest_baseline, high_product_round_even)
    specs = (
        ("top 128 bits", w, w, 2*w - 128, floor),
        ("top eighth of width", w, w, 2*w - w//8, floor),
        ("top half of width", w, w, 2*w - w//2, floor),
        ("unequal widths", 2*w, w//16, 2*w + w//32, floor),
        ("short shift", k, k, k//2, floor),
        ("sparse carry", k-1, k, 2*(k-1) - 100, floor),
        ("dense carry fallback", k-1, k, 2*(k-1) - 100, floor),
        ("nearest even, mixed signs", w, w, 2*w - w//8, nearest),
        ("nearest even, signed half ties", k, k, 2*k - 128, nearest),
    )
    trials = 5 if quick else 7
    budget = (110_000_000 if quick else 1_650_000_000) // (trials * len(specs))

    def time_one(fn, data, repeats):
        start = process_time_ns()
        for _ in range(repeats):
            for a, b, s in data:
                fn(a, b, s)
        return process_time_ns() - start

    rows = []
    for name, m, n, s, methods in specs:
        base, fast = methods
        if name == "sparse carry":
            z = 1 << m
            data = [(z - 1, z + i, s) for i in (1, 2, 3)]
        elif name == "dense carry fallback":
            z = 1 << m
            tails = [(1 << (m - 161)) | rng.getrandbits(m - 161) for _ in range(3)]
            data = [(z - t, z + t, s) for t in tails]
        elif name == "nearest even, signed half ties":
            u = (s - 1) // 2
            v = s - 1 - u
            left = 1 << (m - u - 1)
            right = 1 << (n - v - 1)
            data = [(sign * ((left + d) << u), (right + 1) << v, s)
                    for sign in (-1, 1) for d in (1, 3)]
        else:
            data = [(rng.getrandbits(m) | (1 << (m - 1)),
                     rng.getrandbits(n) | (1 << (n - 1)), s) for _ in range(3)]
            if methods == nearest:
                data = [(-a if i & 1 else a, -b if i & 2 else b, s)
                        for i, (a, b, s) in enumerate(data)]
        for a, b, shift in data:
            if fast(a, b, shift) != base(a, b, shift):
                raise AssertionError(("benchmark mismatch", name))
        # A full product can take thousands of times longer than a prefix.
        # Calibrate the methods separately over the identical fixture.
        repeats = {}
        for fn in methods:
            batch = 1
            estimate = time_one(fn, data, batch)
            while estimate < 50_000 and batch < 256:
                batch *= 2
                estimate = time_one(fn, data, batch)
            repeats[fn] = max(1, min(4096, batch*budget//(2*max(estimate, 1))))
        times = {fn: [] for fn in methods}
        for trial in range(trials):
            for fn in (methods if trial % 2 == 0 else methods[::-1]):
                ns = time_one(fn, data, repeats[fn])
                times[fn].append(ns / (repeats[fn] * len(data)))
        rows.append({"name": name, "bits": max(m, n), "a_bits": m, "b_bits": n,
                     "shift": s, "result_bits_bound": m+n-s+int(methods == nearest),
                     "base_ns": median(times[base]),
                     "fast_ns": median(times[fast]), "trials": trials,
                     "ops_per_trial": [repeats[fn]*len(data) for fn in methods]})
    return rows
