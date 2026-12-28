"""Reuse exact ordered answers over ranges of a decision parameter."""

from bisect import bisect_right
from itertools import accumulate
from random import Random


def label():
    return ("Greedy line ends as a text column resizes",
            "Deadline admission as the initial queue delay changes",
            "Route thinning at nearby distance settings",
            "Deadline admission across widely separated delays")


def cases(seed):
    rng = Random(seed)

    def pick(n):
        return int(rng.random() * n)

    def settings(centers, jitter):
        # Three recurring settings, small adjustments and occasional exact repeats.
        out = []
        for i in range(112):
            if i % 5 == 4:
                out.append(out[-1])
            else:
                out.append(centers[pick(3)] + pick(2*jitter + 1) - jitter)
        return tuple(out)

    def queue():
        due = 0
        rows = []
        for _ in range(104):
            due += 1500 + pick(9300)
            rows.append((2000 + pick(20000), due))
        return tuple(rows)

    advances = tuple(900 + pick(2600) for _ in range(144))
    widths = settings((8300 + pick(500), 11500 + pick(900), 15300 + pick(600)), 42)
    jobs = queue()
    delays = settings((18000 + pick(8000), 73000 + pick(5000), 154000 + pick(8000)), 105)
    x = y = 0
    points = [(x, y)]
    for i in range(95):
        x += (1100 + pick(3700)) * (1 if i // 18 % 2 == 0 else -1)
        y += pick(5401) - 2200
        points.append((x, y))
    radii = settings((8400 + pick(900), 16700 + pick(1200), 26000 + pick(1500)), 88)
    other = queue()
    span = other[-1][1] // 130
    sweep = tuple(i*span + pick(span) for i in range(112))
    return {"first": ("wrap", advances, widths),
            "second": ("admit", jobs, delays),
            "third": ("route", tuple(points), radii),
            "adverse": ("admit", other, sweep)}


def _wrap(advances, width):
    ends = []
    used = 0
    for i, size in enumerate(advances):
        total = used + size
        if used and width < total:
            ends.append(i)
            used = size
        else:
            used = total
    if advances:
        ends.append(len(advances))
    return tuple(ends)


def _admit(jobs, delay):
    accepted = []
    elapsed = 0
    for i, (duration, due) in enumerate(jobs):
        finish = elapsed + duration
        if delay <= due - finish:
            elapsed = finish
            accepted.append((i, finish))
    return tuple(accepted)


def _route(points, squared_radius):
    if len(points) < 3:
        return points
    kept = [points[0]]
    x, y = points[0]
    for point in points[1:-1]:
        dx, dy = point[0] - x, point[1] - y
        if squared_radius <= dx*dx + dy*dy:
            kept.append(point)
            x, y = point
    kept.append(points[-1])
    return tuple(kept)


def _job(payload):
    tag, rows, params = payload
    if tag == "wrap":
        return _wrap, rows, params
    if tag == "admit":
        return _admit, rows, params
    if tag == "route":
        return _route, rows, tuple(r*r for r in params)
    raise ValueError("unknown application")


def direct(payload):
    solve, rows, params = _job(payload)
    return tuple(solve(rows, x) for x in params)


def _jump(prefix, width):
    # Find each maximal line in one search. Oversize tokens stand alone.
    end = 0
    last = len(prefix) - 1
    ends = []
    while end < last:
        end = bisect_right(prefix, prefix[end] + width, end + 2) - 1
        ends.append(end)
    return tuple(ends)


def _dispatch(compiled, delay):
    now = delay
    accepted = []
    for i, duration, latest in compiled:
        if now <= latest:
            now += duration
            accepted.append((i, now - delay))
    return tuple(accepted)


def _memo(solve, rows, params):
    if solve is _wrap:
        rows = tuple(accumulate(rows, initial=0))
        solve = _jump
    elif solve is _admit:
        rows = tuple((i, d, due - d) for i, (d, due) in enumerate(rows) if d <= due)
        solve = _dispatch
    cache = {}
    out = []
    for x in params:
        answer = cache.get(x)
        if answer is None:
            answer = solve(rows, x)
            cache[x] = answer
        out.append(answer)
    return tuple(out)


def strong(payload):
    return _memo(*_job(payload))


class _Range:
    """Record the half-open intersection of all observed integer comparisons."""
    __slots__ = ("value", "lo", "hi")

    def __init__(self, value):
        self.value = value
        self.lo = 0
        self.hi = 1 << 512  # A nonnegative 256-bit radius may have been squared.

    def __lt__(self, cutoff):
        if self.value < cutoff:
            if cutoff < self.hi:
                self.hi = cutoff
            return True
        if cutoff > self.lo:
            self.lo = cutoff
        return False

    def __le__(self, cutoff):
        if self.value <= cutoff:
            if cutoff < self.hi:
                self.hi = cutoff + 1
            return True
        if cutoff >= self.lo:
            self.lo = cutoff + 1
        return False


def _reuse(solve, rows, params):
    lower, bands, out = [], [], []
    misses = 0
    for j, x in enumerate(params):
        i = bisect_right(lower, x) - 1
        if i >= 0 and x < bands[i][0]:
            out.append(bands[i][1])
            misses = 0
            continue
        if misses == 6 or len(bands) == 16:
            out.extend(_memo(solve, rows, params[j:]))
            break
        probe = _Range(x)
        answer = solve(rows, probe)
        out.append(answer)
        lower.insert(i + 1, probe.lo)
        bands.insert(i + 1, (probe.hi, answer))
        misses += 1
    return tuple(out)


def optimized(payload):
    return _reuse(*_job(payload))
