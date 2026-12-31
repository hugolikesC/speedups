"""Verify the roster shortcut against literal updates and affine powers."""

import importlib.util
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from specialist import solve


def multiply(left, right):
    columns = tuple(zip(*right))
    return tuple(tuple(sum(a * b for a, b in zip(row, col)) for col in columns)
                 for row in left)


def apply(rows, vector):
    return tuple(sum(a * b for a, b in zip(row, vector)) for row in rows)


def power_state(state, plan, cycles):
    # Treat every update as an arbitrary affine map. The last coordinate
    # carries the constant one through products of the augmented matrices.
    identity = tuple(tuple(int(i == j) for j in range(9)) for i in range(9))
    power = identity
    for step in plan:
        power = multiply(step + (identity[-1],), power)
    vector = state + (1,)
    while cycles:
        if cycles & 1:
            vector = apply(power, vector)
        cycles >>= 1
        if cycles:
            power = multiply(power, power)
    assert vector[-1] == 1
    return vector[:-1]


def check_one(args, expected):
    initial, plan, ticks = args
    got = solve(*args)
    assert type(got) is tuple and len(got) == 8
    assert all(type(value) is int and value >= 0 for value in got)
    assert got == expected, (len(plan), ticks, got, expected)
    for i in (0, 1):
        assert sum(got[i:6:2]) == sum(initial[i:6:2])
    assert got[4] <= 24 and got[5] <= 15 and not (got[4] and got[5])
    assert got[6] % 15 == 0


def check(workload):
    signs, sizes = set(), set()
    trials = 0
    for seed in (None, -1, *range(64)):
        state, plan, _ = workload.generate(seed, 0)
        p = len(plan)
        sizes.add(p)
        vector = state
        for ticks in range(3 * p + 2):
            args = workload.generate(seed, ticks)
            assert args == (state, plan, ticks)
            literal = workload.direct(*args)
            assert literal == vector
            check_one(args, literal)
            if ticks == p:
                signs.add((literal[2] > state[2]) - (literal[2] < state[2]))
            vector = apply(plan[ticks % p], vector + (1,))
            trials += 1
    assert trials >= 100 and sizes == set(range(4, 10))
    assert signs == {-1, 0, 1}

    # Start at a distant roster boundary. Check every stopping phase
    # including the first basket and both ends of a complete roster.
    for seed in (None, -4, 7, 31, 1001):
        state, plan, _ = workload.generate(seed, 0)
        p = len(plan)
        cycles = 10**15 // p - 1
        vector = power_state(state, plan, cycles)
        for offset in range(p + 1):
            args = workload.generate(seed, cycles * p + offset)
            assert args[:2] == (state, plan)
            check_one(args, vector)
            if offset < p:
                vector = apply(plan[offset], vector + (1,))


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Supply the application workload.py")
    spec = importlib.util.spec_from_file_location("application", sys.argv[1])
    source = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(source)
    check(source)
    print("OK")
