"""Check passenger counts independently at each minute of short schedules."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import direct, generate


def observe(horizon, events):
    minutes = {}
    for t in range(horizon):
        people = sum(size for left, right, size in events if left <= t < right)
        minutes[people] = minutes.get(people, 0) + 1
    return tuple(sorted(minutes.items()))


def check_inputs(seed, n, horizon):
    data = generate(seed, n, horizon)
    assert data == generate(seed, n, horizon)
    assert type(data) is tuple and len(data) == 2
    end, events = data
    assert type(end) is int and end == horizon
    assert type(events) is tuple and len(events) == n
    for i, event in enumerate(events):
        assert type(event) is tuple and len(event) == 3
        assert all(type(field) is int for field in event)
        a, b, count = event
        assert 0 <= a <= b <= horizon and 0 < count <= 55
        assert not horizon or a < b
        assert b - a <= 32 and a % 1440 < 960 and a % 30 <= 25
        cohort = i % 3
        if cohort == 0:
            assert min(a + 2, horizon) <= b <= min(a + 6, horizon)
        else:
            assert a == events[i - cohort][0]
            # Find the first gate on this line reachable after the walk.
            ready = a + 3
            offset = 12 if cohort == 1 else 23
            assert b == min(horizon, ready + (offset - ready) % 30)
        if cohort == 2:
            total = events[i - 2][2] + events[i - 1][2] + count
            slot = a % 1440 // 30
            if 2 <= slot < 6 or 20 <= slot < 24:
                assert 33 <= total <= 55
            else:
                assert 20 <= total <= 47
    return data


def hand_example():
    # At minute 10 the second coach adds 20 to 14 waiting passengers.
    # Its first transfer group misses minute 12 and five people stay
    # until minute 42. Minutes 0, 1, 42, 43 and 44 are empty.
    events = ((2, 5, 6), (2, 12, 8), (2, 23, 6),
              (10, 13, 7), (10, 42, 5), (10, 23, 8))
    answer = ((0, 5), (5, 19), (14, 5), (19, 10), (20, 3), (26, 1), (34, 2))
    assert direct(45, events) == answer == observe(45, events)
    assert direct(0, ((0, 0, 4),)) == ()
    assert direct(6, ()) == ((0, 6),)
    touching = ((5, 5, 8), (3, 6, 4), (0, 3, 4), (1, 4, -5))
    assert direct(6, touching) == ((-1, 3), (4, 3))


def small_cases():
    windows = (0, 1, 2, 5, 6, 7, 12, 13, 23, 24, 29, 30, 31, 42, 53, 60, 97, 147, 240)
    for i, horizon in enumerate(windows):
        for j in range(13):
            n = (i * 5 + j * 7) % 41
            seed = 83 * (j - 6) + i
            data = check_inputs(seed, n, horizon)
            actual = direct(*data)
            assert type(actual) is tuple
            assert actual == observe(*data), (seed, n, horizon)
            for pair in actual:
                assert type(pair) is tuple and len(pair) == 2
                assert type(pair[0]) is int and type(pair[1]) is int
                assert pair[0] >= 0 and pair[1] > 0
            assert sum(d for _, d in actual) == horizon
            assert sum(k * d for k, d in actual) == sum((b - a) * w for a, b, w in data[1])
    for horizon in (959, 960, 961, 1439, 1440, 1441):
        data = check_inputs(59, 17, horizon)
        assert direct(*data) == observe(*data)


def long_schedule():
    h = 10**15
    assert check_inputs(77, 0, h) == (h, ())
    _, events = check_inputs(77, 1537, h)
    assert events != generate(78, 1537, h)[1]
    assert any(a > h // 2 for a, _, _ in events)
    assert any(b - a > 23 for a, b, _ in events)
    assert len({size for _, _, size in events}) > 1


if __name__ == "__main__":
    hand_example()
    small_cases()
    long_schedule()
