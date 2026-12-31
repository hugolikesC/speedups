"""Differential and independent large-horizon checks for cleaning previews."""

from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from specialist import solve


def load_application(path):
    spec = spec_from_file_location("cleaning_application", path)
    app = module_from_spec(spec)
    spec.loader.exec_module(app)
    return app


def doubling(nxt, cost, queries):
    # Independently compose powers of two, without using wing structure.
    jumps, charges = nxt, cost
    positions = [x for x, _ in queries]
    totals = [0] * len(queries)
    bits = max((k.bit_length() for _, k in queries), default=0)
    for bit in range(bits):
        for i, (_, steps) in enumerate(queries):
            if steps & (1 << bit):
                current = positions[i]
                totals[i] += charges[current]
                positions[i] = jumps[current]
        if bit + 1 < bits:
            charges = [a + charges[b] for a, b in zip(charges, jumps)]
            jumps = [jumps[b] for b in jumps]
    return tuple(zip(positions, totals))


def verify(job, expected):
    actual = solve(*job)
    assert type(actual) is tuple and len(actual) == len(job[2])
    for pair, wanted in zip(actual, expected):
        assert type(pair) is tuple and len(pair) == 2
        assert type(pair[0]) is type(pair[1]) is int
        assert pair == wanted, (pair, wanted)
    assert actual == expected
    return actual


def small(app):
    count = 0
    sizes = (1, 2, 4, 7, 8, 9, 15, 23, 24, 25, 32, 55, 56, 73, 145, 210, 239, 355)
    horizons = (0, 1, 2, 7, 8, 9, 10, 19, 52, 115, 218)
    for i, n in enumerate(sizes):
        for j, horizon in enumerate(horizons):
            seed = (i + 1) * 117 - 277 * j
            m = 1 + (7 * i + j) % 16
            job = app.generate(seed, n, m, horizon)
            verify(job, app.direct(*job))
            count += 1
    assert count >= 100
    verify(app.generate(-25, 32, 0, 0), ())

    # Resume at every kind of station. Small requests before and after
    # the first full round also exercise the ends of short corridors.
    for n in (8, 24, 127, 254):
        nxt, cost, _ = app.generate(90131, n, 0, 0)
        qs = tuple((x, t) for x in range(n) for t in (0, 1, 2, 4, 8, 9, 10, 17, 79))
        job = nxt, cost, qs + qs[:11]
        verify(job, app.direct(*job))
    return count


def large(app):
    horizon = 10**15
    for n, m in ((1, 5), (8, 31), (23, 35), (56, 75), (311, 87), (1025, 1), (4097, 4)):
        job = app.generate(-348921, n, m, horizon)
        expected = doubling(*job)
        verify(job, expected)
        nxt, cost, queries = job
        verify((nxt, cost, queries[::-1]), expected[::-1])

    # Sparse, duplicated and interleaved requests across distant wings.
    queries = ((2, 0), (2, horizon), (len(nxt) - 1, horizon - 1), (2, horizon))
    job = nxt, cost, queries
    verify(job, doubling(*job))

    # Taking one more step must charge the stop returned by the prefix.
    nxt, cost, _ = app.generate(64, 264, 0, 0)
    pairs = tuple((x, horizon - j) for x in range(len(nxt)) for j in (1, 0))
    results = solve(nxt, cost, pairs)
    for (point, time), following in zip(results[::2], results[1::2]):
        assert following == (nxt[point], time + cost[point])


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Expected one application file")
    application = load_application(sys.argv[1])
    tiny_count = small(application)
    large(application)
    print(f"Passed {tiny_count} generated cases plus boundary and long-horizon checks")
