"""Check short controller logs by tick and long logs by exact time spans."""

import importlib.util
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from specialist import solve


def by_tick(horizon, events):
    durations = {}
    for tick in range(horizon):
        load = sum(w for a, b, w in events if a <= tick < b)
        durations[load] = durations.get(load, 0) + 1
    return tuple(sorted(durations.items()))


def by_span(horizon, events):
    # Recompute the covering set from scratch at every distinct span.
    cuts = {0, horizon}
    for a, b, _ in events:
        cuts.update((a, b))
    points = sorted(cuts)
    durations = {}
    for left, right in zip(points, points[1:]):
        load = sum(w for a, b, w in events if a <= left and right <= b)
        durations[load] = durations.get(load, 0) + (right - left)
    return tuple(sorted(durations.items()))


def verify(horizon, events, expected):
    output = solve(horizon, events)
    assert type(output) is tuple
    for row in output:
        assert type(row) is tuple and len(row) == 2
        assert type(row[0]) is type(row[1]) is int and row[1] > 0
    assert output == expected, (horizon, len(events), output, expected)
    assert sum(t for _, t in output) == horizon
    assert sum(w * t for w, t in output) == sum((b - a) * w for a, b, w in events)


def hand_checks():
    # A 75-tick run includes 11 quiet ticks and 13 ticks with jets.
    events = (
        (5, 80, 250), (33, 44, -113), (10, 12, 90), (20, 23, 90),
        (50, 54, 90), (70, 74, 90), (84, 92, 120),
    )
    verify(100, events, ((0, 17), (120, 8), (137, 11), (250, 51), (340, 13)))
    # Full cancellation exercises the short-log path beyond the
    # generated partial reductions. Only the central tick is idle.
    h = 10**15
    m = h // 2
    opposite = ((0, h, 750), (m, m + 1, -750), (9, h, 120), (9, h, -120))
    verify(h, opposite, ((0, 1), (750, h - 1)))


def main():
    spec = importlib.util.spec_from_file_location("controller", sys.argv[1])
    workload = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(workload)
    hand_checks()

    for trial in range(270):
        n = (37 * trial) % 127
        horizons = (0, 1, 9, max(0, n - 1), n, n + 1, 2 * n + 7, 65, 151)
        data = workload.generate(109 * trial - 31, n, horizons[trial % len(horizons)])
        expected = by_tick(*data)
        assert workload.direct(*data) == expected
        verify(*data, expected)

    # Count shared first-day talks independently of main start times.
    # The final record count cycles through all seven truncation offsets.
    sizes = set()
    offsets = set()
    for seed in range(21):
        n = 113 + seed
        h, rows = workload.generate(seed, n, 10**15 - seed)
        banks = sum(a == rows[1][0] for a, _, _ in rows[1::7])
        if banks not in sizes:
            # Stop after full days, after a single new main starts, or
            # with a second bank whose quiet adjustment may be missing.
            for tail in (0, 1, 2, 8, 9):
                count = 21 * banks + tail
                data = workload.generate(seed, count, count)
                verify(*data, by_span(*data))
        sizes.add(banks)
        offsets.add(n % 7)
        assert any(w < 0 and a < b for a, b, w in rows)
        verify(h, rows, by_span(h, rows))
    assert sizes == set(range(3, 9)), sizes
    assert offsets == set(range(7))
    print("Checked 270 small logs, 30 day boundaries, 21 large horizons and two hand examples")


if __name__ == "__main__":
    main()
