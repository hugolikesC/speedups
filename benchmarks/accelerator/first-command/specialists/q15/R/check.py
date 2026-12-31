"""Exact comparisons for the weekly terminal schedule."""

import importlib.util
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from specialist import solve


def load_workload(path):
    spec = importlib.util.spec_from_file_location("freight", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def apply(rows, vector):
    return tuple(sum(a * x for a, x in zip(row, vector)) for row in rows)


def multiply(left, right):
    columns = tuple(zip(*right))
    return tuple(apply(columns, row) for row in left)


def matrix_weeks(state, schedule, count):
    # Generic homogeneous matrix composition, independent of dispatch rules.
    identity = tuple(tuple(int(i == j) for i in range(7)) for j in range(7))
    power = identity
    for day in schedule:
        power = multiply(day + (identity[-1],), power)
    v = state + (1,)
    while count:
        if count & 1:
            v = apply(power, v)
        count >>= 1
        if count:
            power = multiply(power, power)
    assert v[-1] == 1
    return v[:-1]


def verify(args, expected):
    state, schedule, ticks = args
    got = solve(*args)
    assert type(got) is tuple and len(got) == 6 and all(type(x) is int for x in got)
    assert got == expected, (ticks, expected, got)
    weeks, tail = divmod(ticks, 7)
    receipts = tuple(day[3][6] + day[4][6] for day in schedule)
    assert sum(got[:4]) - sum(state[:4]) == weeks * sum(receipts) + sum(receipts[:tail])
    assert all(new >= old for new, old in zip(got[3:], state[3:]))


def main(path):
    app = load_workload(path)
    seeds = (0, 1, 2, 3, 127, 1023, 7836159, 2**24 - 1)
    for seed in seeds:
        for ticks in range(36):
            args = app.generate(seed, ticks)
            verify(args, app.direct(*args))

    # Reserve space for every possible partial week below the large horizon.
    weeks = 10**15 // 7 - 1
    for seed in (0, 33797, 2**24 - 1):
        state, schedule, _ = app.generate(seed, 7 * weeks)
        want = matrix_weeks(state, schedule, weeks)
        for tail, day in enumerate(schedule):
            args = app.generate(seed, 7 * weeks + tail)
            verify(args, want)
            want = apply(day, want + (1,))

    print("Direct comparisons, matrix checks and pallet balances passed.")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Pass workload.py as the only argument.")
    main(sys.argv[1])
