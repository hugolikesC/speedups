"""Ordered equality selection. No target module needed for the standalone demo."""

from collections import Counter, OrderedDict, defaultdict
from dataclasses import dataclass
from itertools import product


@dataclass(slots=True)
class Record:
    lo: int
    hi: int
    size: int
    data: list | None
    tried: bool = False


class Capped:
    """Four first-touch LRU entries. Optionally encode long lists on reuse."""

    def __init__(self, runs=False):
        self.runs = runs
        self.column = None
        self.cache = OrderedDict()
        self.events = Counter()
        self.live = 0

    def _write(self, n):
        self.live += n
        self.events["written"] += n
        self.events["peak"] = max(self.events["peak"], self.live)

    def _free(self, data):
        n = len(data) if data else 0
        self.live -= n
        self.events["freed"] += n

    def clear(self):
        self.events["cleared"] += len(self.cache)
        for r in self.cache.values():
            self._free(r.data)
        self.cache.clear()
        self.column = None

    def select(self, keys, target, visit):
        s = self.events
        if self.column is not keys:
            self.clear()
            self.column = keys
            s["bind"] += 1
        r = self.cache.get(target)
        if r is not None:
            self.cache.move_to_end(target)
            s["hit"] += 1
            return self._repeat(r, target, visit)
        if len(self.cache) == 4:
            self._free(self.cache.popitem(last=False)[1].data)
            s["evicted"] += 1
        out = []
        r = Record(-1, -1, 0, [])
        for i, label in enumerate(keys):
            if label == target:
                if not r.size:
                    r.lo = i
                elif 2 <= r.size <= 17:
                    r.data.append(r.hi)
                    self._write(1)
                elif r.size == 18:
                    self._free(r.data)
                    r.data = None
                r.size += 1
                r.hi = i
                out.append(visit(i))
        self.cache[target] = r
        s["first_tests"] += len(keys)
        s["learned"] += r.size
        s["miss"] += 1
        return out

    def _repeat(self, r, target, visit):
        s = self.events
        if not r.size:
            return []
        if r.hi - r.lo + 1 == r.size:
            return [visit(i) for i in range(r.lo, r.hi + 1)]
        if r.data is not None:
            a = r.data
            s["read"] += len(a)
            if r.size <= 18:
                out = [visit(r.lo)]
                for i in a:
                    out.append(visit(i))
                out.append(visit(r.hi))
                return out
            # Stride, end of first run, then pairs (start, end).
            d = a[0]
            out = []
            for j in range(1, len(a), 2):
                start = r.lo if j == 1 else a[j-1]
                for i in range(start, a[j] + 1, d):
                    out.append(visit(i))
            out.append(visit(r.hi))
            return out

        out = [visit(r.lo)]
        code = [] if self.runs and not r.tried else None
        r.tried = True
        s["inside_tests"] += r.hi - r.lo - 1
        previous = r.lo
        for i in range(r.lo + 1, r.hi):
            if self.column[i] != target:
                continue
            if code is not None:
                if not code:
                    d = i - previous
                    code.append(d)
                    self._write(1)
                    s["attempts"] += 1
                else:
                    s["gap_tests"] += 1
                    if i - previous != d:
                        if len(code) == 15:
                            self._free(code)
                            code = None
                            s["aborted"] += 1
                        else:
                            code.extend((previous, i))
                            self._write(2)
                previous = i
            out.append(visit(i))
        if code is not None:
            code.append(previous)
            self._write(1)
            r.data = code
        out.append(visit(r.hi))
        return out


class Inverted:
    """Full index with separate accounting for row hash lookups."""

    def __init__(self):
        self.column = None
        self.index = defaultdict(list)
        self.events = Counter()
        self.live = 0

    def clear(self):
        self.events["freed"] += self.live
        self.events["cleared"] += len(self.index)
        self.index.clear()
        self.column = None
        self.live = 0

    def select(self, keys, target, visit):
        s = self.events
        if self.column is not keys:
            self.clear()
            self.column = keys
            for i, label in enumerate(keys):
                self.index[label].append(i)
            self.live = len(keys)
            s["bind"] += 1
            s["row_lookups"] += len(keys)
            s["groups"] += len(self.index)
            s["written"] += len(keys)
            s["peak"] = max(s["peak"], self.live)
        rows = self.index.get(target, ())
        s["read"] += len(rows)
        return [visit(i) for i in rows]


