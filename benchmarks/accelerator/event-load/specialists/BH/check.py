"""Differential checks using one supplied console workload."""

from collections import Counter
import importlib.util
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from specialist import solve


def by_tick(horizon, events):
    assert horizon <= 256
    ticks = (sum(w for a, b, w in events if a <= t < b) for t in range(horizon))
    return tuple(sorted(Counter(ticks).items()))


def by_span(horizon, events):
    # Index distinct boundaries, then paint every elementary span of
    # each cue independently. This uses no track or scene assumptions.
    times = sorted({0, horizon}.union(t for a, b, _ in events for t in (a, b)))
    index = {t: i for i, t in enumerate(times)}
    values = [0] * (len(times) - 1)
    for a, b, w in events:
        for i in range(index[a], index[b]):
            values[i] += w
    durations = Counter()
    for i, w in enumerate(values):
        durations[w] += times[i + 1] - times[i]
    return tuple(sorted(durations.items()))


def verify(horizon, events, expected):
    got = solve(horizon, events)
    assert type(got) is tuple
    assert all(type(pair) is tuple and len(pair) == 2 and
               type(pair[0]) is int and type(pair[1]) is int and pair[1] > 0
               for pair in got)
    assert got == expected, (horizon, len(events), events[:6], got[:10], expected[:10])
    assert sum(d for _, d in got) == horizon
    assert sum(w * d for w, d in got) == sum((b - a) * v for a, b, v in events)


def check_cancellation():
    # A 300 W spot exactly offsets the 300 W dimmer on a 1200 W wash.
    single = ((4, 68, 1200), (20, 26, -300), (8, 64, 240), (20, 26, 300))
    verify(72, single, ((0, 8), (1200, 8), (1440, 56)))

    # The next wash starts four units before the first ends. Accents
    # cover both the rim and the two-wash overlap. The focus cancels
    # exactly in the first scene but only partially in the second.
    show = (
        (4, 68, 1200), (20, 26, -300), (64, 128, 1600), (84, 92, -400),
        (8, 64, 240), (68, 124, 360), (20, 26, 300), (84, 92, 600),
        (62, 63, 200), (64, 65, 200), (66, 67, 200), (126, 127, 400),
    )
    for h in (1, 6, 27, 132, 10**15):
        events = tuple(((a * h + 66) // 132, (b * h + 66) // 132, w)
                       for a, b, w in show)
        verify(h, events, by_span(h, events))


def check_peak():
    # The largest allowed washes overlap for four units. Two of those
    # units also carry the largest accent. Exercise the last table cell.
    starts = range(4, 9004, 60)
    front, rim, focus, accents = [], [], [], []
    for a in starts:
        front.extend(((a, a + 64, 4000), (a + 16, a + 22, -3000)))
        rim.append((a + 4, a + 60, 1400))
        focus.append((a + 16, a + 22, 1000))
        accents.extend(((a + 60, a + 61, 960), (a + 62, a + 63, 960)))
    cues = tuple(front + rim + focus + accents)
    h = starts[-1] + 68
    expected = by_span(h, cues)
    assert expected[-1] == (8960, 2 * (len(starts) - 1))
    verify(h, cues, expected)


def check_workload(workload):
    for trial in range(420):
        h, events = workload.generate(trial * 973 + 5, trial % 79, (trial * 41) % 137)
        expected = by_tick(h, events)
        assert expected == workload.direct(h, events)
        verify(h, events, expected)

    for seed in (7, 52, 901):
        for count in range(81):
            # Cut through every part of the final scene including its pulses.
            h, events = workload.generate(seed, count, 10**15 - count)
            verify(h, events, by_span(h, events))

    for seed, count, horizon in (
        (53, 896, 10**15), (8, 897, 10**15 - 11),
        (60, 898, 2**47 + 1), (7, 2049, 10**14 + 191),
        (83, 1000, 1), (67, 1234, 517), (177, 1729, 19043),
    ):
        h, events = workload.generate(seed, count, horizon)
        verify(h, events, by_span(h, events))


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Supply the designated workload.py")
    spec = importlib.util.spec_from_file_location("console_workload", sys.argv[1])
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    check_cancellation()
    check_peak()
    check_workload(module)
    print("OK for 420 tiny trials, partial exports, cancellations and long clocks")
