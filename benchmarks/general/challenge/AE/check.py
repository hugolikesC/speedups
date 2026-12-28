"""Pass a path to the reviewed trial.py as the only argument."""

from importlib.util import module_from_spec, spec_from_file_location
from operator import length_hint
import sys

from competitor import competitor


def _passes(kind, query, item):
    if kind == "stock":
        available, reserved, rate = item
        return available - reserved >= query * rate
    if kind == "meeting":
        return max(query[0], item[0]) >= min(query[1], item[1])
    x, y, r = query
    a, b, s = item
    return (x - a) ** 2 + (y - b) ** 2 >= (r + s) ** 2


def oracle(payload):
    kind, rows = payload
    return tuple(all(_passes(kind, query, item) for item in active)
                 for _, query, active in rows)


def _assert_answer(actual, expected):
    assert type(actual) is tuple and all(type(v) is bool for v in actual)
    assert actual == expected


class _Scan:
    def __init__(self, raw, source):
        self.raw = raw
        self.source = source

    def __iter__(self):
        return self

    def __next__(self):
        return self.source.record(next(self.raw), 0)

    def __length_hint__(self):
        return length_hint(self.raw)


class _Active(tuple):
    def __new__(cls, active, counts, circle):
        result = super().__new__(cls, active)
        result.counts = counts
        result.circle = circle
        return result

    def __iter__(self):
        return _Scan(super().__iter__(), self)

    def __getitem__(self, key):
        return self.record(super().__getitem__(key), 1)

    def record(self, value, source):
        self.counts[source] += 1
        if self.circle is not None:
            x, _, radius = self.circle
            a, _, r = value
            self.counts[2] += abs(x - a) < radius + r
        return value


def visits(fun, payload, expected):
    # Separate instrumentation replay. Plain tuples are checked first.
    kind, rows = payload
    counts = [0, 0, 0] if kind == "fixture" else [0, 0]
    marked = tuple((g, q, _Active(active, counts, q if kind == "fixture" else None))
                   for g, q, active in rows)
    _assert_answer(fun((kind, marked)), expected)
    return tuple(counts)


def edge_cases():
    large = 1 << 120
    for kind, q, ok, bad in (
        ("stock", large, (large ** 2 + 2, 2, large), (large ** 2, 1, large)),
        ("meeting", (-3, 7), (-10, -3), (6, 10)),
        ("fixture", (large, -large, 3), (large + 3, 4 - large, 2),
         (large + 2, 4 - large, 2)),
    ):
        yield kind, ()
        rows = []
        for i in range(100):
            n = 3 + i % 29
            j = (i * 5) % n
            row = (ok,) * j + (bad,) + (ok,) * (n - j - 1)
            rows.append((8 * (i % 2) - 8, q, row))
            if i % 7 == 0:
                rows.append((0, q, ()))
        yield kind, tuple(rows)
        yield kind, tuple(reversed(rows))
        yield kind, tuple((i // 2, q, (ok, bad)) for i in range(90))
        yield kind, ((1, q, (ok,)),) * 40 + ((1, q, (bad,)),) * 50
    yield "stock", ((0, 0, ((0, 0, 0), (0, 1, 0))),)
    yield "meeting", ((0, (1, 2), ((2, 8), (0, 1))),)
    yield "fixture", ((0, (0, 0, 0), ((0, 0, 0), (0, 1, 1))),
                      (1, (1, 1, 0), ((1, 1, 1),)))


def main(path):
    spec = spec_from_file_location("reviewed_trial", path)
    trial = module_from_spec(spec)
    spec.loader.exec_module(trial)
    methods = trial.direct, trial.strong, trial.optimized, competitor
    saved = []
    print("seed case (scan,probe[,horizontal overlaps]) for direct, strong, submitted, competitor")
    for seed in (1, 2):
        for name, payload in trial.cases(seed).items():
            before = repr(payload)
            expected = oracle(payload)
            for method in methods:
                reply = method(payload)
                _assert_answer(reply, expected)
                saved.append((reply, expected))
            print(seed, name, *(visits(f, payload, expected) for f in methods))
            assert repr(payload) == before
    extra = 0
    for payload in edge_cases():
        expected = oracle(payload)
        for method in methods:
            _assert_answer(method(payload), expected)
        extra += 1
    for old, expected in saved:
        _assert_answer(old, expected)
    print("OK: both seeds,", extra, "additional jobs and saved answers")


if __name__ == "__main__":
    main(sys.argv[1])
