"""Cross-check the assembly counters by literal rows and exact powers."""

from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import direct, generate


def generic(state, schedule, ticks):
    assert 0 <= ticks <= 64
    phase = 0
    for _ in range(ticks):
        step = schedule[phase]
        state = tuple(row[-1] + sum(a * x for a, x in zip(row[:-1], state))
                      for row in step)
        phase += 1
        if phase == len(schedule):
            phase = 0
    return state


def trial(seed, ticks):
    args = generate(seed, ticks)
    assert type(args) is tuple and args == generate(seed, ticks)
    state, schedule, count = args
    assert type(count) is int and count == ticks
    assert type(state) is tuple and len(state) == 6
    assert type(schedule) is tuple and 3 <= len(schedule) <= 7
    assert all(type(x) is int and abs(x) <= 1000000 for x in state)
    for step in schedule:
        assert type(step) is tuple and len(step) == len(state)
        for row in step:
            assert type(row) is tuple and len(row) == len(state) + 1
            assert all(type(x) is int and abs(x) <= 1000000 for x in row)
    assert generate(seed, 10**15)[:2] == (state, schedule)
    result = direct(*args)
    assert type(result) is tuple and all(type(x) is int for x in result)
    assert result == generic(*args), (seed, ticks, result)
    return len(schedule)


def multiply(left, right):
    columns = tuple(zip(*right))
    result = tuple(tuple(sum(a * b for a, b in zip(row, col)) for col in columns)
                   for row in left)
    assert all(x.bit_length() <= 65 for row in result for x in row)
    return result


def check_long(seed):
    state, schedule, ticks = generate(seed, 10**15)
    q, r = divmod(ticks, len(schedule))
    one = generic(state, schedule, len(schedule))
    assert one[:3] == state[:3]
    tail = generic(state, schedule, r)
    expected = tuple(x + q * (end - start) for x, end, start in zip(tail, one, state))

    steps = tuple(step + ((0,) * len(state) + (1,),) for step in schedule)
    power = steps[0]
    for step in steps[1:]:
        power = multiply(step, power)
    vector = tuple((x,) for x in state + (1,))
    while q:
        if q & 1:
            vector = multiply(power, vector)
        q >>= 1
        if q:
            power = multiply(power, power)
    for step in steps[:r]:
        vector = multiply(step, vector)
    assert tuple(row[0] for row in vector) == expected + (1,)


def check():
    # The first assembly uses 7 short pairs and 5 long pairs, adding
    # 7000 mm and 82 screws. Packing takes the previous 9 pairs.
    manual = (
        (7, 5, 9, 17300, 202, 20),
        (8, 2, 12, 24300, 284, 29),
        (3, 6, 10, 29700, 348, 41),
        (7, 5, 9, 35400, 414, 51),
        (8, 2, 12, 42400, 496, 60),
    )
    for ticks, expected in enumerate(manual):
        args = generate(0, ticks)
        assert direct(*args) == generic(*args) == expected

    rng = Random(827291)
    lengths = set()
    for _ in range(240):
        lengths.add(trial(rng.randrange(-10**20, 10**20), rng.randrange(65)))
    assert lengths == set(range(3, 8))

    for seed in range(5):
        state, schedule, _ = generate(seed, 0)
        rotated = schedule[1:] + schedule[:1]
        assert direct(state, schedule, 1) != direct(state, rotated, 1)
        for ticks in range(2 * len(schedule) + 1):
            trial(seed, ticks)
        check_long(seed)
    print("Manual ledger, 240 random trials, all phases and five long transfers passed")


if __name__ == "__main__":
    check()
