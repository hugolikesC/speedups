"""Check small rasters by inspecting each column independently."""

from itertools import groupby
from os.path import abspath, dirname
import sys

sys.path.insert(0, dirname(abspath(__file__)))
from workload import direct, generate


def schema(data, n, width):
    assert type(data) is tuple and len(data) == 2
    horizon, events = data
    assert type(horizon) is int and horizon == width
    assert type(events) is tuple and len(events) == n
    for i, row in enumerate(events):
        assert type(row) is tuple and len(row) == 3
        assert all(type(v) is int for v in row)
        a, b, value = row
        assert 0 <= a <= b <= width and 0 < abs(value) <= 18000
        if value < 0:
            assert i > 0
            left, right, base = events[i - 1]
            assert left <= a <= b <= right and 0 < -value < base


def verify(width, events):
    assert 0 <= width <= 128
    samples = [sum(v for a, b, v in events if a <= x < b) for x in range(width)]
    expected = tuple((v, sum(1 for _ in group)) for v, group in groupby(sorted(samples)))
    result = direct(width, events)
    assert type(result) is tuple and result == expected
    for row in result:
        assert type(row) is tuple and len(row) == 2
        assert type(row[0]) is type(row[1]) is int and row[1] > 0
    assert sum(duration for _, duration in result) == width
    assert sum(load * duration for load, duration in result) == sum(
        (b - a) * v for a, b, v in events)
    return result


def hand_check():
    # From left to right the loads are 0, 600, 600, 950, 770, 770,
    # 950, 500, 500 and 0. The final empty strip is invisible.
    events = ((1, 7, 600), (4, 6, -180), (3, 9, 350), (7, 9, 150), (9, 9, 250))
    assert verify(10, events) == ((0, 2), (500, 2), (600, 2), (770, 2), (950, 2))
    assert verify(7, ((0, 5, -3), (2, 7, 3))) == ((-3, 2), (0, 3), (3, 2))
    assert verify(4, ((1, 4, 8), (1, 4, 8), (1, 4, -16))) == ((0, 4),)


def check():
    hand_check()
    count = 0
    for seed in (-173, -5, 0, 1, 19, 2**70 + 27):
        for n in (0, 1, 2, 4, 9, 23, 64):
            for width in (0, 1, 2, 5, 12, 33, 77, 128):
                data = generate(seed, n, width)
                schema(data, n, width)
                assert data == generate(seed, n, width)
                result = verify(*data)
                assert all(ink >= 0 for ink, _ in result)
                count += 1
    assert count == 336

    width = 10**15
    large = generate(247, 803, width)
    schema(large, 803, width)
    assert large == generate(247, 803, width)
    assert large != generate(248, 803, width)
    events = large[1]
    colors = [(a, b) for a, b, load in events if load > 0]
    assert 0 < len(colors) < len(events)
    assert len(set(colors)) < len(colors)
    assert len({load for _, _, load in events}) > 10
    assert all(0 < a < b < width for a, b in colors)
    print("All checks passed")


if __name__ == "__main__":
    check()
