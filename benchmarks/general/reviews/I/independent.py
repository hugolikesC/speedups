"""Range probes for short sequences of Boolean validity checks. Python 3.10+."""
from functools import cache


def first(n, find, start):
    """Visit the suffix first and then the prefix, returning a bad index or -1."""
    if start == n:
        start = 0
    i = find(start, n)
    return find(0, start) if i < 0 and start else i


class Window:
    """One per stream. Expected probe count sets only a width cap."""

    __slots__ = ("offset", "left", "width")

    def __init__(self, budget=60, attempts=1):
        if type(budget) is not int or budget < 0:
            raise ValueError("budget must be a nonnegative integer")
        if type(attempts) is not int or attempts < 1:
            raise ValueError("attempts must be a positive integer")
        self.offset = None
        self.left = budget
        self.width = max(1, budget // attempts)

    def __call__(self, n, find, origin=0, *, start=0):
        """find(a,b) returns the first bad index in [a,b), or -1 on a miss."""
        r = self.left
        if r and (offset := self.offset) is not None:
            p = origin + offset
            if 0 <= p < n:
                # Even a direct check that stops in the suffix submits this much.
                width = min(r, self.width, n - start if start < n else n)
                a = max(0, p - width // 2)
                b = min(n, p + (width + 1) // 2)
                i = find(a, b)
                if i >= 0:
                    self.left = r - (i - a)
                    self.offset = i - origin
                    return False
                self.left = 0
                return first(n, find, start) < 0
        i = first(n, find, start)
        if r and i >= 0:
            self.offset = i - origin
        return i < 0


# Competitors use the same packed status array and the same caller's origin.
FPS = 60


class Full:
    def __call__(self, n, find, origin):
        return find(0, n) < 0


class Anchored:
    def __call__(self, n, find, origin):
        return first(n, find, origin) < 0


class Blocks:
    """One-second fields. A negative rank selects plain circular order."""

    def __init__(self, rank=0):
        self.rank = rank

    def __call__(self, n, find, origin):
        size = (n + FPS - 1) // FPS
        start = origin // FPS

        def fails(rank):
            a = ((start + rank) % size) * FPS
            return find(a, min(n, a + FPS)) >= 0

        d = self.rank
        guess = 0 < d < size
        if guess and fails(d):
            return False
        for k in range(size):
            if guess and k == d:
                continue
            if fails(k):
                if d >= 0:
                    self.rank = -1 if guess and k < d else k
                return False
        if d >= 0:
            self.rank = 0
        return True


class Retry:
    """Unlimited retries with a point read or a fixed-width range."""

    def __init__(self, width, relative=True):
        self.width = width
        self.relative = relative
        self.offset = None

    def __call__(self, n, find, origin, *, start=0):
        if not self.relative:
            origin = 0
        offset = self.offset
        if offset is not None:
            p = origin + offset
            if 0 <= p < n:
                w = self.width
                if w == 1:
                    if find.bad_at(p):
                        return False
                else:
                    i = find(max(0, p - w // 2), min(n, p + (w + 1) // 2))
                    if i >= 0:
                        self.offset = i - origin
                        return False
        i = first(n, find, start)
        if i >= 0 or offset is not None:
            self.offset = None if i < 0 else i - origin
        return i < 0


class AnchoredRetry(Retry):
    def __call__(self, n, find, origin):
        return super().__call__(n, find, origin, start=origin)


class AnchoredWindow(Window):
    def __call__(self, n, find, origin):
        return super().__call__(n, find, origin, start=origin)


class Search:
    """Count abstract search distances, submitted spans and primitive calls."""

    def __init__(self, data):
        self.data = data
        self.distance = self.span = self.ranges = self.points = 0

    def __call__(self, a, b):
        assert 0 <= a <= b <= len(self.data)
        i = self.data.find(b"\xff", a, b)
        self.distance += b - a if i < 0 else i + 1 - a
        self.span += b - a
        self.ranges += 1
        return i

    def bad_at(self, p):
        assert 0 <= p < len(self.data)
        self.distance += 1
        self.span += 1
        self.points += 1
        return self.data[p] == 255


@cache
def tracked(plan):
    """Count plan field reads and assignments, including same-value writes."""
    class Measured(plan):
        reads = writes = 0

        def __getattribute__(self, name):
            if name in ("left", "offset", "rank", "width", "relative"):
                object.__setattr__(self, "reads", self.reads + 1)
            return object.__getattribute__(self, name)

        def __setattr__(self, name, value):
            object.__setattr__(self, "writes", self.writes + 1)
            object.__setattr__(self, name, value)

    return Measured


PLANS = {
    "full": (Full, ()),
    "anchor": (Anchored, ()),
    "plain": (Blocks, (-1,)),
    "blocks": (Blocks, ()),
    "absolute": (Retry, (1, False)),
    "point": (Retry, (1,)),
    "fixed13": (Retry, (13,)),
    "fixed60": (Retry, (60,)),
    "bounded": (Window, (60,)),
    "anchor13": (AnchoredRetry, (13,)),
    "anchor60": (AnchoredRetry, (60,)),
    "anchorB": (AnchoredWindow, (60,)),
    "share": (AnchoredWindow, (60, 4)),
}


def run(rows, expected):
    """One fresh plan of each kind. Keep every answer beyond the plan lifetime."""
    saved, counts = {}, {}
    for name, (make, args) in PLANS.items():
        plan = tracked(make)(*args)
        setup = plan.writes
        d = s = r = p = 0
        answers, trace = [], []
        for index, (origin, data) in enumerate(rows):
            search = Search(data)
            ok = plan(len(data), search, origin)
            assert type(ok) is bool
            answers.append((index, ok))
            d += search.distance
            s += search.span
            r += search.ranges
            p += search.points
            trace.append((d, s, r, p, setup, plan.reads, plan.writes - setup))
        del plan
        saved[name] = tuple(answers)
        counts[name] = trace
    assert all(output == expected for output in saved.values())
    for base, plan in (("full", "bounded"), ("anchor", "anchorB"), ("anchor", "share")):
        for direct, trial in zip(counts[base], counts[plan]):
            assert trial[0] <= direct[0] + 60 and trial[1] <= direct[1] + 60
            assert trial[2] <= direct[2] + 1
    for plain, blocks in zip(counts["plain"], counts["blocks"]):
        assert blocks[2] <= plain[2] + 1
    return counts


def witness():
    plan = Window(4)
    extra = calls = 0
    for bad in ((5,), (0, 5), (0, 5), (0,), (), (7,)):
        data = bytes(255 if k in bad else 0 for k in range(8))
        find = Search(data)
        assert plan(8, find) is (not bad)
        extra += find.distance - (min(bad) + 1 if bad else 8)
        calls += find.ranges - 1
    assert (extra, calls, plan.left) == (4, 1, 0)
    # Missing immediately spends the entire allowance on a duplicated range.
    plan = Window(4)
    searches = (Search(b".....\xff.."), Search(b"........"))
    assert [plan(8, find) for find in searches] == [False, True]
    assert sum(find.span for find in searches) == 2 * 8 + 4
    assert sum(find.distance for find in searches) == 6 + 8 + 4
    assert sum(find.ranges for find in searches) == 3


def exhaustive():
    checked = 0
    budgets = [(r, w) for r in range(6) for w in range(1, max(1, r) + 1)]
    for n in range(6):
        for mask in range(1 << n):
            data = bytes(255 if mask >> k & 1 else 0 for k in range(n))
            for origin in range(n + 1):
                for start in range(n + 1):
                    order = (*range(start, n), *range(start))
                    raw = next((j for j in order if mask >> j & 1), -1)
                    direct = order.index(raw) + 1 if raw >= 0 else n
                    calls = 1 + int(0 < start < n and raw < start)
                    span = n if calls == 2 or start == n else n - start
                    for offset in (None, *range(-n - 1, n + 2)):
                        for r, width in budgets:
                            plan = Window(r)
                            plan.offset = offset
                            plan.width = width
                            find = Search(data)
                            assert plan(n, find, origin, start=start) is (mask == 0)
                            assert 0 <= plan.left <= r
                            assert find.distance - direct <= r - plan.left
                            assert find.span - span <= r - plan.left
                            assert find.ranges - calls <= int(r > 0 and plan.left == 0)
                            checked += 1
    return checked


def verify(rows):
    return run(rows, tuple((k, 255 not in data) for k, (_, data) in enumerate(rows)))


def drift():
    """Every four-preview jitter trajectory, with room for unclipped probes."""
    from itertools import product

    losses = [0, 0]
    snapshots = {x: bytes(60 + x) + b"\xff" + bytes(60 - x) for x in range(-3, 4)}
    for shifts in product(snapshots, repeat=4):
        for k, attempts in enumerate((1, 4)):
            plan = Window(60, attempts)
            for x in shifts:
                find = Search(snapshots[x])
                assert plan(121, find) is False
            losses[k] += int(plan.left == 0)
    assert losses[0] > 0 and losses[1] == 0
    print("retired before correction in 2401 trajectories, single / shared", *losses)


def variable_lengths():
    from random import Random

    rng = Random(608173)
    sizes = (0, 1, 59, 60, 61, 119, 120, 121, 239, 481)
    for _ in range(64):
        rows = []
        for i in range(20):
            n = rng.choice(sizes)
            data = bytearray(n)
            if n and i % 3:
                for _ in range(1 + i % 4):
                    data[rng.randrange(n)] = 255
            rows.append((rng.randrange(n + 1), bytes(data)))
        verify(rows)


def previews(seed, family):
    from random import Random

    rng = Random(seed)
    n = 180 * FPS
    cut = rng.randrange(12, 64) * FPS
    stationary = rng.randrange(n)
    for i in range(5):
        origin = rng.randrange(20, 100) * FPS
        delta = rng.randint(-3, 3)
        near = origin + cut + delta
        faults = {
            "boundary": [near],
            "middle": [near + FPS // 2],
            "wider": [origin + cut + rng.randint(-10, 10)],
            "stationary": [stationary],
            "scattered": [rng.randrange(n)],
            "masked": [near] if i == 0 else [0, near],
            "clean": [],
        }[family]
        data = bytearray(rng.randbytes(n).replace(b"\xff", b"\x00"))
        if i != 4:
            for pos in faults:
                data[pos] = 255
        yield origin, bytes(data)


def report():
    seeds = range(314159, 314191)
    print("family prefix plan distance span ranges points setup reads updates vs wins ties losses")
    for family in ("boundary", "middle", "wider", "stationary", "scattered", "masked", "clean"):
        trials = [verify(tuple(previews(seed, family))) for seed in seeds]
        for prefix in ((1, 2, 4, 5) if family == "boundary" else (5,)):
            for name in PLANS:
                k = prefix - 1
                totals = tuple(map(sum, zip(*(t[name][k] for t in trials))))
                ref = "anchor" if name in ("anchor13", "anchor60", "anchorB", "share") else "full"
                if name == "blocks":
                    ref = "plain"
                diffs = [t[name][k][0] - t[ref][k][0] for t in trials]
                print(family, prefix, name, *totals, ref, sum(x < 0 for x in diffs),
                      diffs.count(0), sum(x > 0 for x in diffs))


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Enable assertions for verification.")
    witness()
    drift()
    variable_lengths()
    print("verified local transitions", exhaustive())
    report()
