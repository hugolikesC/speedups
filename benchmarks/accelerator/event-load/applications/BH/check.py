"""Check the cue sheet and compare short shows with direct tick membership."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import direct, generate


def validate(data, n, horizon):
    assert type(data) is tuple and len(data) == 2
    h, events = data
    assert type(h) is int and h == horizon
    assert type(events) is tuple and len(events) == n
    for event in events:
        assert type(event) is tuple and len(event) == 3
        a, b, watts = event
        assert all(type(x) is int for x in event)
        assert 0 <= a <= b <= h and -1000000 <= watts <= 1000000


def reference(horizon, events):
    counts = {}
    for tick in range(horizon):
        level = sum(w for a, b, w in events if a <= tick < b)
        counts[level] = counts.get(level, 0) + 1
    return tuple(sorted(counts.items()))


def compare(horizon, events):
    result = direct(horizon, events)
    assert type(result) is tuple
    for pair in result:
        assert type(pair) is tuple and len(pair) == 2
        assert all(type(x) is int for x in pair)
        assert pair[1] > 0
    assert result == reference(horizon, events)
    assert sum(duration for _, duration in result) == horizon
    return result


def worked_example():
    # Two dark ticks and two wash-only ticks surround the main scene.
    # The focus replaces 400 W with 500 W for four ticks. Two adjacent
    # accents then add 600 W to the 1100 W wash and backlight.
    events = ((1, 11, 800), (4, 8, -400), (2, 10, 300), (4, 8, 500),
              (8, 9, 600), (9, 10, 600))
    assert compare(12, events) == ((0, 2), (800, 2), (1100, 2), (1200, 4), (1700, 2))
    assert compare(8, ((1, 5, 3), (4, 7, -4))) == ((-4, 2), (-1, 1), (0, 2), (3, 3))
    assert compare(3, ((0, 3, 9), (0, 3, -9), (3, 3, -5))) == ((0, 3),)


if __name__ == "__main__":
    worked_example()
    count = 0
    for seed in (-81, 0, 1, 109, 2**40 + 7):
        for n in (0, 1, 2, 3, 4, 7, 13, 24, 63, 101):
            for horizon in (0, 1, 2, 9, 27, 83):
                data = generate(seed, n, horizon)
                validate(data, n, horizon)
                assert data == generate(seed, n, horizon)
                result = compare(*data)
                assert all(level >= 0 for level, _ in result)
                count += 1

    long = generate(271, 4096, 10**15)
    validate(long, 4096, 10**15)
    assert long == generate(271, 4096, 10**15)
    assert long != generate(272, 4096, 10**15)
    cues = long[1]
    assert all(0 < a < b < 10**15 for a, b, _ in cues)
    assert any(w < 0 for _, _, w in cues)
    assert any(w > 0 for _, _, w in cues)
    assert any(left[0] > right[0] for left, right in zip(cues, cues[1:]))
    print(count, "tiny cue sheets, worked examples and large-horizon generation passed")
