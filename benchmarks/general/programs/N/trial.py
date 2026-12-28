"""Cumulative integer rounding over affine schedules. Python 3.10+."""

from itertools import repeat
from math import gcd
from operator import floordiv
from random import Random


def _scan(n, m, a, b):
    """Sum floor((a*i+b)/m) for 0 <= i < n using a lazy builtin loop."""
    if not n:
        return 0
    if not a or n == 1:
        return n*(b//m)
    if n == 2:
        return b//m + (a+b)//m
    return sum(map(floordiv, range(b, b+n*a, a), repeat(m)))


def _crossings(n, m, a, b):
    """Count points above each crossed integer level in one pass."""
    q, a = divmod(a, m)
    if a+a > m:
        b += a*(n-1)
        a = m-a
        q -= 1
    k, b = divmod(b, m)
    height = ((n-1)*a + b)//m
    answer = q*(n*(n-1)//2) + n*(k+height)
    if height:
        # First index reaching level j is ceil((j*m-b)/a), j starts at 1.
        answer -= _scan(height, a, m, m-b+a-1)
    return answer


def _jump(n, m, a, b):
    """Repeatedly exchange the index and quotient axes. No per-tick storage."""
    answer = 0
    while n > 8:
        q, a = divmod(a, m)
        if a+a > m:
            # Reverse the residual progression to use the smaller slope.
            b += a*(n-1)
            a = m-a
            q -= 1
        k, b = divmod(b, m)
        answer += n*(q*(n-1) + 2*k)//2
        n, b = divmod(n*a + b, m)
        if not n:
            return answer
        m, a = a, m
    return answer + _scan(n, m, a, b)


def _reduce(n, m, a, b, tail):
    """Remove complete residue periods, using the shorter partial period."""
    if n <= 8 or not a:
        return _scan(n, m, a, b)
    g = gcd(a, m)
    period = m//g
    if 2*n <= period:
        return tail(n, m, a, b)
    whole = ((n + period//2)//period)*period
    # Each period's residues are b%g, b%g+g, ..., b%g+m-g, in some order.
    total = whole*(2*(b-b%g) + (whole-1)*a - m + g)//(2*m)
    if n == whole:
        return total
    if n < whole:
        return total - tail(whole-n, m, a, b+n*a)
    return total + tail(n-whole, m, a, b+whole*a)


def _control(n, m, a, b):
    return _reduce(n, m, a, b, _crossings)


def floor_total(n, m, a, b):
    """Sum (a*i+b)//m at n consecutive indices from 0. Require n>=0, m>0."""
    return _reduce(n, m, a, b, _jump)


def _raster(window, faces, total):
    lo, hi = window
    counts = []
    for top, bottom, left, right, end_left, end_right in faces:
        start = max(top, lo)
        n = min(bottom, hi) - start
        if n <= 0:
            counts.append(0)
            continue
        # Each boundary is ceil(edge(row+1/2)-1/2) for a half-open span.
        h = bottom - top
        offset = 2*(start-top) + 1
        dl, dr = end_left-left, end_right-right
        left_sum = total(n, 2*h, 2*dl, offset*dl+h-1)
        right_sum = total(n, 2*h, 2*dr, offset*dr+h-1)
        counts.append(n*(right-left) + right_sum-left_sum)
    return tuple(counts)


def _storage(settings, batches, total):
    block, size = settings
    reports = []
    for n, change in batches:
        # Each version occupies its own whole blocks, after the size change.
        blocks = total(n, block, change, size+change+block-1)
        logical = n*size + change*(n*(n+1)//2)
        size += n*change
        reports.append((size, blocks, blocks*block-logical))
    return tuple(reports)


def _shutter(settings, bursts, total):
    period, phase = settings
    reports = []
    for n, step, opening, width in bursts:
        # Count sample instants inside the pulse, including wraparound.
        b = phase-opening
        hits = total(n, period, step, b) - total(n, period, step, b-width)
        phase = (phase + n*step) % period
        reports.append((hits, phase))
    return tuple(reports)


def _dimmer(level, edits, total):
    reports = []
    for duration, target, shown in edits:
        # A cue can interrupt a fade. Restart at its actual integer level.
        delta = target-level
        duty = total(shown, duration, delta, level*duration)
        level += shown*delta//duration
        reports.append((level, duty))
    return tuple(reports)


def _run(payload, total):
    task, settings, events = payload
    if task == "raster":
        return _raster(settings, events, total)
    if task == "storage":
        return _storage(settings, events, total)
    if task == "shutter":
        return _shutter(settings, events, total)
    if task == "dimmer":
        return _dimmer(settings, events, total)
    raise ValueError(task)


def direct(payload):
    return _run(payload, _scan)


def strong(payload):
    return _run(payload, _control)


def optimized(payload):
    return _run(payload, floor_total)


def label():
    return ("Pixel counts for clipped trapezoids on a print strip",
            "Allocated blocks and slack across file versions",
            "Camera samples landing in periodic light pulses",
            "Brightness totals of short interrupted dimmer fades")


def cases(seed):
    rng = Random(seed)

    def pick(lo, hi):
        return lo + (rng.getrandbits(32)*(hi-lo+1) >> 32)

    window = (pick(0, 900), pick(7600, 8500))
    faces = []
    for _ in range(5):
        top, bottom = pick(-6500, 3100), pick(5500, 15700)
        a, b = pick(-500, 9200), pick(-500, 9200)
        faces.append((top, bottom, a, a+pick(700, 9000), b, b+pick(700, 9000)))

    allocation = (16384, pick(250_000_000, 300_000_000))
    # Start with aligned batches, then allow irregular sizes.
    aligned = (16*pick(400, 650), 1024*pick(1, 4))
    versions = (aligned,) + tuple((pick(6400, 10500), sign*pick(900, 7400))
                                 for sign in (-1, 1, -1, 1, -1, 1))
    shutter = (40000, pick(0, 39999))
    locked = (8*pick(800, 1225), 5000*pick(3, 8), pick(0, 39999), pick(2000, 32000))
    bursts = (locked,) + tuple((pick(6400, 9800), pick(12000, 42000),
                                pick(0, 39999), pick(2000, 32000)) for _ in range(3))

    initial = pick(0, 4095)
    edits = []
    for _ in range(384):
        duration = pick(1, 20)
        edits.append((duration, pick(0, 4095), pick(1, duration)))

    return {"first": ("raster", window, tuple(faces)),
            "second": ("storage", allocation, versions),
            "third": ("shutter", shutter, bursts),
            "adverse": ("dimmer", initial, tuple(edits))}
