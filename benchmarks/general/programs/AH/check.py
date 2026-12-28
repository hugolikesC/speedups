"""Differential tests and work counts. Run with python3 -B check.py."""

from importlib.util import module_from_spec, spec_from_file_location
from itertools import product
from pathlib import Path


def allowed(x, level=0):
    if level > 12:
        return False
    if type(x) is tuple:
        return all(allowed(y, level + 1) for y in x)
    if type(x) is int:
        return x.bit_length() <= 256
    if type(x) is str:
        return x.isascii()
    return x is None or type(x) in (bytes, bool)


def answer(kind, cells, request):
    if kind == "parcel":
        node, arrival = request
        while node != -1:
            node, ready, duration = cells[node]
            arrival = max(arrival, ready) + duration
        return arrival
    if kind == "booking":
        a, b, people, length = request
        for start in range(a, b - length + 1):
            if min(cells[start:start + length]) >= people:
                return start
        return None
    limit, words = request
    line, starts = [], []
    for j, word in enumerate(words):
        if line and sum(line) + len(line) + cells[word] > limit:
            starts.append(j)
            line.clear()
        line.append(cells[word])
    return tuple(starts), sum(line) + max(0, len(line) - 1)


def oracle(payload):
    kind, cells, rows, edits = payload
    frames = [tuple(answer(kind, cells, q) for q in rows)]
    writes = 0
    for i, value in edits:
        writes += cells[i] != value
        cells = cells[:i] + (value,) + cells[i + 1:]
        frames.append(tuple(answer(kind, cells, q) for q in rows))
    return (tuple(frames), cells), writes


class Count:
    def __init__(self, run):
        self.run = run
        self.calls = self.reads = self.bypass = 0

    def __call__(self, cells, request):
        self.cells = cells
        self.calls += 1
        self.bypass += type(cells) is list
        return self.run(self, request)

    def __getitem__(self, i):
        self.reads += 1
        return self.cells[i]


def verify(t, payload, report=None):
    expected, writes = oracle(payload)
    for method in (t.direct, t.strong, t.optimized):
        got = method(payload)
        assert got == expected, (report, method.__name__)
    if report is not None:
        for item in (payload, got):
            assert allowed(item) and len(repr(item)) < 1048576
        kind, cells, rows, edits = payload
        a, b = Count(t._program(kind)), Count(t._program(kind))
        assert t._validate(*payload, a) == expected
        assert t._maintain(cells, rows, edits, b) == expected
        print(report, writes, (writes + 1) * len(rows), a.calls, b.calls,
              a.reads, b.reads, b.bypass)
    return got, expected


def extra():
    yield "booking", (), (), ()
    yield "caption", (4, 2), ((3, ()), (8, (0, 0, 1))), ()
    # Shared writes, same-value writes, switching out of bypass and back.
    yield ("caption", (3, 4, 5), ((8, (0, 1)), (9, (0, 0)), (6, (2,))),
           ((0, 4), (0, 4), (0, 1), (1, 6), (0, 2), (2, 3)))
    # Change a link, then change both its old and its new destination.
    yield ("parcel", ((1, 0, 1), (-1, 8, 2), (-1, 4, 3), (-1, 6, 5)),
           ((0, 0), (3, 1), (3, 0), (3, 10)),
           ((0, (2, 0, 1)), (1, (-1, 20, 4)), (2, (-1, 6, 4))))
    # Exhaustive small booking tables with data-dependent stopping points.
    rows = ((0, 4, 1, 2), (0, 2, 1, 1), (1, 4, 1, 3))
    for cells in product((0, 1), repeat=4):
        for i, j in product(range(4), repeat=2):
            yield "booking", cells, rows, ((i, 1 - cells[i]), (j, 1 - cells[j]))


def main():
    spec = spec_from_file_location("bench_row_updates", Path(__file__).with_name("trial.py"))
    t = module_from_spec(spec)
    spec.loader.exec_module(t)
    labels = t.label()
    assert type(labels) is tuple and len(set(labels)) == len(labels) == 4
    assert all(type(s) is str and s.isascii() and 0 < len(s) <= 80 for s in labels)
    saved = []
    first = t.cases(1)
    print("case writes direct_calls strong_calls optimized_calls strong_reads optimized_reads bypass_rows")
    for seed in (1, 2):
        jobs = t.cases(seed)
        assert type(jobs) is dict and list(jobs) == ["first", "second", "third", "adverse"]
        assert jobs == t.cases(seed)
        for name, payload in jobs.items():
            if seed == 2:
                assert first[name] != payload
            saved.append(verify(t, payload, str(seed) + "/" + name))
    for payload in extra():
        verify(t, payload)
    job = ("booking", (2, 2, 0, 4), ((0, 3, 2, 2), (1, 4, 3, 1)),
           ((0, 0), (2, 3)))
    assert verify(t, job)[0] == (((0, 3), (None, 3), (1, 2)), (0, 2, 3, 4))
    assert all(got == expected for got, expected in saved)
    print("Checks passed.")


if __name__ == "__main__":
    main()
