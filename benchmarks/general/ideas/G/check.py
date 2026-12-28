"""Differential checks, including call order and the two-page space invariant."""

from itertools import product
from random import Random

from experiment import WindowMap, cases, replay


def trace(capacity, requests):
    visits = []

    def at(i):
        visits.append(i)
        return i

    run = WindowMap(at, capacity)
    covered, seen = set(), set()
    optimal = True
    for step, (lo, hi) in enumerate(requests):
        expected = tuple(range(lo, hi))
        start = len(visits)
        out = run(lo, hi)
        assert type(out) is tuple and out == expected
        assert visits[start:] == [i for i in expected if i not in covered]
        if step < 3:
            optimal = len(seen) <= capacity
            seen.update(expected)
            if optimal:
                assert len(visits) == len(seen)
        pages = run._pages
        assert len(pages) <= 2 and sum(len(p[2]) for p in pages) <= capacity
        covered.clear()
        for a, b, values in pages:
            assert a < b and values == tuple(range(a, b))
            covered.update(values)
        if len(pages) == 2:
            x, y = sorted(pages, key=lambda p: p[0])
            assert x[0] < y[0] and x[1] < y[1]
        if step < 2 and len(seen) <= capacity:
            assert covered == seen
    return optimal


def exhaustive():
    intervals = [(a, b) for a in range(-2, 2) for b in range(a+1, 3)]
    intervals.extend([(0, 0), (2, -2)])
    total = qualified = 0
    for capacity in range(5):
        for requests in product(intervals, repeat=3):
            qualified += trace(capacity, requests)
            total += 1
    print(f"{total} cold triples passed, including {qualified} whose first two fit by union")


def changing():
    rng = Random(213)
    checks = 0
    for cap in (0, 1, 2, 4, 7, 12, 23, 32, 48, 96):
        requests = []
        for _ in range(320):
            x = rng.randrange(-40, 41)
            requests.append((x, x + rng.randrange(-1, 50)))
        trace(cap, requests)
        checks += len(requests)
    huge = 10**70
    trace(5, [(huge, huge+4), (huge+3, huge+5), (huge-1, huge+7), (-huge, -huge+2)])
    print(f"{checks} seeded requests and 4 sparse requests passed")


def special():
    class Opaque(tuple):
        __slots__ = ()
        __hash__ = None

        def __eq__(self, other):
            raise AssertionError("payload comparison")

    class Source:
        __hash__ = None

        def __call__(self, i):
            return None if i % 2 else Opaque((i,))

    read = WindowMap(Source(), 8)
    held = read(0, 6)
    assert held is read(0, 6)
    read(2, 8)
    joined = read(-1, 9)
    read.clear()
    assert read._pages == () and not read._chance
    assert read(0, 6) is not held
    for row, lo in ((held, 0), (joined, -1)):
        for i, v in enumerate(row, lo):
            assert (v is None) if i % 2 else (v[0] == i)

    for error in (StopIteration, RuntimeError):
        def broken(i):
            if i == 3:
                raise error
            return i

        cache = WindowMap(broken, 8)
        for start in (0, 1):
            if start:
                cache(0, 2)
                cache(5, 7)
                cache(0, 1)
            old, chance = cache._pages, cache._chance
            try:
                cache(start, 7)
            except (ValueError if error is StopIteration else RuntimeError):
                pass
            else:
                raise AssertionError("accepted a failed map")
            assert cache._pages is old and cache._chance == chance
            assert cache(5, 7) == (5, 6)
    print("Opaque values, retained replies, reset and failed calls passed")


def policies():
    class NoTrim(WindowMap):
        def _pair(self, old, new, protect):
            if len(old[2]) + len(new[2]) > self._capacity:
                return None
            return super()._pair(old, new, protect)

    class NoChance(WindowMap):
        def __call__(self, lo, hi):
            self._chance = False
            return super().__call__(lo, hi)

    controls = {"crossing": (NoTrim, 112), "roster": (NoChance, 168),
                "switch": (NoChance, 120)}
    for name, at, requests in cases():
        if name not in controls:
            continue
        cls, expected = controls[name]
        visited = []

        def counted(i):
            visited.append(i)
            return at(i)

        run = cls(counted)
        for lo, hi in requests:
            assert run(lo, hi) == tuple(at(i) for i in range(lo, hi))
        assert len(visited) == expected
    # The short side of the overlap costs just one additional slot.
    for q in (((0, 95), (94, 96)), ((1, 96), (0, 2))):
        _, c, steps = replay("window", int, q)
        assert steps == (95, 1) and c["trim"] == 1 and c["peak"] == 96
    print("Trimming and second-chance controls passed")


def counts():
    expected = {
        # Direct, whole, item, guarded item, window.
        "excerpts": (152, 152, 68, 68, 68),
        "waveform": (386, 386, 352, 258, 258),
        "roster": (175, 175, 168, 168, 127),
        "crossing": (256, 256, 80, 80, 80),
        "once": (6,) * 5,
        "scan": (192,) * 5,
        "cycle": (48, 24, 24, 24, 48),
        "switch": (194, 134, 120, 120, 180),
        "oversize": (291,) * 5,
        "cheap": (192, 192, 144, 144, 144),
    }
    methods = ("direct", "whole", "item", "guard", "window")
    for name, at, requests in cases():
        reference = tuple(tuple(at(i) for i in range(a, b)) for a, b in requests)
        if name == "cheap":
            data = tuple(range(256))
            assert reference == tuple(data[a:b] for a, b in requests)
        for method, want in zip(methods, expected.pop(name), strict=True):
            result, c, steps = replay(method, at, requests)
            assert result == reference and c["work"] == sum(steps) == want, (name, method)
            assert c["peak"] <= 96 and 0 <= c["drop"] <= c["add"]
            if method == "window":
                assert c["skip"] <= c["iter"]
                assert c["work"] + c["iter"] + c["get"] <= c["cells"]
                if name == "crossing":
                    assert (c["cells"], c["trim"], c["skip"]) == (192, 16, 16)
                if name == "cheap":
                    assert c["get"] == 48
    assert not expected
    print("All ten traces passed across five methods")


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("run without -O to enable the checks")
    exhaustive()
    changing()
    special()
    policies()
    counts()
