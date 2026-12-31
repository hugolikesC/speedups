"""Deterministic checks for park permits and the minute-by-minute control."""

import sys
from pathlib import Path
from random import Random

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import direct, generate


def sample(seed, n, horizon):
    data = generate(seed, n, horizon)
    assert type(data) is tuple and len(data) == 2
    h, events = data
    assert type(h) is int and h == horizon
    assert type(events) is tuple and len(events) == n
    for index, event in enumerate(events):
        assert type(event) is tuple and len(event) == 3
        assert all(type(field) is int for field in event)
        a, b, load = event
        assert 0 <= a <= b <= h and (a < b or h == 0)
        assert -10**6 <= load <= 10**6
        if load < 0:
            assert index > 0
            start, end, places = events[index - 1]
            assert (a, b) == (start, end) and -load <= places
    assert data == generate(seed, n, horizon)
    return events


def verify(h, events, expected=None):
    assert h <= 600
    # Independently test containment at each minute, including idle minutes.
    counts = {}
    for t in range(h):
        level = sum(w for a, b, w in events if a <= t < b)
        counts[level] = counts.get(level, 0) + 1
    result = direct(h, events)
    assert type(result) is tuple
    for pair in result:
        assert type(pair) is tuple and len(pair) == 2
        assert type(pair[0]) is int and type(pair[1]) is int and pair[1] > 0
    assert result == tuple(sorted(counts.items()))
    if expected is not None:
        assert result == expected
    return result


def main():
    verify(0, ((0, 0, -5),), ())
    verify(17, (), ((0, 17),))
    verify(90, ((0, 60, 12), (30, 75, 8), (45, 60, -4)),
           ((0, 15), (8, 15), (12, 30), (16, 15), (20, 15)))
    verify(8, ((1, 5, 3), (4, 7, -4)), ((-4, 2), (-1, 1), (0, 2), (3, 3)))
    verify(4, ((0, 2, 7), (2, 4, 7), (0, 4, -7), (1, 1, 15)), ((0, 4),))

    rng = Random(63141)
    edges = (0, 1, 14, 15, 16, 120, 180, 181, 539, 540, 541)
    for seed in range(240):
        h = edges[seed] if seed < len(edges) else rng.randrange(200)
        n = rng.randrange(32)
        events = sample(seed, n, h)
        assert all(k >= 0 for k, _ in verify(h, events))
        arbitrary = []
        for _ in range(n):
            a, b = sorted((rng.randrange(h + 1), rng.randrange(h + 1)))
            arbitrary.append((a, b, rng.randint(-10**6, 10**6)))
        verify(h, tuple(arbitrary))

    # Never use the dense control for long reporting windows.
    week = 7 * 1440
    for h in (1440, 1441, 5 * 1440 + 12, week, 12 * week, 10**15):
        first = sample(4231, 400, h)
        assert first != sample(4232, 400, h)
        if h == 12 * week:
            lines = set(first)
            assert any(w > 0 and (a + week, b + week, w) in lines for a, b, w in first)
            assert any(w > 0 and (a, b, -w) in lines for a, b, w in first)
            assert any((a // 1440) % 7 >= 5 for a, _, _ in first)
    assert sample(7, 0, 10**15) == ()
    print('Passed 240 generated and 240 arbitrary tiny cases, hand cases and long schedules.')


if __name__ == '__main__':
    main()
