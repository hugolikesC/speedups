"""Check generated lighting schedules against literal tick readings."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import direct, generate


def checked_input(seed, n, horizon):
    data = generate(seed, n, horizon)
    assert type(data) is tuple and len(data) == 2
    ticks, events = data
    assert type(ticks) is int and ticks == horizon
    assert type(events) is tuple and len(events) == n
    for event in events:
        assert type(event) is tuple and len(event) == 3
        assert all(type(value) is int for value in event)
        a, b, watts = event
        assert 0 <= a <= b <= horizon
        assert a < b or not horizon
        assert 0 < abs(watts) <= 1_000_000
    for i in range(0, n, 6):
        group = events[i:i + 6]
        assert all(w > 0 for _, _, w in group[:5])
        if len(group) >= 4:
            assert group[2] == group[3]
        if len(group) == 6:
            first, last, power = group[1]
            dim, resume, change = group[-1]
            assert first <= dim <= resume <= last
            assert power + 2 * change == 0
            assert group[2][:2] == group[4][:2]
    assert generate(seed, n, horizon) == data
    return data


def verify(horizon, events):
    assert horizon <= 192
    observed = {}
    for t in range(horizon):
        reading = sum(w for start, stop, w in events if start <= t < stop)
        observed[reading] = observed.get(reading, 0) + 1
    answer = direct(horizon, events)
    assert type(answer) is tuple
    for pair in answer:
        assert type(pair) is tuple and len(pair) == 2
        assert type(pair[0]) is int and type(pair[1]) is int and pair[1] > 0
    assert answer == tuple(sorted(observed.items()))
    assert sum(span for _, span in answer) == horizon
    assert sum(w * span for w, span in answer) == sum((b-a) * w for a, b, w in events)
    return answer


def check():
    # Individual readings are 0, 100, 700, 1100, 800, 1100, 700, 700, 100, 0.
    hand = ((1, 9, 100), (2, 8, 600), (3, 6, 200), (3, 6, 200), (4, 5, -300))
    assert verify(10, hand) == ((0, 2), (100, 2), (700, 3), (800, 1), (1100, 2))
    signed = ((2, 4, -1), (4, 7, -1), (1, 5, 3), (1, 5, -3), (6, 6, 777))
    assert verify(7, signed) == ((-1, 5), (0, 2))

    cases = 0
    for seed in (-5, 0, 1, 5, 2**70 + 23):
        for n in (0, 1, 2, 4, 5, 6, 7, 12, 19, 32):
            for horizon in (0, 1, 8, 31, 95, 96, 191, 192):
                answer = verify(*checked_input(seed, n, horizon))
                assert all(w >= 0 for w, _ in answer)
                cases += 1
    assert cases == 400

    # On a minute clock the original practice lengths are exact.
    _, minute_events = checked_input(72, 84, 14 * 1440)
    for day in range(14):
        path, home, bend, _, _, dim = minute_events[6*day:6*day + 6]
        assert day * 1440 <= path[0] < path[1] <= (day + 1) * 1440
        assert path[0] + 10 == home[0] and path[1] - 10 == home[1]
        assert home[1] - home[0] - 10 in (60, 75, 90, 105, 120)
        assert bend[1] - bend[0] in (15, 20, 25, 55, 70, 85, 100, 115)
        assert dim[1] - dim[0] in (5, 10)
    for horizon in (10**15 - 1, 10**15):
        # A finer clock should preserve the same bookings. Check the
        # enclosing tick boundaries using integer cross products.
        _, fine_events = checked_input(72, 84, horizon)
        minutes = 14 * 1440
        for (a, b, w), (first, after, watts) in zip(minute_events, fine_events):
            assert w == watts
            assert first * minutes <= a * horizon < (first + 1) * minutes
            assert (after - 1) * minutes < b * horizon <= after * minutes
        large = checked_input(92, 173, horizon)
        assert large != checked_input(93, 173, horizon)
        assert all(0 < a < b < horizon for a, b, _ in large[1])


if __name__ == "__main__":
    check()
