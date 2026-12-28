"""Differential tests and counts outside the benchmarked implementations."""

from itertools import product

import trial


def expected(job):
    tag, n, cells, batches = job
    state = list(cells)
    frames = []
    for batch in ((),) + batches:
        for index, value in batch:
            state[index] = value
        if tag == "order":
            totals = []
            for i in range(n):
                cents = state[i] * state[n+i]
                discount = state[3*n+state[2*n+i]]
                whole, frac = divmod(cents * (10000-discount), 10000)
                totals.append(whole + int(frac >= 5000))
            frames.append(tuple(totals))
        elif tag == "layers":
            row = []
            for i in range(n):
                base = state[2*n+i]
                row.append(base + (state[i]*(state[n+i]-base)+127)//255)
            frames.append(tuple(row))
        else:
            route = []
            for i in range(n):
                walk = []
                for _ in range(3):
                    i = state[i]
                    walk.append(i)
                route.append(tuple(walk))
            frames.append(tuple(route))
    return tuple(frames)


def shape(value, depth=0):
    assert depth <= 12
    if type(value) is tuple:
        for x in value:
            shape(x, depth+1)
    elif type(value) is int:
        assert value.bit_length() <= 256
    else:
        assert type(value) is str and value.isascii()


def verify(job):
    want = expected(job)
    saved = []
    for method in (trial.direct, trial.strong, trial.optimized):
        got = method(job)
        assert got == want
        shape(got)
        saved.append(got)
    return saved, want


class Count:
    """Wrap the query so the engine itself contains no counting code."""

    def __init__(self, tag):
        self.query = trial._query(tag)
        self.calls = self.reads = self.marks = 0

    def __call__(self, source, i, n):
        self.calls += 1
        self.source = source
        return self.query(self, i, n)

    def __getitem__(self, key):
        self.reads += 1
        self.marks += int(type(self.source) is not list)
        return self.source[key]


def workloads():
    names = trial.label()
    assert type(names) is tuple and len(names) == len(set(names)) == 4
    assert all(type(s) is str and s.isascii() and 0 < len(s) <= 80 for s in names)
    saved = []
    print("seed case direct_calls | strong calls/reads/marks | indexed calls/reads/marks")
    first, second = trial.cases(1), trial.cases(2)
    assert all(first[k] != second[k] for k in first)
    for seed, cases in enumerate((first, second), 1):
        assert type(cases) is dict and tuple(cases) == ("first", "second", "third", "adverse")
        for name, job in cases.items():
            shape(job)
            answers, want = verify(job)
            saved.append((answers, want))
            assert max(len(repr(job)), len(repr(want))) < 2**20
            tag, n, cells, batches = job
            counts = []
            for scheduler in (trial._by_query, trial._by_cell):
                count = Count(tag)
                assert scheduler(count, n, cells, batches) == want
                counts.append((count.calls, count.reads, count.marks))
            print(seed, name, n*len(want), *counts)
        assert cases == trial.cases(seed)
    for answers, want in saved:
        assert all(answer == want for answer in answers)


def edges():
    # All small routing functions, including self-loops. Redirect twice,
    # write the same cell twice in one batch, and restore the initial map.
    for initial in product(range(3), repeat=3):
        for i, j in product(range(3), repeat=2):
            verify(("shuttle", 3, initial, (
                ((i, j),), (), ((j, 0), (j, i)), tuple(enumerate(initial)))))
    # Toggle visibility, edit an inactive layer, then reveal its new value.
    for alpha in (0, 1, 127, 128, 254, 255):
        verify(("layers", 3, (alpha, 255, 0, 1, 3, 255, 255, 4, 0), (
            (), ((0, 0), (1, 0)), ((3, 255),), ((6, 0), (0, 255)),
            ((7, 255), (2, 1)), ((0, alpha),), ((0, 1), (1, 8), (2, 7)))))
    # Half-cent rounding, hidden cost/band edits, full invalidation and later changes.
    verify(("order", 2, (0, 1, 123, 1, 0, 1, 0, 5000), (
        ((2, 101), (4, 1)), ((0, 1),), ((7, 9999),), ((1, 2),), ())))
    verify(("shuttle", 1, (0,), ()))
    verify(("layers", 1, (0, 1, 2), ((), ((0, 255),), ((1, 8),))))
    # A sparse update after many changes in who subscribes to each cell.
    n = 71
    verify(("shuttle", n, tuple(range(n)), tuple(
        ((i % n, (i*11+1) % n),) for i in range(2*n))))


if __name__ == "__main__":
    edges()
    workloads()
    print("All ordered frames and retained outputs passed.")
