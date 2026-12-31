"""Compare literal sewing steps with generic simultaneous updates."""

from itertools import cycle
from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import direct, generate


def generic(state, schedule, ticks):
    assert 0 <= ticks <= 64
    for _, step in zip(range(ticks), cycle(schedule)):
        state = tuple(row[-1] + sum(a * b for a, b in zip(row[:-1], state))
                      for row in step)
    return state


def rectangle(state):
    assert type(state) is tuple and len(state) == 5
    assert all(type(x) is int and x > 0 for x in state)
    width, height, light, dark, joints = state
    assert light + dark == width * height
    assert joints == (width - 1) * height + (height - 1) * width


def sample(seed, ticks):
    inputs = generate(seed, ticks)
    assert type(inputs) is tuple and len(inputs) == 3 and inputs == generate(seed, ticks)
    state, schedule, count = inputs
    assert type(count) is int and count == ticks
    rectangle(state)
    assert max(state) <= 1000000
    assert type(schedule) is tuple and len(schedule) == 4
    for step in schedule:
        assert type(step) is tuple and len(step) == 5
        for row in step:
            assert type(row) is tuple and len(row) == 6
            assert all(type(x) is int and abs(x) <= 1000000 for x in row)
    assert generate(seed, 10**15) == (state, schedule, 10**15)
    result = direct(*inputs)
    assert result == generic(*inputs)
    assert inputs == generate(seed, ticks)
    rectangle(result)


def compose(left, right):
    columns = tuple(zip(*right))
    matrix = tuple(tuple(sum(a * b for a, b in zip(row, column))
                         for column in columns) for row in left)
    assert max(abs(v).bit_length() for row in matrix for v in row) <= 102
    return matrix


def large(seed):
    state, schedule, ticks = generate(seed, 10**15)
    identity = tuple(tuple(int(i == j) for j in range(6)) for i in range(6))
    power = identity
    for step in schedule:
        power = compose(step + (identity[-1],), power)
    periods, remainder = divmod(ticks, len(schedule))
    assert remainder == 0
    result = identity
    while periods:
        if periods & 1:
            result = compose(power, result)
        periods //= 2
        if periods:
            power = compose(power, power)
    image = tuple(sum(a * b for a, b in zip(row, state + (1,))) for row in result)
    assert image[-1] == 1
    rectangle(image[:-1])
    assert image[:2] == (state[0] + ticks // 2, state[1] + ticks // 2)


def check():
    # A three-by-two centre receives strips of lengths 3, 3, 4, 4 and 5.
    expected = ((3, 2, 3, 3, 7), (3, 3, 6, 3, 12), (4, 3, 9, 3, 17),
                (4, 4, 9, 7, 24), (5, 4, 9, 11, 31), (5, 5, 14, 11, 40))
    for ticks, answer in enumerate(expected):
        inputs = generate(0, ticks)
        assert generic(*inputs) == direct(*inputs) == answer

    for seed in (0, 128, 256, 384):
        large(seed)
        for ticks in range(10):
            sample(seed, ticks)
    rng = Random(2055)
    for _ in range(256):
        sample(rng.randint(-(2**70), 2**70), rng.randrange(65))


if __name__ == "__main__":
    check()
