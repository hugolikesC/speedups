"""Validate the feed-line model, literal simulator and conservation of mass."""

from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import _schedule, direct, generate


def generic(state, schedule, ticks):
    assert 0 <= ticks <= 100
    for t in range(ticks):
        step = schedule[t % len(schedule)]
        result = []
        for row in step:
            grams = row[-1]
            for j in range(len(state)):
                grams += row[j] * state[j]
            result.append(grams)
        state = tuple(result)
    return state


def schema(state, schedule):
    assert type(state) is tuple and len(state) == 6
    assert all(type(x) is int and 0 < x <= 1_000_000 for x in state)
    assert type(schedule) is tuple and len(schedule) == 3
    # For each old field, write down the destination of one gram on each stroke.
    routes = ((1, 4, 2, 3, 4, 5), (1, 4, 3, 4, 4, 5), (1, 4, 2, 3, 5, 5))
    for step, destinations in zip(schedule, routes):
        assert type(step) is tuple and len(step) == len(state)
        for i, row in enumerate(step):
            assert type(row) is tuple and len(row) == len(state) + 1
            assert all(type(x) is int and 0 <= x <= 1_000_000 for x in row)
            assert (row[-1] > 0) == (i in (0, 2))
            assert row[:-1] == tuple(int(dest == i) for dest in destinations)
        assert all(sum(row[j] for row in step) == 1 for j in range(len(state)))


def example():
    start = (10, 9, 3, 6, 8, 50)
    schedule = _schedule((7, 8, 9), (1, 2, 3))
    schema(start, schedule)
    expected = (
        start,
        (7, 10, 4, 6, 17, 50),
        (8, 7, 2, 4, 33, 50),
        (9, 8, 5, 4, 7, 83),
        (7, 9, 6, 4, 15, 83),
        (8, 7, 2, 6, 28, 83),
        (9, 8, 5, 6, 7, 111),
    )
    for ticks, answer in enumerate(expected):
        assert generic(start, schedule, ticks) == answer
        assert direct(start, schedule, ticks) == answer
    assert generic(start, schedule[::-1], 3) != expected[3]
    # Every gram that was present at startup has reached the output by now.
    for i in range(6):
        perturbed = list(start)
        perturbed[i] += 1
        assert direct(tuple(perturbed), schedule, 6) == (9, 8, 5, 6, 7, 112)


def small(seed, ticks):
    generated = generate(seed, ticks)
    assert type(generated) is tuple and len(generated) == 3
    assert generated == generate(seed, ticks)
    state, schedule, count = generated
    assert type(count) is int and count == ticks
    schema(state, schedule)
    assert generate(seed, 0) == (state, schedule, 0)
    assert generate(seed, 10**15) == (state, schedule, 10**15)
    actual = direct(state, schedule, ticks)
    assert type(actual) is tuple and len(actual) == 6
    assert all(type(x) is int and x > 0 for x in actual)
    assert actual == generic(state, schedule, ticks)
    deliveries = tuple(step[0][-1] + step[2][-1] for step in schedule)
    complete, tail = divmod(ticks, 3)
    assert sum(actual) == sum(state) + complete * sum(deliveries) + sum(deliveries[:tail])


if __name__ == "__main__":
    example()
    for seed in (0, -1, 1, 2**120 + 3):
        for ticks in range(10):
            small(seed, ticks)
    rng = Random(1907)
    for _ in range(360):
        small(rng.randint(-1_000_000, 1_000_000), rng.randint(0, 100))
    print("Hand trace, routing, mass balance, 40 boundary and 360 random checks passed.")
