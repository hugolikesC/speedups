"""Cross-check the lighting specialist with an independent interval calculation."""

from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from specialist import solve


def load_application(path):
    spec = spec_from_file_location("lighting_workload", path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def reference(horizon, events):
    # Every interval is constant across a gap between consecutive cuts.
    cuts = {0, horizon}
    for a, b, _ in events:
        cuts.update((a, b))
    ordered = sorted(cuts)
    totals = {}
    for left, right in zip(ordered, ordered[1:]):
        power = sum(w for a, b, w in events if a <= left < b)
        totals[power] = totals.get(power, 0) + right - left
    return tuple(sorted(totals.items()))


def check(horizon, events):
    got = solve(horizon, events)
    expected = reference(horizon, events)
    assert type(got) is tuple
    for row in got:
        assert type(row) is tuple and len(row) == 2
        assert type(row[0]) is type(row[1]) is int and row[1] > 0
    assert got == expected, (horizon, events[:6], got, expected)
    assert sum(t for _, t in got) == horizon
    assert sum(t*w for w, t in got) == sum((b-a)*w for a, b, w in events)
    return got


def check_generated(app):
    for i in range(360):
        h = (i * 37) % 231
        n = (i * 17) % 40
        data = app.generate(i - 180, n, h)
        assert check(*data) == app.direct(*data)
    for seed, count, horizon in (
        (3, 137, 10**15),
        (-41, 159, 10**15 - 1),
        (15, 93, 2**48 + 17),
        (8, 202, 10**14 + 23),
    ):
        check(*app.generate(seed, count, horizon))


def clip(base, end, roster):
    return tuple((base+a, base+min(b, end), w) for a, b, w in roster if a < end)


def check_rosters():
    # The weekend shade reduction and extra lamps cancel for 14 slots.
    # Base power runs for 16 + 14 + 24 slots. Cleaning takes three more.
    weekend = ((0, 64, 144), (0, 67, 48), (16, 34, -24), (20, 40, 24))
    assert check(576, clip(480, 96, weekend)) == (
        (0, 509), (48, 3), (168, 4), (192, 54), (216, 6)
    )
    aligned = ((0, 60, 240), (0, 62, 64), (20, 38, -32), (20, 40, 48))
    lagged = ((0, 68, 180), (0, 72, 80), (16, 37, -40), (23, 43, 36))
    weekday = ((0, 72, 288), (0, 76, 80), (16, 38, -40), (7, 16, 48), (45, 57, 48))
    rush = (weekday[0], weekday[1], weekday[3], weekday[4])

    # Cut each roster at every local slot and after every possible entry.
    # A second bank on the same date can also stop after just one strip.
    for base, roster in ((0, weekday), (0, rush), (480, weekend),
                         (480, aligned), (576, lagged), (576, weekend[:2] + weekend[3:])):
        for end in range(1, 78):
            rows = clip(base, end, roster)
            for count in range(1, len(rows) + 1):
                check(base + end, rows[:count])
                check(base + end, rows + rows[:count])

    # Revisit one busy day after a distant roster. No dense control here.
    far = (7 * 10**12 + 5) * 96
    for end in (19, 21, 30, 38, 64, 70):
        day = clip(far, end, weekend)
        check(far + end, day + clip(0, 96, weekday) + clip(far, end, aligned))


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Supply the workload module as the only argument")
    check_generated(load_application(sys.argv[1]))
    check_rosters()
