"""Check closed answers by homogeneous matrix powers and short literal runs."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


def validate_vector(v, length, bounded=True):
    assert type(v) is tuple and len(v) == length
    assert all(type(x) is int for x in v)
    if bounded:
        assert all(abs(x) <= 1000000 for x in v)


def dot(a, b):
    total = 0
    for x, y in zip(a, b):
        product = x * y
        assert product.bit_length() <= 4096
        total += product
        assert total.bit_length() <= 4096
    return total


def compose(left, right):
    columns = tuple(zip(*right))
    return tuple(tuple(dot(row, column) for column in columns) for row in left)


def prefixes(schedule, d):
    identity = tuple(tuple(int(i == j) for j in range(d + 1)) for i in range(d + 1))
    maps = (identity,)
    for step in schedule:
        matrix = step + (identity[-1],)
        maps += (compose(matrix, maps[-1]),)
    return maps


def advance(state, maps, ticks):
    periods, rest = divmod(ticks, len(maps) - 1)
    power = maps[-1]
    v = state + (1,)
    while periods:
        if periods & 1:
            v = tuple(dot(row, v) for row in power)
        periods >>= 1
        if periods:
            power = compose(power, power)
    result = tuple(dot(row, v) for row in maps[rest])
    assert result[-1] == 1
    return result[:-1]


def check():
    suite = cases()
    assert type(suite) is tuple and len(suite) == 8
    assert suite == cases()
    assert len({item[0] for item in suite}) == 8
    for item in suite:
        assert type(item) is tuple and len(item) == 5
        label, state, schedule, ticks, expected = item
        assert type(label) is str and label.isascii() and label.isalpha() and label.islower()
        assert 1 <= len(label) <= 40
        assert type(ticks) is int and 0 <= ticks <= 10**15
        d = len(state)
        assert 1 <= d <= 16
        validate_vector(state, d)
        validate_vector(expected, d, False)
        assert type(schedule) is tuple and 1 <= len(schedule) <= 16
        for step in schedule:
            assert type(step) is tuple and len(step) == d
            for row in step:
                validate_vector(row, d + 1)
        maps = prefixes(schedule, d)
        position = state
        for i in range(2 * len(schedule) + 4):
            assert advance(state, maps, i) == position, (label, i)
            step = schedule[i % len(schedule)]
            position = tuple(row[d] + sum(row[j] * position[j] for j in range(d))
                             for row in step)
        answer = advance(state, maps, ticks)
        assert answer == expected, (label, answer, expected)

    assert sum(t == 10**15 for _, _, _, t, _ in suite) >= 3
    assert sum(t <= 5 for _, _, _, t, _ in suite) >= 2
    assert any(t % len(schedule) for _, _, schedule, t, _ in suite)
    low, high = -(2**63), 2**63 - 1
    long_answers = tuple(v for _, _, _, t, v in suite if t >= 10**14)
    in_range = tuple(v for v in long_answers if all(low <= x <= high for x in v))
    assert len(long_answers) - len(in_range) >= 2
    assert sum(low in v or high in v for v in in_range) >= 2


if __name__ == "__main__":
    check()