def cases():
    # Rows are (frame, channel) slots. A missing sample has label -1.
    targets = (1, 5, 7, 9)
    for name, missing in (("regular", ()), ("loss4", (16, 41, 63, 90)),
                          ("loss8", tuple(range(99, 123, 3)))):
        keys = tuple(-1 if t in missing and c in targets else c
                     for t in range(128) for c in range(32))
        yield name, keys, targets * 8
    for size in (18, 19):
        rows = list(range(10000, 14096))
        for i in list(range(0, (size - 1) * 200, 200)) + [4095]:
            rows[i] = 1
        yield "hits" + str(size), tuple(rows), (1,) * 24
    rows = list(range(10000, 14096))
    for i in (0, 121, 1728, 3333, 4095):
        rows[i] = 1
    noise = tuple(1 if j % 5 == 4 else 10100 + j for j in range(40))
    yield "noise", tuple(rows), (1, 1) + noise
    yield "once", tuple(rows), tuple(range(10200, 10232))


def check_call(engine, keys, target, q, expected):
    order = []

    def visit(i):
        order.append(i)
        return project(i, q, len(order))

    result = engine.select(keys, target, visit)
    assert type(result) is list and order == expected
    values = [project(i, q, t) for t, i in enumerate(expected, 1)]
    assert result == values
    return result, values


def project(i, q, t):
    # Live calibration, missing readings and repeated public values.
    return None if t % 7 == 0 else (q, (i * (q + 3) + 11) % 23)


def frame_control(keys, targets):
    # A domain-specific hypothesis. Validate the entire layout before use.
    checks = 0
    for i, label in enumerate(keys):
        checks += 1
        if label != i % 32:
            checks += 1
            if label != -1:
                raise ValueError("unexpected label outside the frame layout")
    probes = 0
    for target in targets:
        assert 0 <= target < 32
        slots = range(target, len(keys), 32)
        probes += len(slots)
        found = [i for i in slots if keys[i] == target]
        expected = [i for i, v in enumerate(keys) if v == target]
        assert found == expected
    print("frame setup tests", checks, "candidate tests", probes)


def exercise(factories, requests, report=None):
    engines = [make() for make in factories]
    saved = []
    calls = tests = outputs = 0
    for keys, target in requests:
        expected = [i for i, x in enumerate(keys) if x == target]
        for engine in engines:
            reply = check_call(engine, keys, target, calls, expected)
            if report or calls % 41 == 0:
                saved.append(reply)
        calls += 1
        tests += len(keys)
        outputs += len(expected)
    if report:
        print(report, "queries", calls, "direct", tests, "visits_each", outputs)
    for name, engine in zip(("capped", "runs", "full", "target"), engines):
        engine.clear()
        s = engine.events
        assert engine.live == 0 and s["written"] == s["freed"]
        if name != "full":
            assert s["peak"] <= 64
        if report:
            print(name, "scan_tests", s["first_tests"] + s["inside_tests"],
                  dict(sorted(s.items())))
    del engine, engines
    assert all(a == b for a, b in saved)
    return calls


def boundaries():
    for n in range(7):
        for keys in product((0, 1), repeat=n):
            for k in (0, 1, -1) * 3:
                yield keys, k
    for size in (17, 18, 19, 20, 48):
        for breaks in range(10):
            # Identical count and endpoints. Changed interior and equal copies.
            rows = [0] * 256
            for i in range(size - 1):
                rows[3*i + (i % 2 if 2 <= i < 2 + breaks else 0)] = 1
            rows[-1] = 1
            a, b = tuple(rows), tuple(reversed(rows))
            for keys in (a, b, tuple(list(b)), a):
                for k in (1, 1, 1, 0, 0, 0, 1):
                    yield keys, k
    # All subsets of eight stride exceptions, including adjacent breaks.
    for mask in range(256):
        rows = [1, 0, 1]
        for j in range(16):
            gap = 1 if j < 8 and mask & (1 << j) else 2
            rows.extend([0] * (gap - 1) + [1])
        keys = tuple(rows + [0, 0, 1])
        for _ in range(3):
            yield keys, 1
    keys = tuple(range(7)) * 24
    for k in (0, 1, 2, 3, 4, 5, 6, 7) * 2:
        for _ in range(3):
            yield keys, k


def main(target=None):
    factories = [Capped, lambda: Capped(True), Inverted]
    if target is not None:
        factories.append(target)
    total = exercise(factories, boundaries())
    print("boundary queries", total)
    for name, keys, targets in cases():
        total += exercise(factories, ((keys, t) for t in targets), name)
        if name in ("regular", "loss4", "loss8"):
            frame_control(keys, targets)
    print("verified per method", total)


if __name__ == "__main__":
    main()
