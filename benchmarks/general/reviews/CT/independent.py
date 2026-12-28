"""Online queries for the frontmost style at an integer timeline position."""

from bisect import bisect_right
from collections import Counter, deque
from heapq import heappop, heappush
from itertools import product
from random import Random


def scan(layers, m, x):
    for start, end, style in layers:
        m["visits"] += 1
        m["tests"] += 1
        if x < start:
            continue
        m["tests"] += 1
        if x < end:
            return style
    return 0


class Probe:
    """The scalar x < c fragment needed by the direct implementation."""
    __slots__ = ("x", "lo", "hi", "m")

    def __init__(self, x, m):
        self.x, self.m = x, m
        self.lo, self.hi = float("-inf"), float("inf")

    def __lt__(self, c):
        self.m["cuts"] += 1
        if self.x < c:
            self.hi = min(self.hi, c)
            return True
        self.lo = max(self.lo, c)
        return False


class Proofs:
    """Scalar certificates for pure comparison-only functions returning ints."""

    def __init__(self, fn, m, mode):
        self.fn, self.m, self.mode = fn, m, mode
        self.cache = deque(maxlen=1 if mode == "one" else 4)
        self.streak = self.rest = 0

    def __call__(self, x):
        m = self.m
        paused = self.rest > 0
        if paused:
            self.rest -= 1
        for lo, hi, answer in self.cache:
            m["guards"] += 1
            if lo <= x:
                m["guards"] += 1
                if x < hi:
                    m["hits"] += 1
                    self.streak = 0
                    return answer
        if self.mode == "one" and self.streak == 3:
            self.cache.clear()
            m["clears"] += 1
            self.streak, self.rest = 0, 16
            paused = True
        if paused:
            m["direct"] += 1
            return self.fn(x)

        p = Probe(x, m)
        m["traces"] += 1
        answer = self.fn(p)
        lo, hi = p.lo, p.hi
        if self.cache:
            a, b, old = self.cache[-1]
            m["merge"] += 1
            if old == answer:
                m["merge"] += 1
                touches = b == lo
                if not touches:
                    m["merge"] += 1
                    touches = hi == a
                if touches:
                    m["merge"] += 2
                    lo, hi = min(lo, a), max(hi, b)
                    self.cache.pop()
                    m["joins"] += 1
        self.cache.append((lo, hi, answer))
        m["writes"] += 1
        if self.mode != "fifo":
            self.streak += 1
        if self.mode == "hold" and self.streak == 4:
            # Keep probing during the pause, declining only new recordings.
            self.streak, self.rest = 0, 16
        return answer


class Key:
    """Observer for comparisons inside sort, heapq and bisect_right."""
    __slots__ = ("value", "m", "field")

    def __init__(self, value, m, field):
        self.value, self.m, self.field = value, m, field

    def __lt__(self, other):
        self.m[self.field] += 1
        return self.value < (other.value if isinstance(other, Key) else other)


class Buckets:
    """Specialist for a fixed 24-bit timeline. Preserve order within cells."""

    def __init__(self, layers, m):
        self.m = m
        self.cells = [[] for _ in range(256)]
        for layer in layers:
            a, b, _ = layer
            for cell in range(a >> 16, ((b - 1) >> 16) + 1):
                self.cells[cell].append(layer)
                m["posts"] += 1

    def __call__(self, x):
        return scan(self.cells[x >> 16], self.m, x)


