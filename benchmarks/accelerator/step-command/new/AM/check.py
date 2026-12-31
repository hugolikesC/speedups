"""Independent arithmetic and order checks for the ticket ledger."""

from pathlib import Path
from random import Random
import sys


sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import direct, generate


def checked_input(seed, ticks):
    args = generate(seed, ticks)
    assert type(args) is tuple and args == generate(seed, ticks)
    state, steps, duration = args
    assert type(duration) is int and duration == ticks
    assert type(state) is tuple and len(state) == 4
    assert type(steps) is tuple and len(steps) == 3
    assert all(type(x) is int and abs(x) <= 1000000 for x in state)
    for step in steps:
        assert type(step) is tuple and len(step) == len(state)
        for row in step:
            assert type(row) is tuple and len(row) == len(state) + 1
            assert all(type(x) is int and abs(x) <= 1000000 for x in row)
    morning, afternoon, evening = (step[3][0] for step in steps)
    assert afternoon == morning + 300 and evening == morning - 250
    assert (state, steps) == generate(seed, 0)[:2]
    return args


def literal(state, steps, ticks):
    assert 0 <= ticks <= 60
    phase = 0
    for _ in range(ticks):
        state = tuple(
            row[-1] + sum(row[i] * state[i] for i in range(len(state)))
            for row in steps[phase]
        )
        phase += 1
        if phase == len(steps):
            phase = 0
    return state


def hand_check():
    opening = (30, 40, 110, 145000)
    morning = ((0, 1, 0, 0, 12), (0, 0, 0, 0, 16),
               (1, 0, 1, 0, 10), (1200, 0, 0, 1, 12000))
    afternoon = ((0, 1, 0, 0, 6), (0, 0, 0, 0, 20),
                 (1, 0, 1, 0, 22), (1500, 0, 0, 1, 33000))
    evening = ((0, 1, 0, 0, 5), (0, 0, 0, 0, 40),
               (1, 0, 1, 0, 7), (950, 0, 0, 1, 6650))
    day = (morning, afternoon, evening)
    # The next four sessions admit 40, 74, 29 and 35 people.
    expected = (opening, (52, 16, 150, 193000), (22, 20, 224, 304000),
                (25, 40, 253, 331550), (52, 16, 288, 373550))
    for ticks, answer in enumerate(expected):
        assert literal(opening, day, ticks) == answer
        assert direct(opening, day, ticks) == answer


def compose(left, right):
    columns = tuple(zip(*right))
    result = tuple(
        tuple(sum(a * b for a, b in zip(row, col)) for col in columns)
        for row in left
    )
    assert all(x.bit_length() <= 4096 for row in result for x in row)
    return result


def check_large(seed):
    state, steps, ticks = checked_input(seed, 10**15)
    days, tail = divmod(ticks, len(steps))
    identity = tuple(tuple(int(i == j) for j in range(5)) for i in range(5))
    full = identity
    for step in steps:
        full = compose(step + (identity[-1],), full)
    result = identity
    remaining = days
    while remaining:
        if remaining & 1:
            result = compose(full, result)
        remaining //= 2
        if remaining:
            full = compose(full, full)
    for step in steps[:tail]:
        result = compose(step + (identity[-1],), result)
    final = tuple(sum(a * b for a, b in zip(row, state + (1,))) for row in result[:-1])

    # Both reservation slots are refreshed within a day. The same phase
    # on subsequent days therefore adds identical ticket and receipt totals.
    first = literal(state, steps, 3 + tail)
    second = literal(state, steps, 6 + tail)
    assert first[:2] == second[:2]
    assert final == tuple(a + (days - 1) * (b - a) for a, b in zip(first, second))


def check():
    hand_check()
    rng = Random(60007)
    for _ in range(240):
        args = checked_input(rng.randint(-10**9, 10**9), rng.randint(0, 60))
        answer = direct(*args)
        assert type(answer) is tuple and all(type(x) is int for x in answer)
        assert answer == literal(*args)
    for seed in (0, -13, 2**68 + 1):
        check_large(seed)
    print("Hand example, 240 short tests and three long horizon checks passed")


if __name__ == "__main__":
    check()
