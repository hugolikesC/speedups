"""Check subtitle intervals and independent display readings."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import direct, generate


def checked(seed, n, horizon):
    data = generate(seed, n, horizon)
    assert type(data) is tuple and len(data) == 2
    ticks, events = data
    assert type(ticks) is int and ticks == horizon
    assert type(events) is tuple and len(events) == n
    for event in events:
        assert type(event) is tuple and len(event) == 3
        assert all(type(v) is int for v in event)
        a, b, cells = event
        assert 0 <= a <= b <= horizon
        assert 1 <= cells <= 82
    assert data == generate(seed, n, horizon)
    return data


def verify(horizon, events):
    assert horizon <= 120
    expected = {}
    for frame in range(horizon):
        total = sum(cells for a, b, cells in events if a <= frame < b)
        expected[total] = expected.get(total, 0) + 1
    result = direct(horizon, events)
    assert type(result) is tuple
    for pair in result:
        assert type(pair) is tuple and len(pair) == 2
        assert type(pair[0]) is int and type(pair[1]) is int and pair[1] > 0
    assert result == tuple(sorted(expected.items()))
    assert sum(dt for _, dt in result) == horizon
    assert sum(v * dt for v, dt in result) == sum((b - a) * v for a, b, v in events)
    return result


def check():
    # The page change at tick 3 replaces 12 cells with 16. The ten
    # readings are 8, 40, 32, 36, 36, 15, 32, 32, 32, 0.
    example = ((1, 5, 20), (5, 9, 15), (1, 3, 12), (3, 5, 16), (6, 9, 17), (0, 2, 8))
    assert verify(10, example) == ((0, 1), (8, 1), (15, 1), (32, 4), (36, 2), (40, 1))
    signed = ((1, 5, -4), (1, 5, 4), (3, 3, -10), (0, 1, -2), (1, 4, -2))
    assert verify(5, signed) == ((-2, 4), (0, 1))

    cases = 0
    for seed in (-7, 0, 7, 83, 2**71 + 15):
        for n in (0, 1, 2, 3, 4, 7, 12, 19, 41):
            for horizon in (0, 1, 2, 7, 19, 47, 120):
                verify(*checked(seed, n, horizon))
                cases += 1
    assert cases == 315

    # A sound caption can extend past the last spoken cue.
    overhang = False
    for seed in range(100):
        _, events = checked(seed, 3, 119)
        verify(119, events)
        overhang |= events[-1][0] < events[0][0] and events[-1][1] > events[0][1]
    assert overhang

    # Large clocks are generation-only. Nearest-tick rounding on two clocks
    # can disagree by at most half a tick from each after conversion.
    _, coarse = checked(38, 501, 120)
    for horizon in (10**15 - 1, 10**15):
        _, fine = checked(38, 501, horizon)
        assert fine != checked(39, 501, horizon)[1]
        assert all(0 < a < b < horizon for a, b, _ in fine)
        assert any(x[0] > y[0] for x, y in zip(fine, fine[1:]))
        assert {a for a, _, _ in fine} & {b for _, b, _ in fine}
        assert len({w for _, _, w in fine}) > 1
        for (a, b, w), (x, y, v) in zip(coarse, fine):
            assert w == v
            assert 2 * abs(a * horizon - x * 120) <= horizon + 120
            assert 2 * abs(b * horizon - y * 120) <= horizon + 120


if __name__ == "__main__":
    check()