class Sweep:
    """Compile visible runs, processing starts and visible expirations only."""

    def __init__(self, layers, m):
        self.m = m
        self.starts, self.styles = [], [0]
        order = sorted(range(len(layers)), key=lambda i: Key(layers[i][0], m, "sort"))
        active = []
        i = 0
        while active or i < len(order):
            if i == len(order):
                t = layers[active[0].value][1]
            else:
                t = layers[order[i]][0]
                if active:
                    m["events"] += 1
                    t = min(t, layers[active[0].value][1])
            while active:
                m["events"] += 1
                if layers[active[0].value][1] > t:
                    break
                heappop(active)
                m["pops"] += 1
            while i < len(order):
                m["events"] += 1
                if layers[order[i]][0] != t:
                    break
                heappush(active, Key(order[i], m, "heap"))
                m["pushes"] += 1
                i += 1
            style = layers[active[0].value][2] if active else 0
            m["events"] += 1
            if style != self.styles[-1]:
                self.starts.append(t)
                self.styles.append(style)
                m["runs"] += 1

    def __call__(self, x):
        return self.styles[bisect_right(self.starts, Key(x, self.m, "search"))]


def streams(seed):
    draw = Random(seed).random
    domain = 2**24
    layers = []
    for _ in range(256):
        start = int(draw() * domain)
        end = min(domain, start + 1 + int(draw() * (domain // 64)))
        layers.append((start, end, 1 + int(draw() * 32)))
    layers = tuple(layers)
    for heads in (4, 5):
        centers = [int((i + 0.25 + draw() / 2) * domain / heads) for i in range(heads)]
        points = [centers[i % heads] + 24 * (i // heads) + int(8192 * draw()) - 4096
                  for i in range(480)]
        yield str(heads) + "-head", layers, points
    scatter = [int(draw() * domain) for _ in range(480)]
    yield "scatter", layers, scatter
    yield "covered", ((0, domain, 1),) + layers, scatter


def comparisons(m):
    return sum(m[k] for k in ("tests", "cuts", "guards", "merge",
                              "sort", "heap", "events", "search"))


def trial(layers, points, mode):
    m = Counter()

    def plain(x):
        return scan(layers, m, x)

    if mode == "scan":
        engine = plain
    elif mode == "sweep":
        engine = Sweep(layers, m)
    elif mode == "bins":
        engine = Buckets(layers, m)
    else:
        engine = Proofs(plain, m, mode)
    m["setup"] = comparisons(m)
    answers = []
    for i, x in enumerate(points, 1):
        answers.append(engine(x))
        if i == 16:
            m["first16"] = comparisons(m)
    m["total"] = comparisons(m)
    if isinstance(engine, Proofs):
        assert m["traces"] + m["direct"] + m["hits"] == len(points)
        m["kept"] = len(engine.cache)
    return answers, m


MODES = ("scan", "one", "fifo", "hold", "sweep", "bins")


def check(layers, points):
    assert all(0 <= x < 2**24 for x in points)
    assert all(0 <= a < b <= 2**24 for a, b, _ in layers)
    expected = [next((s for a, b, s in layers if a <= x < b), 0) for x in points]
    saved, counts = [], {}
    for mode in MODES:
        answers, counts[mode] = trial(layers, points, mode)
        assert answers == expected
        saved.append(answers)
    # All engines released. Check full ordered replies again after other runs.
    assert all(answers == expected for answers in saved)
    return counts


def main():
    small = ((3, 7, 2), (7, 10, 2), (3, 5, 1), (1, 12, 3), (0, 14, 4))
    check((), [0, 1])
    check(small, list(range(16)) * 3 + [7, 7, 3, 0, 14])
    check(((65536, 65537, 3), (0, 65536, 1), (65537, 2**24, 1)),
          [65535, 65536, 65537, 0, 2**24 - 1])
    options = [(a, b, s) for a in range(3) for b in range(a + 1, 4) for s in (1, 2)]
    for layers in product(options, repeat=3):
        check(layers, [3, 0, 1, 2, 3, 2, 0, 1] * 3)
    totals = {}
    for seed in (19, 73, 211):
        for name, layers, points in streams(seed):
            counts = check(layers, points)
            print(seed, name, len(set(points)), *(counts[mode]["total"] for mode in MODES))
            for mode, m in counts.items():
                totals.setdefault((name, mode), Counter()).update(m)
    for key, m in totals.items():
        print(*key, dict(m))
    print("OK")


if __name__ == "__main__":
    main()
