"""Exact fixed-point distance tests when a coefficient is reused.

Run python3 -B challenge.py beside modular.py. Inputs are ordinary signed
integers and the exponent is nonnegative. All timings are process CPU time.
"""
from random import Random
from statistics import median
from time import process_time_ns as clock

from modular import distance_at_least

COUNT = 32
WORD = (1 << 32) - 1
RING = 1 << 64
MASK = RING - 1


def scalar(a, n, t):
    a = abs(a)
    return lambda b: distance_at_least(a, b, n, t)


def direct(a, n, t):
    mask, high = (1 << n) - 1, (1 << n) - t
    return lambda b: t <= ((a * b) & mask) <= high


def factored(a, n, t):
    """Remove all common powers of two before a masked product."""
    a = abs(a)
    if n > a.bit_length() + 64:
        return scalar(a, n, t)
    drop = min(n, (a & -a).bit_length() - 1) if a else n
    modulus = 1 << (n - drop)
    mask = modulus - 1
    u = (a >> drop) & mask
    low = -((-t) >> drop)
    high = modulus - low
    return lambda b: low <= ((u * (abs(b) & mask)) & mask) <= high


def prepared(a, n, t, guard=True):
    """Reuse a low-word screen or split a nearly dyadic coefficient."""
    if n < 96 or n > a.bit_length() + 64:
        return scalar(a, n, t)
    a = abs(a)
    # The short, near-zero tolerance requires no n-bit masks.
    answer = t.bit_length() < n - 1
    goal = t if answer else (1 << (n - 1)) - t + 1
    if guard and 0 < goal < 1 << 48:
        u, end = a & MASK, RING - goal

        def screen(b):
            if goal <= ((u * (abs(b) & MASK)) & MASK) <= end:
                return answer
            return distance_at_least(a, b, n, t)
        return screen

    modulus = 1 << n
    mask, high = modulus - 1, modulus - t
    a &= mask
    shift = n - 32
    q = ((a >> (shift - 1)) + 1) >> 1
    error = a - (q << shift)
    if not error:
        return factored(a, n, t)
    if error.bit_length() > 32:
        return scalar(a, n, t)
    if error < 0:
        q, error = -q, -error
    q &= WORD

    def full(b):
        b = abs(b)
        residue = (((q * (b & WORD)) << shift) + error * b) & mask
        return t <= residue <= high

    if not guard:
        return full
    drop, head = n - 64, q << 32
    target = t >> drop
    lower, upper = target - error, target + error

    def test(b):
        # A discarded tail moves scaled circular distance by less than error.
        b = abs(b)
        z = (head * (b & WORD) + error * ((b >> drop) & MASK)) & MASK
        d = min(z, RING - z)
        if d > upper:
            return True
        if d <= lower:
            return False
        return full(b)
    return test


def expanded(a, n, t):
    return prepared(a, n, t, guard=False)


METHODS = (direct, scalar, factored, expanded, prepared)


def fixture(kind, n, seed, count=COUNT):
    rng = Random(seed)
    base = rng.randrange(1, 256, 2) << (n - 8)
    delta = rng.randrange(1, 1024, 2) * rng.choice((-1, 1))
    a = base if kind == "exact" else base + delta
    if kind in ("dense", "tiny", "half", "miss"):
        a = rng.getrandbits(n) | 1
    t = (1 << (n - 3)) + 17
    if kind in ("tiny", "miss"):
        t = (1 << 47) + 39
    if kind == "half":
        t = (1 << (n - 1)) - (1 << 34)
    if kind == "edge":
        a, t = base + 1, (1 << (n - 3)) + 256 * COUNT
        xs = [t + 256 * (i - count // 2) for i in range(count)]
    elif kind == "miss":
        # Force a product congruent to one in the smaller modulus.
        inv = pow(a, -1, RING)
        xs = [(rng.getrandbits(n - 64) << 64) + inv for _ in range(count)]
    else:
        xs = [rng.getrandbits(n) * rng.choice((-1, 1)) for _ in range(count)]
    return ((-a if seed % 2 else a), n, t), xs


def distance(a, b, n):
    modulus = 1 << n
    residue = (a * b) % modulus
    return min(residue, modulus - residue)


def boundaries():
    cases = 0
    for n in (0, 33, 95, 96, 193, 4097):
        m = 1 << n
        for e in (0, 1, -3, WORD, -WORD - 1):
            a = -(m // 4) + e
            for b in (0, 1, -7, m // 2, m + 9, -2 * m - 3):
                d = distance(a, b, n)
                for t in (d - 1, d, d + 1):
                    for build in METHODS:
                        if build(a, n, t)(b) != (d >= t):
                            raise AssertionError((build.__name__, n, e, t))
                    cases += 1
    return cases


def timed(kind, n):
    rng = Random(703)
    samples = {fn: [] for fn in METHODS}
    accepted = 0
    for seed in range(781, 786):
        (a, _, t), xs = fixture(kind, n, seed)
        truth = [distance(a, b, n) >= t for b in xs]
        accepted += sum(truth)
        # Independent new coefficients, each used once. Generation is untimed.
        singles = [fixture(kind, n, seed * COUNT + j, 1) for j in range(COUNT)]
        ref = [distance(u, v, n) >= limit for (u, _, limit), (v,) in singles]
        for build in rng.sample(METHODS, len(METHODS)):
            start = clock()
            args, fresh = fixture(kind, n, seed)
            cold = list(map(build(*args), fresh))
            total = clock() - start

            start = clock()
            first = list(map(build(a, n, t), xs))
            resident = clock() - start

            start = clock()
            for _ in range(32):
                test = build(a, n, t)
            setup = (clock() - start) / 32

            start = clock()
            for _ in range(4):
                hot = list(map(test, xs))
            warm = (clock() - start) / (4 * COUNT)
            start = clock()
            if build is direct:
                # The exponent is common to the stream of new coefficients.
                modulus = 1 << n
                mask = modulus - 1
                single = [lim <= ((u * v) & mask) <= modulus - lim
                          for (u, _, lim), (v,) in singles]
            elif build is scalar:
                single = [distance_at_least(u, v, n, lim) for (u, _, lim), (v,) in singles]
            else:
                single = [build(*p)(v) for p, (v,) in singles]
            once = (clock() - start) / COUNT
            if cold != truth or first != truth or hot != truth or single != ref:
                raise AssertionError((kind, n, seed, build.__name__))
            samples[build].append((total, resident, setup, warm, once))
    for fn, times in samples.items():
        us = [median(col) / 1000 for col in zip(*times)]
        print(kind, n, fn.__name__, f"{accepted}/{5*COUNT}", *(f"{t:.3f}" for t in us), sep="\t")


if __name__ == "__main__":
    print(f"Matched {boundaries()} threshold boundaries across five methods.")
    print("case\tbits\tmethod\ttrue\tbatch_us\tresident_us\tsetup_us\twarm_us_per_item\tonce_us_per_item")
    timed("dense", 64)
    timed("grid", 256)
    timed("grid", 4096)
    for label in ("grid", "exact", "dense", "tiny", "half", "miss", "edge"):
        timed(label, 16384)
