"""Compare the roster with an independent count at each five-minute tick."""

import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
from workload import direct, generate


def schedule(seed, count, duration):
    batch = generate(seed, count, duration)
    assert type(batch) is tuple and len(batch) == 2
    assert batch == generate(seed, count, duration)
    horizon, events = batch
    assert type(horizon) is int and horizon == duration
    assert type(events) is tuple and len(events) == count
    for row in events:
        assert type(row) is tuple and len(row) == 3
        assert all(type(v) is int for v in row)
        start, end, people = row
        assert 0 <= start <= end <= horizon
        assert 1 <= abs(people) <= 4
        if horizon:
            assert 1 <= end - start <= 6
            assert start // 96 == (end - 1) // 96
    return events


def literal(duration, events):
    histogram = {}
    for tick in range(duration):
        active = sum(players for a, b, players in events if a <= tick < b)
        assert active >= 0
        histogram[active] = histogram.get(active, 0) + 1
    return tuple(sorted(histogram.items()))


def compare(duration, events):
    result = direct(duration, events)
    assert type(result) is tuple
    for pair in result:
        assert type(pair) is tuple and len(pair) == 2
        assert type(pair[0]) is int and type(pair[1]) is int and pair[1] > 0
    assert result == literal(duration, events)
    assert sum(length for _, length in result) == duration
    assert sum(p * t for p, t in result) == sum((b-a)*p for a, b, p in events)


def main():
    # The first duet starts one player short. A soloist overlaps it.
    # The trio has a guest at the end. The last two ticks are idle.
    example = ((0, 5, 2), (1, 6, 1), (6, 12, 3), (0, 2, -1), (10, 12, 1))
    answer = ((0, 2), (1, 2), (2, 1), (3, 7), (4, 2))
    assert direct(14, example) == literal(14, example) == answer
    extra = ((6, 10, 2), (6, 10, -2), (3, 3, 4))
    assert direct(14, tuple(reversed(example + extra))) == answer

    cases = 0
    for h in (0, 1, 2, 3, 4, 5, 6, 7, 11, 12, 13, 18, 29, 32, 65, 95, 96, 97, 191, 193):
        for n in (0, 1, 2, 3, 4, 6, 9, 12, 17, 21, 27, 43):
            events = schedule(61 * cases - 501, n, h)
            compare(h, events)
            cases += 1

    # Generate only. The dense control is deliberately limited to short logs.
    horizon = 10**15
    assert schedule(0, 0, horizon) == ()
    long_log = schedule(62, 1024, horizon)
    assert long_log != schedule(63, 1024, horizon)
    assert max(b for _, b, _ in long_log) > 10**12
    records = set(long_log)
    assert any((a, b, -v) in records for a, b, v in records if v > 1)
    assert any(v < 0 and b-a <= 2 for a, b, v in long_log)
    assert any(x[0] > y[0] for x, y in zip(long_log, long_log[1:]))
    assert any(x[1] == y[0] for x, y in zip(long_log, long_log[1:]))
    print(cases, "small schedules, manual totals and large generation passed")


if __name__ == "__main__":
    main()
