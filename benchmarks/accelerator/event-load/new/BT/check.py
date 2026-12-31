"""Small independent checks for dispatch records and their time bins."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import direct, generate


def checked_log(seed, n, horizon):
    job = generate(seed, n, horizon)
    assert type(job) is tuple and len(job) == 2
    assert generate(seed, n, horizon) == job
    size, events = job
    assert type(size) is int and size == horizon
    assert type(events) is tuple and len(events) == n
    for event in events:
        assert type(event) is tuple and len(event) == 3
        start, stop, load = event
        assert type(start) is type(stop) is type(load) is int
        assert 0 <= start <= stop <= horizon and 0 < abs(load) <= 1_000_000
    for i in range(0, n - 1, 2):
        assert events[i][2] == -events[i + 1][2] < 0
    if n % 2:
        assert events[-1][2] > 0
    return events


def check_scale(seconds, events, horizon):
    # The centre immediately before a cut must precede its boundary.
    # The next centre is on or after it, including an exact tie.
    for raw, sampled in zip(seconds, events):
        assert raw[2] == sampled[2]
        for t, cut in zip(raw[:2], sampled[:2]):
            assert (2 * cut - 1) * 86_400 < 2 * t * horizon <= (2 * cut + 1) * 86_400


def check_ticks(horizon, events):
    assert horizon <= 128
    histogram = {}
    for t in range(horizon):
        level = sum(w for a, b, w in events if a <= t < b)
        histogram[level] = histogram.get(level, 0) + 1
    expected = tuple(sorted(histogram.items()))
    result = direct(horizon, events)
    assert type(result) is tuple and result == expected
    for pair in result:
        assert type(pair) is tuple and len(pair) == 2
        assert type(pair[0]) is type(pair[1]) is int and pair[1] > 0
    assert sum(width for _, width in result) == horizon
    assert sum(load * width for load, width in result) == sum(
        (b - a) * w for a, b, w in events
    )
    assert direct(horizon, events[::-1]) == result


def main():
    # The first delayed van leaves two negative ticks. The unexpected
    # delivery gives one tick of ten totes and another of two.
    hand = ((1, 5, -8), (3, 6, 8), (6, 8, -3), (6, 8, 3), (5, 7, 2))
    assert direct(10, hand) == ((-8, 2), (0, 6), (2, 1), (10, 1))
    check_ticks(10, hand)

    cases = 0
    for seed in (-17, 0, 1, 9187, 2**70 + 5):
        for n in (0, 1, 2, 3, 7, 8, 13, 20, 25, 26, 27, 49, 84):
            seconds = checked_log(seed, n, 86_400)
            assert all(0 < a < b < 86_400 for a, b, _ in seconds)
            for horizon in (0, 1, 2, 9, 24, 53, 121):
                events = checked_log(seed, n, horizon)
                check_scale(seconds, events, horizon)
                check_ticks(horizon, events)
                cases += 1
    assert cases >= 180

    # Inspect scaled endpoints at large horizons without allocating ticks.
    for seed, n in ((0, 0), (-58, 1), (13, 46), (291, 641)):
        seconds = checked_log(seed, n, 86_400)
        for horizon in (10**15, 10**15 - 7):
            events = checked_log(seed, n, horizon)
            check_scale(seconds, events, horizon)
            assert all(2**32 < a < b < horizon for a, b, _ in events)
    assert generate(1, 64, 86_400) != generate(2, 64, 86_400)
    print(f"Passed {cases} small timelines, hand calculation and large time checks")


if __name__ == "__main__":
    main()
