"""Check short literal runs and independent compositions of the one-day map."""

import importlib.util
from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from specialist import advance

LIMIT = 10**15
ZERO = (0,) * 7
BASIS = tuple(tuple(int(i == j) for i in range(7)) for j in range(7))


def apply(columns, state):
    return tuple(sum(a * x for a, x in zip(row, state)) for row in zip(*columns))


def doubling_table(workload):
    # This fixed update is linear. One literal day on each basis vector gives
    # the columns. Compose each power with itself to double its duration.
    assert workload.direct(ZERO, 1) == ZERO
    columns = tuple(workload.direct(vector, 1) for vector in BASIS)
    powers = [columns]
    for _ in range(1, LIMIT.bit_length()):
        columns = tuple(apply(columns, v) for v in columns)
        powers.append(columns)
    return powers


def compose(powers, state, ticks):
    for columns in powers:
        if ticks & 1:
            state = apply(columns, state)
        ticks >>= 1
    assert ticks == 0
    return state


def verify(state, ticks, expected):
    actual = advance(state, ticks)
    assert type(actual) is tuple and all(type(x) is int for x in actual)
    assert actual == expected, (state, ticks, expected, actual)


def check(workload):
    rng = Random(7185)
    states = [ZERO, *BASIS, (10**6,) * 7, (-10**6,) * 7,
              (-3, 0, 10**6, -25, -1, 6, -7),
              (5, 17, 17, 204, 0, -11, 10**6)]
    states.extend(workload.generate(seed) for seed in range(12))
    states.extend(tuple(rng.randint(-10**6, 10**6) for _ in range(7))
                  for _ in range(16))
    small = (0, 1, 2, 3, 4, 5, 6, 7, 14, 15, 31, 32, 63, 64)
    for state in states:
        for ticks in small:
            verify(state, ticks, workload.direct(state, ticks))

    powers = doubling_table(workload)
    for state in states:
        for ticks in (LIMIT - 1, LIMIT):
            # Split the interval at an odd horizon to reverse the delivery phase.
            cut = LIMIT // 3
            mid = compose(powers, state, cut)
            expected = compose(powers, mid, ticks - cut)
            assert expected == compose(powers, state, ticks)
            verify(state, ticks, expected)
    print(f"Passed {len(small) * len(states)} short and {2 * len(states)} long checks.")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Supply the path to workload.py")
    spec = importlib.util.spec_from_file_location("stock_workload", sys.argv[1])
    workload = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(workload)
    check(workload)
