"""Exact modular product summaries for signed Python integers.

For a nonnegative exponent n, distance_words(a, b, n) returns the bit
length and the first and last 64 bits of min_k |a*b - k*2**n|.
distance_at_least compares that distance to a threshold. modular_high
extracts high bits of the signed product reduced to [0,2**n).

An integer interval certifies the result when its endpoints agree.
Ambiguous cases use a full product. The block method takes linear time
and storage on a successful guard. It has no constant-time guarantee.

Run python3 -B modular.py for checks and timings. Add --full for wider
inputs or --native to compile modular_words.c in a temporary directory.
The optional helper needs Unix and C11 with unsigned 128-bit support.
"""
from contextlib import contextmanager
from operator import index
from typing import NamedTuple

_WORD = 64
_WORD_MASK = (1 << _WORD)-1
_GUARD = 128
_SCALE = 1 << _GUARD
_BLOCK_BYTES = 80
_DIRECT_BITS = 4096


class DistanceWords(NamedTuple):
    bits: int
    high: int
    low: int


def _operands(a, b, bits):
    bits = index(bits)
    if bits < 0:
        raise ValueError("bits must be nonnegative")
    a, b = abs(index(a)), abs(index(b))
    if max(a.bit_length(), b.bit_length()) > bits:
        mask = (1 << bits)-1
        a &= mask
        b &= mask
    return a, b, bits


def _distance(a, b, bits):
    product = a*b
    if product.bit_length() < bits:
        return product
    modulus = 1 << bits
    r = product & (modulus-1)
    return min(r, modulus-r)


def _words(d):
    n = d.bit_length()
    return DistanceWords(n, d >> max(0, n-_WORD), d & _WORD_MASK)


def full_words(a, b, bits):
    """Direct integer reference with input reduction and a binary mask."""
    a, b, bits = _operands(a, b, bits)
    return _words(_distance(a, b, bits))


def _reflect(lo, hi, scale, shift):
    """Return bounds on the distance in units of 2**shift, plus orientation."""
    half = scale >> 1
    if hi < half:
        return lo, hi, False, shift
    if half < lo and hi < scale:
        return scale-hi, scale-lo, True, shift
    return None


