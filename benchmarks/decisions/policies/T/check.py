"""Deterministic answer and storage checks. Run beside policy.py."""

import operator
from random import Random

import policy


MAX = (1 << 63) - 1
OPS = (operator.lt, operator.le, operator.eq, operator.ne, operator.gt, operator.ge)


class Reply(tuple):
    """Unhashable, immutable and unusable as a condition or comparison key."""
    __slots__ = ()
    __hash__ = None

    def forbidden(self, *args):
        raise AssertionError("opaque reply used by the evaluator")

    __bool__ = __eq__ = __ne__ = __lt__ = __le__ = __gt__ = __ge__ = forbidden


def typed(value):
    if type(value) in (tuple, Reply):
        return type(value), tuple(map(typed, value))
    if value is None or type(value) in (int, bool):
        return type(value), value
    raise AssertionError(f"unexpected result type {type(value)}")


def check_index(fn):
    owners = set(fn.recent) | set(fn.protected)
    assert len(owners) == len(fn.recent) + len(fn.protected) <= 128
    assert len(fn.starts) == len(fn.spans) <= 256
    assert len(fn.protected) <= 96
    found = {owner: [] for owner in owners}
    end = -1
    for start, (lo, hi, record) in zip(fn.starts, fn.spans):
        assert start == lo and end < lo <= hi <= MAX
        found[record].append(lo)
        end = hi
    for owner in owners:
        assert owner.protected == (owner in fn.protected)
        assert found[owner] and tuple(found[owner]) == owner.starts
    assert fn.last[2] in owners and any(fn.last is span for span in fn.spans)


def run(label, solve, inputs, expected=None, inspect=False, show=True):
    fn = policy.make(solve)
    saved = []
    for i, x in enumerate(inputs):
        want = typed(solve(x))
        got = fn(x)
        if typed(got) != want:
            raise AssertionError((label, i, x, want, typed(got)))
        saved.append((x, got, want))
        if inspect:
            check_index(fn)
    calls, bypassed = fn.evaluations, fn.direct
    del fn
    for x, got, want in saved:
        if typed(got) != want:
            raise AssertionError(("saved reply", label, x, want, typed(got)))
    if expected is not None and calls != expected:
        raise AssertionError((label, "evaluations", expected, calls))
    if show:
        print(label, "direct", len(saved), "policy", calls, "of which uncached", bypassed,
              "distinct", len({row[0] for row in saved}))
    return len(saved), calls


def single(op, bound, reverse):
    def solve(x):
        return op(bound, x) if reverse else op(x, bound)
    return solve


def comparisons():
    total = calls = 0
    for bound in (-(1 << 4096), -1, 0, 1, 7, MAX - 1, MAX, 1 << 4096):
        points = [0, MAX, 1, MAX - 1, 6, 7, 8]
        for op in OPS:
            for reverse in (False, True):
                label = (op.__name__, bound, reverse)
                solve = single(op, bound, reverse)
                n, k = run(label, solve, points + points[::-1], inspect=True, show=False)
                assert k <= 2, label
                total += n
                calls += k
    print("both operand orders", "direct", total, "policy", calls)


def branching(rules):
    def solve(x):
        code = 0
        for op, offset, reverse in rules:
            cut = offset + code % 7
            bit = op(cut, x) if reverse else op(x, cut)
            code = 2 * code + bit
        if 4 <= x < 30 and x != 17:
            return Reply((code, x == 5, 23 < x))
        if x == 17:
            return None
        return False
    return solve


def interleaved(rng):
    def rules():
        return tuple((rng.choice(OPS), rng.randrange(-9, 70), rng.randrange(2))
                     for _ in range(18))

    calls = 0
    for _ in range(5):
        a, b = branching(rules()), branching(rules())
        first, second = policy.make(a), policy.make(b)
        points = [*range(65), MAX, MAX - 1]
        rng.shuffle(points)
        saved = []
        for x in points:
            for fn, solve in ((first, a), (second, b)):
                got, want = fn(x), typed(solve(x))
                assert typed(got) == want, (x, want, typed(got))
                saved.append((got, want))
                check_index(fn)
        calls += first.evaluations + second.evaluations
        del fn, first, second
        for got, want in saved:
            assert typed(got) == want
    print("interleaved branches", "direct", 10 * len(points), "policy", calls)


JOBS = tuple(2 + (37 * j + j * j) % 51 for j in range(80))


def schedule(x):
    # A volume forecast selects staffed lanes for the current queue.
    lanes = 1
    while lanes < 16 and 128 * lanes < x:
        lanes += 1
    busy = [0] * lanes
    for duration in JOBS:
        free = busy.index(min(busy))
        busy[free] += duration
    return Reply((lanes, tuple(busy)))


def calendar(x):
    for day in range(3, 512, 8):
        if day != x:
            continue
        return False
    return None


def dense_calendar(x):
    base = 0 if x < 512 else (512 if x < 1024 else 1024)
    for day in range(base + 1, base + 302, 2):
        if x == day:
            return Reply((base, True))
    if base + 1 != x and base + 300 <= x:
        return False
    return None


def buckets(width):
    def solve(x):
        lo, hi = 0, 4096
        while hi - lo > 1:
            mid = (lo + hi) // 2
            if x < mid * width:
                hi = mid
            else:
                lo = mid
        return lo % 11
    return solve


def main():
    rng = Random(1)
    run("empty stream", lambda x: False, (), 0)
    run("no comparisons", lambda x: None, (0, MAX, 52, 0), 1, True)
    comparisons()
    interleaved(rng)
    forecasts = list(range(1, 2049))
    rng.shuffle(forecasts)
    run("queue scheduling", schedule, forecasts, 16)
    run("same forecast", schedule, (640,) * 100, 1)
    run("calendar", calendar, range(512), 65, True)
    days = list(range(1536))
    rng.shuffle(days)
    run("fragment pressure", dense_calendar, [0, 512, 1024, 0] + days, inspect=True)
    bucket = buckets(1)
    run("cheap distinct", bucket, rng.sample(range(4095), 512), 512)
    run("singleton cycle", bucket, list(range(129)) * 3, 131, True)
    cycle = [2 * i + shift for shift in (0, 1, 0) for i in range(129)]
    run("two-point cycle", buckets(2), cycle, 387, True)
    run("change after scan", bucket, list(range(128)) + [300] * 16, 136, True)
    hot = list(range(96))
    run("reused set across scan", bucket, hot * 2 + list(range(500, 900)) + hot,
        496, True)
    print("All direct answers and saved replies matched.")


if __name__ == "__main__":
    main()
