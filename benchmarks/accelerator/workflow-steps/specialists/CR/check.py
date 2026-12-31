"""Differential and independent orbit checks for the display specialist."""

from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from specialist import solve


def load_workload(path):
    spec = spec_from_file_location("display_workload", path)
    assert spec is not None and spec.loader is not None
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def orbit(nxt, cost, frame, steps):
    # Discover the repeated state by actual transitions, ignoring frame
    # numbers and the layout of the archive.
    seen = {}
    path = []
    while frame not in seen:
        seen[frame] = len(path)
        path.append(frame)
        frame = nxt[frame]
    lead = seen[frame]
    if steps <= lead:
        return path[steps], sum(cost[v] for v in path[:steps])
    ring = path[lead:]
    turns, remainder = divmod(steps - lead, len(ring))
    total = sum(cost[v] for v in path[:lead])
    total += turns * sum(cost[v] for v in ring)
    total += sum(cost[v] for v in ring[:remainder])
    return ring[remainder], total


def verify(data, expected):
    result = solve(*data)
    assert type(result) is tuple and len(result) == len(data[2]) == len(expected)
    for i, pair in enumerate(result):
        assert type(pair) is tuple and len(pair) == 2
        assert type(pair[0]) is int and type(pair[1]) is int
        assert pair == expected[i], (i, data[2][i], pair, expected[i])


def check_generated(app):
    sizes = (1, 2, 3, 4, 5, 6, 7, 8, 9, 13, 17, 25, 39, 74, 75, 76, 121, 215, 401, 803)
    horizons = (0, 1, 2, 4, 5, 6, 8, 11, 16, 25, 39, 64, 127, 128, 129, 256)
    counts = (0, 1, 2, 3, 7, 12, 23, 31, 44)
    for i, seed in enumerate(range(-8, 8)):
        for j, size in enumerate(sizes):
            m = counts[(i + j) % len(counts)]
            h = horizons[(i + 5 * j) % len(horizons)]
            data = app.generate(seed, size, m, h)
            verify(data, app.direct(*data))
    for spec in ((316, 5001, 21, 39), (71, 1021, 31, 813)):
        data = app.generate(*spec)
        verify(data, app.direct(*data))


def check_edges(app):
    for size in (1, 2, 3, 4, 5, 6, 7, 8, 21, 48, 75):
        nxt, cost, _ = app.generate(83 + size, size, 0, 0)
        # Start near the right edge, so the first indexed request must
        # recover any earlier title skip for subsequent requests.
        queries = []
        for start in reversed(range(size)):
            frame = start
            lengths = {0, 1, 2, 7, 2 * size + 3}
            for step in range(1, 2 * size + 2):
                if nxt[frame] != frame + 1:
                    lengths.update((step - 1, step, step + 1))
                    if nxt[frame] == frame:
                        break
                frame = nxt[frame]
            queries.extend((start, k) for k in sorted(lengths, reverse=True))
        data = (nxt, cost, tuple(queries + queries[:4]))
        verify(data, app.direct(*data))

    # Truncate a second clip after each possible short suffix length.
    # This puts its local prefix at a nonzero archive offset.
    for seed in (4, 61):
        complete, _, _ = app.generate(seed, 5001, 0, 0)
        first = next(i + 1 for i, x in enumerate(complete) if i == x)
        for width in range(1, 8):
            nxt, cost, _ = app.generate(seed, first + width, 0, 0)
            queries = [(0, 150), (first, 151), (0, 152)]
            for start in range(first, first + width):
                queries.extend(((start, 200), (start, 2), (start, 0)))
            data = (nxt, cost, tuple(queries))
            verify(data, app.direct(*data))


def check_long(app):
    maximum = 10**15
    for seed, n, m, horizon in ((0, 1, 3, maximum), (9, 7, 8, maximum - 17),
                                 (-7, 1031, 21, maximum), (73, 5201, 27, maximum - 1)):
        data = app.generate(seed, n, m, horizon)
        nxt, cost, queries = data
        verify(data, tuple(orbit(nxt, cost, *q) for q in queries))

    # Alternate long requests across clips. Revisit the first clip after
    # indexing another, and include a stationary poster with a wide total.
    nxt, cost, _ = app.generate(42, 5201, 0, 0)
    still = next(i for i, v in enumerate(nxt) if i == v)
    assert still + 1 < len(nxt)
    mixed = ((still - 1, maximum), (still + 1, maximum - 3), (0, maximum),
             (still, maximum), (0, 0), (still + 1, 9), (0, maximum))
    expected = tuple(orbit(nxt, cost, *q) for q in mixed)
    assert expected[3][1] < -(1 << 63)
    verify((nxt, cost, mixed), expected)


if __name__ == "__main__":
    application = load_workload(sys.argv[1])
    check_generated(application)
    check_edges(application)
    check_long(application)
