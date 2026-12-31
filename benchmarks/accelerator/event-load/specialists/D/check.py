"""Check the parking specialist against independent span calculations."""

import importlib.util
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from specialist import solve


def reference(horizon, events):
    cuts = {0, horizon}
    for a, b, _ in events:
        cuts.update((a, b))
    cuts = sorted(cuts)
    durations = {}
    for left, right in zip(cuts, cuts[1:]):
        # Inspect the original bookings anew for every occupied span.
        load = sum(w for a, b, w in events if a <= left and right <= b)
        durations[load] = durations.get(load, 0) + right - left
    return tuple(sorted(durations.items()))


def verify(horizon, events):
    expected = reference(horizon, events)
    got = solve(horizon, events)
    assert type(got) is tuple
    assert all(type(pair) is tuple and len(pair) == 2 and
               all(type(v) is int for v in pair) and pair[1] > 0
               for pair in got)
    assert got == expected, (horizon, len(events), got[:5], expected[:5])
    assert sum(d for _, d in got) == horizon
    assert sum(w * d for w, d in got) == sum((b - a) * w for a, b, w in events)
    return got


def check(workload):
    for seed in range(256):
        h, events = workload.generate(seed, (seed * 7) % 39, (seed * 13) % 89)
        assert verify(h, events) == workload.direct(h, events)

    for n, horizon in ((540, 1), (541, 37), (512, 3072), (512, 3073),
                       (247, 1440 * 1025), (432, 1440 * 1025 - 1),
                       (15, 10**15), (360, 10**15 - 1),
                       (540, 10**15 - 5), (541, 10**15 - 17),
                       (1081, 10**15 - 119)):
        h, events = workload.generate(873 + n, n, horizon)
        expected = verify(h, events)
        assert solve(h, events[::-1]) == expected

    # At exact grid points a twelve-bay loan cancels three parties.
    # Stretching the clock by one tick exposes two single-tick fringes.
    unit = 1 << 30
    for extra in (0, 1):
        h = 1440 * unit + extra
        start, stop = 990 * unit, 1435 * unit
        group = ((start, stop + extra, 5), (start, stop + extra, 5),
                 (start, stop + extra, 2), (start + extra, stop, -12))
        expected = ((0, h - 2), (1200, 2)) if extra else ((0, h),)
        assert verify(h, group * 100) == expected

    # Off-grid controls exercise both safeguards. First two positive
    # changes collide, then a later arrival shares an earlier exit's bin.
    h = 1440 * unit
    verify(h, ((0, 8, 1), (1, 9, 2)) * 200)
    verify(h, ((0, unit, 3), (unit + 1, unit * 2, 1)) * 200)
    assert verify(10**15, ()) == ((0, 10**15),)
    print("Parking specialist checks passed")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Pass the path to workload.py")
    spec = importlib.util.spec_from_file_location("parking_workload", sys.argv[1])
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    check(module)
