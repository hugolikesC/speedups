"""Validate report boundaries and compare against individual minute readings."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from workload import direct, generate


def validate(seed, n, horizon):
    batch = generate(seed, n, horizon)
    assert type(batch) is tuple and len(batch) == 2
    h, events = batch
    assert type(h) is int and h == horizon
    assert type(events) is tuple and len(events) == n
    for event in events:
        assert type(event) is tuple and len(event) == 3
        start, stop, flow = event
        assert type(start) is type(stop) is type(flow) is int
        assert 0 <= start <= stop <= h
        assert 4 <= flow <= 40
        assert 0 < stop - start <= 12 or h == 0
        assert stop - start >= 4 or stop == h
        # Two full passes of six twelve-minute zones plus a soaking break
        # end within 164 minutes of the controller start.
        phase = start % 1440
        assert phase < 284 or 780 <= phase < 1064
    assert batch == generate(seed, n, horizon)
    return events


def readings(horizon, events):
    minutes = {}
    for tick in range(horizon):
        flow = sum(rate for a, b, rate in events if a <= tick < b)
        minutes[flow] = minutes.get(flow, 0) + 1
    return tuple(sorted(minutes.items()))


def verify(horizon, events, expected):
    result = direct(horizon, events)
    assert type(result) is tuple
    for pair in result:
        assert type(pair) is tuple and len(pair) == 2
        assert type(pair[0]) is type(pair[1]) is int and pair[1] > 0
    assert result == expected
    assert sum(minutes for _, minutes in result) == horizon
    assert sum(flow * minutes for flow, minutes in result) == sum(
        (stop - start) * rate for start, stop, rate in events
    )


def main():
    # At minute four the first controller changes from 6 to 10. The
    # second controller contributes 8 during minutes two through five.
    events = ((0, 4, 6), (4, 9, 10), (2, 6, 8))
    verify(12, events, ((0, 3), (6, 2), (10, 3), (14, 2), (18, 2)))
    verify(5, ((0, 5, -7), (1, 5, 7), (5, 5, 2)), ((-7, 1), (0, 4)))
    cases = 0
    for seed in (-103, 0, 1, 27, 345, 2**79 + 9):
        for n in (0, 1, 2, 6, 17, 31):
            for horizon in (0, 1, 3, 5, 10, 23, 42, 79, 175):
                events = validate(seed, n, horizon)
                verify(horizon, events, readings(horizon, events))
                cases += 1

    for horizon in (781, 994, 1620):
        events = validate(87, 41, horizon)
        verify(horizon, events, readings(horizon, events))

    # At the maximum horizon check generation and repeated settings only.
    far = validate(156, 251, 10**15)
    assert far != validate(157, 251, 10**15)
    assert any(a > 2**32 for a, _, _ in far)
    assert any(row[1] == following[0] for row, following in zip(far, far[1:]))
    assert any(rate != far[0][2] for _, _, rate in far)
    assert any(
        (a + gap, b + gap, rate) in far
        for a, b, rate in far
        for gap in (1440, 2880, 4320)
    )
    print("Passed", cases, "tiny schedules, hand checks, longer windows and large generation")


if __name__ == "__main__":
    main()
