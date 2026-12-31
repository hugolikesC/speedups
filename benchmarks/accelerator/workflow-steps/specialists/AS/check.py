"""Independent checks of word positions and net spacing adjustments."""

from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from specialist import solve


def load_workload(path):
    spec = spec_from_file_location("news_display", path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def check_shape(nxt):
    n = len(nxt)
    if n > 46:
        lifted = tuple(x if x > i else x + n for i, x in enumerate(nxt))
        assert all(1 <= x - i <= 46 for i, x in enumerate(lifted))
        assert all(a <= b for a, b in zip(lifted, lifted[1:]))
        cut = next(i for i, x in enumerate(lifted) if x >= n)
        assert 1 <= n - cut <= 46
        rotated = nxt[cut:] + nxt[:cut]
        assert all(a <= b for a, b in zip(rotated, rotated[1:]))


def check_result(nxt, cost, queries, expected):
    got = solve(nxt, cost, queries)
    assert type(got) is tuple and len(got) == len(queries) == len(expected)
    for i, item in enumerate(got):
        assert type(item) is tuple and len(item) == 2
        assert type(item[0]) is int and type(item[1]) is int
        assert item == expected[i], (len(nxt), i, queries[i], item, expected[i])


def by_laps(nxt, cost, start, steps):
    # Find a meeting on the cycle at two different speeds, without
    # assumptions about word widths or the order of the line ends.
    slow, fast = nxt[start], nxt[nxt[start]]
    while slow != fast:
        slow, fast = nxt[slow], nxt[nxt[fast]]

    word, total = start, 0
    while word != slow and steps:
        total += cost[word]
        word, slow = nxt[word], nxt[slow]
        steps -= 1
    if not steps:
        return word, total

    length, change, x = 1, cost[word], nxt[word]
    while x != word:
        length += 1
        change += cost[x]
        x = nxt[x]
    turns, remainder = divmod(steps, length)
    total += turns * change
    for _ in range(remainder):
        total += cost[word]
        word = nxt[word]
    return word, total


def short_tests(app):
    sizes = (1, 2, 3, 5, 8, 13, 23, 35, 44, 45, 46, 47, 48, 51, 68, 121, 237, 499)
    horizons = (0, 1, 2, 5, 9, 10, 11, 17, 24, 32, 61, 127, 193)
    trials = 0
    seam_run = False
    for seed in range(18):
        for n in sizes:
            m = (trials * 17 + 31) % 49
            horizon = horizons[trials % len(horizons)]
            data = app.generate(seed, n, m, horizon)
            check_shape(data[0])
            if n > 46 and data[0][0] == data[0][-1]:
                seam_run = True
            check_result(*data, app.direct(*data))
            trials += 1
    assert trials >= 180 and seam_run

    # Across the whole bulletin compare both sides of the route-cache
    # threshold with literal steps, including several starts per cycle.
    for seed, n in ((3, 47), (9, 64), (14, 121)):
        nxt, cost, _ = app.generate(seed, n, 0, 0)
        for low in (n - 1, n):
            boundary = tuple((x, k) for x in range(n) for k in (low, n, n + 1))
            check_result(nxt, cost, boundary, app.direct(nxt, cost, boundary))

    for seed, n in ((5, 47), (11, 320), (17, 1301)):
        nxt, cost, _ = app.generate(seed, n, 0, 0)
        check_shape(nxt)
        # All words request skips, including multiple starts whose
        # trajectories meet at the same break.
        queries = tuple((x, 11 + x % 19) for x in reversed(range(n)))
        queries += queries[::5] + ((0, 0), (0, 1), (0, 11))
        check_result(nxt, cost, queries, app.direct(nxt, cost, queries))
        small = ((0, 12), (n - 1, 11), (n // 2, 13), (0, 0))
        check_result(nxt, cost, small, app.direct(nxt, cost, small))


def long_tests(app):
    for seed, n in enumerate((1, 7, 34, 46, 47, 73, 283, 1231, 3079)):
        nxt, cost, queries = app.generate(seed, n, 43, 10**15)
        check_shape(nxt)
        check_result(nxt, cost, queries, tuple(by_laps(nxt, cost, *q) for q in queries))
        # After n departures some state has been visited twice.
        exact = tuple((x, n) for x in range(0, n, max(1, n // 53)))
        exact += exact[::-1] + ((0, n + 1), (n - 1, 10**15))
        pairs = tuple(by_laps(nxt, cost, *q) for q in exact)
        check_result(nxt, cost, exact, pairs)
        check_result(nxt, cost, exact[::-1], pairs[::-1])
        below = ((0, n - 1),)
        check_result(nxt, cost, exact + below, pairs + app.direct(nxt, cost, below))
        queries += queries[:4] + ((0, 0), (0, 17), (n - 1, 10**15 - 1))
        expected = tuple(by_laps(nxt, cost, *query) for query in queries)
        check_result(nxt, cost, queries, expected)
        check_result(nxt, cost, queries[::-1], expected[::-1])
        single = tuple((n - 1, k) for k in (10**15, 0, 13, 10**15 - 1, 13, 10**15))
        check_result(nxt, cost, single, tuple(by_laps(nxt, cost, *q) for q in single))


if __name__ == "__main__":
    app = load_workload(sys.argv[1])
    short_tests(app)
    long_tests(app)
