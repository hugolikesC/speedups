"""Check both playback paths against direct walks and an orbit oracle."""

import importlib.util
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from specialist import solve


def orbit(nxt, cost, start, ticks):
    # Derive the actual orbit from this start, without assuming that the
    # frame IDs are consecutive or the motion within a cycle is symmetric.
    seen = {}
    frames = []
    displacements = [0]
    x = start
    while x not in seen:
        seen[x] = len(frames)
        frames.append(x)
        displacements.append(displacements[-1] + cost[x])
        x = nxt[x]
    if ticks < len(frames):
        return frames[ticks], displacements[ticks]
    first = seen[x]
    turns, offset = divmod(ticks - first, len(frames) - first)
    index = first + offset
    delta = displacements[-1] - displacements[first]
    return frames[index], displacements[index] + turns * delta


def compare(data, expected):
    answer = solve(*data)
    assert type(answer) is tuple and len(answer) == len(expected)
    for query, actual, reference in zip(data[2], answer, expected):
        assert type(actual) is tuple and len(actual) == 2
        assert type(actual[0]) is type(actual[1]) is int
        assert actual == reference, (query, actual, reference)


def check(workload):
    # Different clip lengths, short horizons, mixed previews and empty batches.
    counts = (0, 1, 2, 5, 14, 37)
    for seed in (0, 1, 5, 13, 37, 1234, 91991):
        for n in (1, 3, 8, 13, 17, 31, 48, 137, 270):
            for horizon in (0, 1, 4, 5, 12, 16, 29, 67):
                m = counts[(seed + n + horizon) % len(counts)]
                data = workload.generate(seed, n, m, horizon)
                compare(data, workload.direct(*data))

    # Find a 16-frame opening cycle, then exercise every possible final
    # truncation with all start phases on both sides of a complete turn.
    full = tuple(range(1, 16)) + (0,)
    sample = next(s for s in range(256) if workload.generate(s, 16, 0, 0)[0] == full)
    for n in range(1, 17):
        nxt, cost, _ = workload.generate(sample, n, 0, 0)
        assert nxt == tuple(range(1, n)) + (0,)
        probes = tuple((x, k) for x in range(n) for k in (n - 1, n, n + 1, 3*n + 7))
        expected = workload.direct(nxt, cost, probes)
        compare((nxt, cost, probes), expected)
        for q, want in zip(probes, expected):
            compare((nxt, cost, (q,)), (want,))

    # Test cuts through complete and partial sheets. Compare whole batches and
    # individual requests, including both sides of clip and cycle endings.
    for seed in (7, 22, 71):
        for n in range(1, 42):
            nxt, cost, _ = workload.generate(seed, n, 0, 0)
            queries = tuple((i, k) for i in (0, n // 2, n - 1)
                            for k in (0, 1, 5, 6, 7, 11, 12, 15, 16, 17, 28))
            expected = workload.direct(nxt, cost, queries)
            compare((nxt, cost, queries), expected)
            for q, want in zip(queries, expected):
                compare((nxt, cost, (q,)), (want,))

    h = 10**15
    for seed, n, m in ((0, 1, 6), (17, 2051, 29), (182, 3077, 766)):
        data = workload.generate(seed, n, m, h)
        nxt, cost, queries = data
        expected = tuple(orbit(nxt, cost, x, k) for x, k in queries)
        compare(data, expected)
        assert queries[0][1] == h
        # Reach every possible starting phase, with duplicates in reverse order.
        probes = tuple((x, h - x % 17) for x in range(n)) + queries[:3][::-1] * 2
        expected = tuple(orbit(nxt, cost, x, k) for x, k in probes)
        compare((nxt, cost, probes), expected)
        for i in range(0, n, 17):
            compare((nxt, cost, probes[i:i+2]), expected[i:i+2])


if __name__ == "__main__":
    spec = importlib.util.spec_from_file_location("sprite_workload", sys.argv[1])
    app = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(app)
    check(app)