def _band(a, b, bits, block=_BLOCK_BYTES):
    """Bound a product with significant bits well above the modulus.

    The fast path reads a band of the product in blocks. Let g=128, R=2**g,
    X=|a| mod 2**bits and Y=|b| mod 2**bits. Pad to a whole byte by increasing
    bits to n=8*ceil(bits/8) and left shifting Y by n-bits. The ratio X*Y/2**n
    is unchanged. Write X as a sum of blocks x_i shifted by i bits, with block
    width w. To approximate X*Y/2**(n-g) modulo R, each block needs only bits

        max(0,n-i-w-g) through n-i-1

    of Y. Higher bits contribute multiples of R. The omitted lower part, after
    multiplication by x_i < 2**w and scaling, contributes less than one. Flooring
    each retained block contributes less than one more unit of uncertainty.
    Thus if T is the accumulated integer modulo R, the exact scaled residue
    lies in [T,T+2h) modulo R for h blocks. An interval crossing a wrap or
    midpoint is rejected. Otherwise reflect the interval when needed. If the
    endpoints agree on the bit length and first 64 bits, those fields are exact.
    The last word uses just the product of the original low words and the known
    sign. Uncertain intervals fall back to complete integer multiplication.
    """
    if a.bit_length() > b.bit_length():
        a, b = b, a
    size = (bits+7)//8
    x = a.to_bytes((a.bit_length()+7)//8, "little")
    width = block+_GUARD//8
    # Padding supplies zeroes at negative indices, keeping the extraction
    # width and right shift constant even for the final partial block.
    y = bytes(width)+(b << (8*size-bits)).to_bytes(size, "little")
    total = 0
    shift = 8*block
    read = int.from_bytes
    for start in range(0, len(x), block):
        u = read(x[start:start+block], "little")
        end = size-start
        v = read(y[end:end+width], "little")
        total += (u*v) >> shift
    lo = total & (_SCALE-1)
    hi = lo + 2*((len(x)+block-1)//block)
    return _reflect(lo, hi, _SCALE, bits-_GUARD)


def _interval(a, b, bits):
    """Choose a block window or a short leading interval.

    When the combined significant lengths are at most bits+32, it is cheaper
    to multiply only the leading 128 bits of each operand. If u and v are
    these prefixes with x and y lower bits omitted, the product is between
    u*v and (u+1)*(v+1) in units of 2**(x+y). The same endpoint agreement
    test applies after checking the interval does not cross a modulus boundary.
    """
    x, y = a.bit_length(), b.bit_length()
    if x+y > bits+32:
        return _band(a, b, bits)
    sx, sy = max(0, x-_GUARD), max(0, y-_GUARD)
    u, v = a >> sx, b >> sy
    lo = u*v
    hi = (u+int(sx > 0))*(v+int(sy > 0))
    shift = sx+sy
    if x+y < bits:
        return lo, hi, False, shift
    remaining = bits-shift
    if lo >> remaining != hi >> remaining:
        return None
    scale = 1 << remaining
    return _reflect(lo & (scale-1), hi & (scale-1), scale, shift)


def _candidate(a, b, bits):
    interval = _interval(a, b, bits)
    if interval is None:
        return None
    lo, hi, reflect, drop = interval
    length = lo.bit_length()
    if length < _WORD or length != hi.bit_length():
        return None
    shift = length-_WORD
    high = lo >> shift
    if high != hi >> shift:
        return None
    tail = (a & _WORD_MASK)*(b & _WORD_MASK)
    return DistanceWords(drop+length, high, (-tail if reflect else tail) & _WORD_MASK)


def _direct(a, b, bits):
    x, y = a.bit_length(), b.bit_length()
    return bits < _DIRECT_BITS or min(x, y) < 128


def distance_words(a, b, bits):
    """Return DistanceWords(bits, high, low) for the exact circular distance.

    Distances shorter than 64 bits use their whole value in both words.
    A zero distance gives (0, 0, 0). Negative exponents raise ValueError.
    """
    a, b, bits = _operands(a, b, bits)
    if not _direct(a, b, bits):
        report = _candidate(a, b, bits)
        if report is not None:
            return report
    return _words(_distance(a, b, bits))


def _low_threshold(a, b, bits, threshold):
    """Answer from a smaller modulus when possible, otherwise return None.

    For k < n, both 2**n Z and 2**(n-1) + 2**n Z are subsets of 2**k Z.
    Their distances from a*b are D_n and 2**(n-1)-D_n. Thus each is at
    least D_k. For a threshold near half, adding one to the reflected
    threshold makes the rejection strict, preserving equality.
    """
    near_half = threshold.bit_length() >= bits-1
    goal = (1 << (bits-1))-threshold+1 if near_half else threshold
    if goal <= 0:
        return False
    k = max(64, goal.bit_length()+16)
    if k >= bits//2:
        return None
    mask = (1 << k)-1
    x, y = a & mask, b & mask
    if k <= 1024:
        r = (x*y) & mask
        if goal <= r <= (1 << k)-goal:
            return not near_half
        if not r:
            # Both inputs are nonzero. Their product is divisible by
            # 2**k. At scale n it can equal zero or the midpoint only
            # when the total valuation is >= n or exactly n-1.
            z = (a & -a).bit_length()+(b & -b).bit_length()-2
            return z == bits-1 if near_half else z < bits
    elif min(x.bit_length(), y.bit_length()) >= 128:
        interval = _interval(x, y, k)
        if interval is not None:
            lo, _, _, drop = interval
            if (goal-1) >> drop < lo:
                return not near_half
    return None


def _threshold(a, b, bits, threshold, screen):
    a, b, bits = _operands(a, b, bits)
    threshold = index(threshold)
    if threshold <= 0:
        return True
    if threshold.bit_length() > bits:
        return False
    if not _direct(a, b, bits):
        if screen and a.bit_length()+b.bit_length() > bits+32:
            answer = _low_threshold(a, b, bits, threshold)
            if answer is not None:
                return answer
        interval = _interval(a, b, bits)
        if interval is not None:
            lo, hi, _, shift = interval
            previous = (threshold-1) >> shift
            if previous < lo:
                return True
            if previous >= hi:
                return False
    return _distance(a, b, bits) >= threshold


def distance_at_least(a, b, bits, threshold):
    """Decide min_k |a*b - k*2**bits| >= threshold exactly.

    A short low product can settle loose thresholds near zero or half.
    Otherwise use the guarded interval with full multiplication on doubt.
    """
    return _threshold(a, b, bits, threshold, True)


def _guarded_threshold(a, b, bits, threshold):
    """Same full-width guard, skipping the low-modulus shortcut."""
    return _threshold(a, b, bits, threshold, False)


def modular_high(a, b, bits, width=64):
    """Return the top width bits of (a*b) mod 2**bits, counting leading zeros.

    Require 0 <= width <= bits. Widths over 64 use the direct product.
    The returned integer must fit in memory.
    """
    a, b, width = index(a), index(b), index(width)
    negative = (a < 0) != (b < 0)
    a, b, bits = _operands(a, b, bits)
    if not 0 <= width <= bits:
        raise ValueError("width must lie between zero and bits")
    if not width:
        return 0
    if width <= _WORD and not _direct(a, b, bits):
        interval = _interval(a, b, bits)
        if interval is not None:
            lo, hi, reflect, drop = interval
            shift = bits-drop-width
            if negative == reflect:
                if lo >> shift == hi >> shift:
                    return lo >> shift
            elif lo > 0:
                # Right shifting a negative integer rounds down. Applying
                # the output mask afterwards gives exactly the top bits
                # of its reduction, even if omitted low bits are nonzero.
                if (-lo) >> shift == (-hi) >> shift:
                    return ((-lo) >> shift) & ((1 << width)-1)
    product = a*b
    if negative:
        product = -product
    high = product >> (bits-width)
    # A huge exponent and a short positive product need no huge mask.
    if high >= 0 and high.bit_length() <= width:
        return high
    return high & ((1 << width)-1)


def _examples():
    from random import Random
    rng = Random(907421)
    for bits in range(5):
        m = 1 << bits
        for a in range(-m, m+1):
            for b in range(-m, m+1):
                yield a, b, bits
    for bits in (7, 31, 63, 64, 65, 127, 128, 129, 255, 511, 1023, 1024,
                 1025, 2048, 4095, *range(4096, 4104), 5119, 5120, 5121,
                 8191, 8192, 8193, 12283, 16384, 32769):
        m = 1 << bits
        k = m-1
        # Congruences at and immediately around wraps, reflection points,
        # exact powers, leading-word boundaries, and small positive residues.
        for b in (0, 1, 2, m, k, m//2-1, m//2, m//2+1, m//4-1, m//4,
                  m//4+1, (m>>63)+1, k-((m>>3)+(m>>66))):
            yield k, -b, bits
        for j in range(4):
            a = rng.getrandbits(bits+11*j)
            b = rng.getrandbits(bits+17*j)
            yield -a if j&1 else a, -b if j&2 else b, bits
        # Short first operand and a truncated last block.
        yield rng.getrandbits(bits//3), rng.getrandbits(bits), bits
        if bits >= _DIRECT_BITS:
            for excess in (-1, 0, 1, 31, 32, 33):
                x = bits//2
                y = bits-x+excess
                yield (1 << (x-1)) | rng.getrandbits(x-1), -((1 << (y-1)) | rng.getrandbits(y-1)), bits
            yield rng.getrandbits(bits//2), rng.getrandbits(bits//3), bits


def check():
    """Deterministic signed, unaligned, threshold and fallback checks."""
    cases = guarded = fallback = small = thresholds = signed = prefixes = 0
    for a, b, bits in _examples():
        # Independent signed modular arithmetic. The fast paths use
        # nonnegative operands and never divide by a large modulus.
        modulus = 1 << bits
        product = a*b
        residue = product % modulus if bits < 8192 else product-((product >> bits) << bits)
        d = min(residue, modulus-residue)
        n = d.bit_length()
        expected = (n, d >> max(0, n-64), d % (1 << 64))
        if full_words(a, b, bits) != expected or distance_words(a, b, bits) != expected:
            raise AssertionError(("distance fields", cases, bits))
        x, y, _ = _operands(a, b, bits)
        if _direct(x, y, bits):
            small += 1
        else:
            attempt = _candidate(x, y, bits)
            if attempt is None:
                fallback += 1
            else:
                if attempt != expected:
                    raise AssertionError(("guard", cases, bits))
                guarded += 1
            band = _interval(x, y, bits)
            if band is not None:
                lo, hi, _, drop = band
                if not lo << drop <= d <= hi << drop:
                    raise AssertionError(("enclosure", cases, bits))
        targets = (d-1, d, d+1, modulus//5)
        if bits in (4096, 8193):
            half = modulus//2
            edge = (1, 1 << 47, 1 << 1007, 1 << 1008, 1 << 1234)
            targets += edge + tuple(half-t+1 for t in edge) + (half+1,)
        for t in targets:
            if distance_at_least(a, b, bits, t) != (d >= t):
                raise AssertionError(("threshold", cases, bits))
            thresholds += 1
        for width in (0, min(bits, 1), min(bits, 64), min(bits, 75)):
            if modular_high(a, b, bits, width) != residue >> (bits-width):
                raise AssertionError(("modular high bits", cases, bits, width))
            prefixes += 1
        cases += 1
        signed += int(a < 0 or b < 0)
    if min(guarded, fallback, small, signed) == 0:
        raise AssertionError("A required branch did not run")
    for fn, args in ((full_words, (1, 2, -1)), (distance_words, (1, 2, -1)),
                     (distance_at_least, (1, 2, -1, 3))):
        try:
            fn(*args)
        except ValueError:
            pass
        else:
            raise AssertionError("Negative exponent accepted")
    # Force a zero low product at three distinct full-modulus outcomes.
    for valuation in (4094, 4095, 4096):
        a, b = (1 << 4095)+(1 << 2048), -(1 << (valuation-2048))
        d = 1 << valuation if valuation < 4096 else 0
        for t in (1, 1 << 4095):
            if distance_at_least(a, b, 4096, t) != (d >= t):
                raise AssertionError("Zero low product")
            thresholds += 1
    for width in (-1, 65):
        try:
            modular_high(1, 2, 64, width)
        except ValueError:
            pass
        else:
            raise AssertionError("Invalid output width accepted")
    huge = 1 << 100
    if (modular_high(2, 3, huge, huge) != 6
            or modular_high(-2, 3, huge, 64) != _WORD_MASK
            or distance_words(-2, 3, huge) != (3, 6, 6)):
        raise AssertionError("Wide implicit modulus")
    return {"cases":cases, "direct":small, "certified":guarded,
            "fallback":fallback, "signed":signed, "thresholds":thresholds, "prefixes":prefixes}


def _bench_rows(quick):
    # Each entry gives operand width, number of operations per timing sample,
    # number of timing samples per implementation, and case type.
    if quick:
        return ((1024, 12, 5, "small"), (16384, 4, 5, "regular"),
                (65537, 2, 5, "regular"), (131072, 1, 5, "regular"),
                (16384, 4, 5, "unreduced"), (8192, 4, 5, "ambiguous"))
    return ((1024, 120, 9, "small"), (16384, 20, 9, "regular"),
            (65537, 6, 9, "regular"), (131072, 4, 9, "regular"),
            (262144, 2, 9, "regular"), (524288, 1, 9, "regular"),
            (65536, 8, 9, "unreduced"), (32768, 8, 9, "ambiguous"))


def _time_pair(funcs, data, repeats, label, bits):
    from statistics import median
    from time import process_time_ns
    count = len(data)
    times = ([], [])
    for r in range(repeats):
        results = [None, None]
        for j in (r%2, 1-r%2):
            fn = funcs[j]
            start = process_time_ns()
            values = [fn(*args) for args in data]
            elapsed = process_time_ns()-start
            times[j].append(elapsed/count)
            results[j] = values
        if results[0] != results[1]:
            raise AssertionError(("paired timings", bits, r))
    return {"name":label, "bits":bits,
                 "base_ns":float(median(times[0])), "fast_ns":float(median(times[1])),
                 "modulus_bits":data[0][2], "repeats":repeats, "per_trial":count}


def _measure(quick, funcs, label):
    from random import Random
    rng = Random(891707)
    rows = []
    for bits, count, repeats, kind in _bench_rows(quick):
        top = 1 << (bits-1)
        if kind == "ambiguous":
            # (2**n-1)*(2**n-odd) has a tiny residual. The guard declines.
            data = [((2*top-1), -(2*top-2*j-1), bits) for j in range(count)]
        else:
            modulus_bits = 2*bits+1 if kind == "unreduced" else bits
            data = [(top | rng.getrandbits(bits-1), -(top | rng.getrandbits(bits-1)), modulus_bits)
                    for _ in range(count)]
        rows.append(_time_pair(funcs, data, repeats, label+"."+kind, bits))
    return rows


def bench(quick=True):
    """Median CPU nanoseconds over paired trials with alternating order."""
    from random import Random
    rows = _measure(quick, (full_words, distance_words), "modular.distance_words")
    bits, count, repeats = (65537, 8, 5) if quick else (131072, 12, 7)
    from statistics import median
    from time import process_time_ns

    def make_pairs():
        top = 1 << (bits-1)
        rng = Random(354293)
        return [(top | rng.getrandbits(bits-1), -(top | rng.getrandbits(bits-1)))
                for _ in range(count)]

    # Time construction of the whole reproducible fixture separately.
    # The library itself builds no index or persistent table.
    top = 1 << (bits-1)
    setup = []
    for _ in range(repeats):
        start = process_time_ns()
        pairs = make_pairs()
        setup.append(process_time_ns()-start)
    # Independent full products validate both bounded methods outside timing.
    exact = [_distance(a, -b, bits) for a,b in pairs]
    for tag, target in (("small", (1 << 47)+39), ("eighth", 1 << (bits//8)),
                        ("near_half", top-(1 << 34)), ("middle", top//3)):
        data = [(a, b, bits, target) for a, b in pairs]
        expected = [d >= target for d in exact]
        if [distance_at_least(*args) for args in data] != expected:
            raise AssertionError(("threshold reference", tag))
        screened = sum(_low_threshold(a, -b, bits, target) is not None for a,b in pairs)
        row = _time_pair((_guarded_threshold, distance_at_least), data, repeats,
                         "modular.guarded_vs_low."+tag, bits)
        row.update(fixture_setup_ns=median(setup), screened=screened, accepted=sum(expected))
        rows.append(row)
    return rows


@contextmanager
def native_words():
    """Yield a drop-in distance_words function with an optional native band.

    Compiles the bundled C source in a fresh temporary directory using CC
    or cc. Use the callable only inside the context. All Python validation
    and the same exact fallback remain in force.
    """
    import ctypes as ct
    import os
    import shlex
    from pathlib import Path
    import subprocess
    import sys
    from tempfile import TemporaryDirectory
    with TemporaryDirectory(prefix="modular-") as temp:
        source = Path(__file__).with_name("modular_words.c")
        library = Path(temp)/"modular_words.so"
        environ = os.environ.copy()
        environ["TMPDIR"] = temp
        environ.setdefault("CLANG_MODULE_CACHE_PATH", str(Path(temp)/"clang"))
        if sys.platform == "darwin" and not environ.get("SDKROOT"):
            environ["SDKROOT"] = subprocess.check_output(
                ["xcrun", "--show-sdk-path"], text=True, env=environ).strip()
        flags = ["-dynamiclib"] if sys.platform == "darwin" else ["-fPIC", "-shared"]
        command = [*shlex.split(os.environ.get("CC", "cc")), "-std=c11", "-O3", "-Wall", "-Wextra",
                   *flags, str(source), "-o", str(library)]
        subprocess.run(command, check=True, env=environ)
        engine = ct.CDLL(str(library)).modular_words
        engine.argtypes = [ct.c_char_p, ct.c_size_t, ct.c_char_p, ct.c_size_t,
                           ct.c_uint64, ct.POINTER(ct.c_uint64)]
        engine.restype = ct.c_int

        def attempt(a, b, bits):
            # ctypes silently narrows integers. Use the exact fallback
            # whenever the C interface cannot represent the exponent.
            if not 0 <= bits <= (1 << 63)-1:
                return None
            if a.bit_length() > b.bit_length():
                a, b = b, a
            u = a.to_bytes((a.bit_length()+7)//8, "little")
            v = b.to_bytes((b.bit_length()+7)//8, "little")
            out = (ct.c_uint64*3)()
            status = engine(u, len(u), v, len(v), bits, out)
            if status < 0:
                raise ValueError("Native input lengths rejected")
            return DistanceWords(*out) if status else None

        def accelerated(a, b, bits):
            a, b, bits = _operands(a, b, bits)
            if not _direct(a, b, bits):
                if a.bit_length()+b.bit_length() <= bits+32:
                    result = _candidate(a, b, bits)
                else:
                    result = attempt(a, b, bits)
                if result is not None:
                    return result
            return _words(_distance(a, b, bits))

        accelerated.attempt = attempt
        yield accelerated


def _verify_native(fast):
    from random import Random
    cases = guarded = declined = 0
    def extra():
        # Sweep every limb alignment and include short and unbalanced inputs.
        rng = Random(731303)
        for bits in range(128, 512):
            yield rng.getrandbits(bits), -rng.getrandbits(bits), bits
            yield rng.getrandbits(bits//2), rng.getrandbits(bits), bits
            yield 1, (1 << (bits-1))-1, bits
    from itertools import chain
    for a, b, bits in chain(_examples(), extra()):
        expected = full_words(a, b, bits)
        if fast(a, b, bits) != expected:
            raise AssertionError(("native report", cases, bits))
        x, y, _ = _operands(a, b, bits)
        candidate = fast.attempt(x, y, bits)
        if candidate is None:
            declined += 1
        else:
            if candidate != expected:
                raise AssertionError(("native interval", cases, bits))
            guarded += 1
        cases += 1
    if not guarded or not declined:
        raise AssertionError("Both native guard outcomes must be exercised")
    return {"cases":cases, "certified":guarded, "declined":declined}


def check_native():
    """Opt-in native differential checks, including the fallback."""
    with native_words() as fast:
        return _verify_native(fast)


def bench_native(quick=True):
    """Portable guard versus native guard. Includes Python conversion cost."""
    with native_words() as fast:
        return _measure(quick, (distance_words, fast), "modular.portable_vs_native")


if __name__ == "__main__":
    import argparse
    import json
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--full", action="store_true", help="run the longer benchmark")
    parser.add_argument("--native", action="store_true", help="also compile and test the optional C helper")
    args = parser.parse_args()
    data = {"check":check(), "bench":bench(quick=not args.full)}
    if args.native:
        with native_words() as fast:
            data["check_native"] = _verify_native(fast)
            data["bench_native"] = _measure(not args.full, (distance_words, fast),
                                            "modular.portable_vs_native")
    print(json.dumps(data, indent=2))
