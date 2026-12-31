"""Compare calendar shortcuts with direct minutes and independent interval sums."""

import importlib.util
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from specialist import solve


def regions(horizon, events):
    # No slot alignment or independence of days is assumed.
    edges = {0, horizon}
    for a, b, _ in events:
        edges.update((a, b))
    cuts = sorted(edges)
    result = {}
    for left, right in zip(cuts, cuts[1:]):
        load = sum(w for a, b, w in events if a <= left and right <= b)
        result[load] = result.get(load, 0) + right - left
    return tuple(sorted(result.items()))


def verify(horizon, events, expected):
    actual = solve(horizon, events)
    assert type(actual) is tuple
    for pair in actual:
        assert type(pair) is tuple and len(pair) == 2
        assert all(type(v) is int for v in pair) and pair[1] > 0
    assert actual == expected, (horizon, len(events), actual, expected)
    assert sum(minutes for _, minutes in actual) == horizon
    assert sum(level * minutes for level, minutes in actual) == sum(
        (b - a) * weight for a, b, weight in events
    )


def by_hand():
    # A cancellation, then two minute-precision starts and a smaller group.
    verify(14, ((0, 14, 13), (0, 14, -13), (3, 14, 9), (6, 14, 7), (6, 14, -3)),
           ((0, 3), (9, 3), (13, 8)))
    # A guest joins after a quarter hour. The final booking lasts 11 minutes.
    verify(131, ((0, 60, 12), (0, 60, -12), (45, 120, 18), (60, 120, 4),
                 (120, 131, 6)), ((0, 45), (6, 11), (18, 15), (22, 60)))
    # At 15 rows the sparse method handles this calendar. Two more cancelling
    # lines push the same headcounts through the compressed calendar.
    late = ((1441, 1455, 7), (1448, 1455, 9), (1448, 1455, -3))
    for copies in (6, 7):
        rows = ((0, 45, 12), (0, 45, -12)) * copies + late
        verify(1455, rows, ((0, 1441), (7, 7), (13, 7)))
    verify(16, ((0, 16, 8), (15, 16, 7)), ((8, 15), (15, 1)))
    huge = 10**15
    rows = ((0, 60, 12), (0, 60, -12), (1440, 1500, 9), (1455, 1500, 4),
            (2880, 2925, 16), (2895, 2970, 8), (2895, 2970, -8), (4320, 4380, 18))
    answer = ((0, huge - 165), (9, 15), (13, 45), (16, 45), (18, 60))
    verify(huge, rows, answer)
    verify(huge, rows[::-1], answer)


def run(path):
    spec = importlib.util.spec_from_file_location("park_workload", path)
    workload = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(workload)
    by_hand()
    short = (0, 1, 2, 14, 15, 16, 29, 30, 44, 45, 46, 119, 120, 121,
             180, 181, 360, 719, 870, 871, 1439, 1440, 1441, 1454, 1455,
             1456, 1497, 2880, 2895, 2896, 7201, 8040, 10095, 10231)
    small = 0
    for n in (0, 1, 2, 3, 8, 16, 17, 37, 58, 120):
        for h in short:
            args = workload.generate(7103 * n - 19 * h, n, h)
            expected = regions(*args)
            assert workload.direct(*args) == expected
            verify(*args, expected)
            small += 1

    opening = (10**15 // 1440 - 1) * 1440
    large = (opening, opening + 1, opening + 14, opening + 15, opening + 16, 10**15)
    for i, h in enumerate(large):
        args = workload.generate(163 + i, 83 + i * 41, h)
        verify(*args, regions(*args))
    # Force a final partial day even when a uniform random draw would miss it.
    h = opening + 15
    tail = ((opening + 2, h, 13), (opening + 2, h, -13),
            (opening + 5, h, 19), (opening + 9, h, 14), (opening + 9, h, -7))
    verify(h, tail, ((0, h - 10), (19, 4), (26, 6)))
    print(small, "small and", len(large), "huge generated comparisons plus hand cases passed")


if __name__ == "__main__":
    run(sys.argv[1])
