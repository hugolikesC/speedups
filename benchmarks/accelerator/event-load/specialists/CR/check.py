"""Compare the booking specialist with an independent interval painter."""

from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from specialist import solve


def paint(horizon, events):
    """Add each booking to every elementary span it covers."""
    cuts = {0, horizon}
    for start, stop, _ in events:
        cuts.update((start, stop))
    cuts = sorted(cuts)
    index = {tick: i for i, tick in enumerate(cuts)}
    power = [0] * (len(cuts) - 1)
    for start, stop, watts in events:
        for i in range(index[start], index[stop]):
            power[i] += watts
    totals = {}
    for i, watts in enumerate(power):
        totals[watts] = totals.get(watts, 0) + (cuts[i + 1] - cuts[i])
    return tuple(sorted(totals.items()))


def verify(horizon, events, expected=None):
    if expected is None:
        expected = paint(horizon, events)
    got = solve(horizon, events)
    assert type(got) is tuple
    for pair in got:
        assert type(pair) is tuple and len(pair) == 2
        assert type(pair[0]) is type(pair[1]) is int and pair[1] > 0
    assert sum(duration for _, duration in got) == horizon
    assert got == expected, (horizon, len(events), got, expected)


def main(path):
    spec = spec_from_file_location("bookings", path)
    app = module_from_spec(spec)
    spec.loader.exec_module(app)

    for seed in range(256):
        horizon, events = app.generate(seed, (seed * 13) % 41, seed % 79)
        expected = paint(horizon, events)
        assert expected == app.direct(horizon, events)
        verify(horizon, events, expected)
    verify(8, ((1, 5, 3), (4, 7, -4)))
    verify(0, ((0, 0, 1),))
    verify(7, ((0, 3, 1), (3, 7, 1), (4, 4, 8), (2, 5, -3)))

    large = (10**15, 10**15 - 13, (2016 << 33) + 1009, (2016 << 37) - 1)
    for seed, horizon in enumerate(large):
        verify(horizon, ())
        for n in (13, 600):
            _, events = app.generate(seed, n, horizon)
            verify(horizon, events)
            opposite = tuple((a, b, -w) for a, b, w in reversed(events))
            verify(horizon, events + opposite)
            verify(horizon, opposite + events[::3])

    # Exercise every neighboring pair, including exports at shift transitions.
    for horizon in (2015, 2016, 4031, 4032, 4033, 8063, 8064, *large):
        ticks = [(s * horizon + 1007) // 2016 for s in range(2017)]
        spans = tuple((a, b, i % 17 - 8)
                      for i, (a, b) in enumerate(zip(ticks, ticks[1:])))
        verify(horizon, spans[::-1])

    # Padding a schedule with empty bookings must leave the answer unchanged
    # as the representation switches from a dictionary to an array.
    for horizon in (4031, 8063, (2016 << 37) - 1):
        _, events = app.generate(93, 17, horizon)
        expected = paint(horizon, events)
        for n in (503, 504, 505, 17):
            padded = events + ((horizon, horizon, -10**6),) * (n - len(events))
            verify(horizon, padded, expected)

    h = 10**15
    full = ((0, h, 10**6), (h // 2, h, -10**6)) * 100_000
    verify(h, full, ((0, h // 2), (10**11, h // 2)))
    print("Booking checks passed")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Supply the path to workload.py")
    main(sys.argv[1])
