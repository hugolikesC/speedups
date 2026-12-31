"""Compare with the supplied loop, literal rows and independent matrix powers."""

from importlib import util
from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from specialist import advance


def load_workload(path):
    spec = util.spec_from_file_location("cue_workload", path)
    module = util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def literal(state, schedule, ticks):
    for i in range(ticks):
        old = state
        state = tuple(row[-1] + sum(row[j] * old[j] for j in range(len(old)))
                      for row in schedule[i % len(schedule)])
    return state


def multiply(left, right):
    columns = tuple(zip(*right))
    return tuple(tuple(sum(a * b for a, b in zip(row, col)) for col in columns)
                 for row in left)


def powers(state, schedule, ticks):
    # Homogeneous coordinates preserve the constant offsets.
    n = len(state) + 1
    identity = tuple(tuple(int(i == j) for j in range(n)) for i in range(n))
    steps = tuple(step + (identity[-1],) for step in schedule)
    block = identity
    for step in steps:
        block = multiply(step, block)
    count, tail = divmod(ticks, len(steps))
    result = identity
    while count:
        if count & 1:
            result = multiply(block, result)
        count >>= 1
        if count:
            block = multiply(block, block)
    for step in steps[:tail]:
        result = multiply(step, result)
    vector = tuple((x,) for x in state + (1,))
    final = multiply(result, vector)
    assert final[-1] == (1,)
    return tuple(row[0] for row in final[:-1])


def check_answer(state, schedule, ticks, expected):
    got = advance(state, schedule, ticks)
    assert type(got) is tuple and all(type(x) is int for x in got)
    assert got == expected, (state, schedule, ticks, expected, got)


def main(path):
    workload = load_workload(path)
    rng = Random(81713)
    periods = set()
    small = large = 0
    signed = (-1000000, 999999, 17, -1000000, -529)
    for seed in (*range(-6, 6), -(10**40), 10**40 + 83):
        initial, schedule, _ = workload.generate(seed, 0)
        p = len(schedule)
        assert sum(step[1][-1] for step in schedule) == 0
        assert sum(step[3][-1] for step in schedule) == 0
        for whole in (0, 1, 3):
            for tail in range(p):
                ticks = whole * p + tail
                assert workload.generate(seed, ticks) == (initial, schedule, ticks)
                other = tuple(rng.randint(-1000000, 1000000) for _ in initial)
                for state in (initial, (0,) * 5, signed, other):
                    expected = workload.direct(state, schedule, ticks)
                    assert expected == literal(state, schedule, ticks)
                    check_answer(state, schedule, ticks, expected)
                    small += 1

        if p not in periods:
            periods.add(p)
            for state, ticks in ((initial, 10**15), (signed, 10**15),
                                 ((-5, -91, -800, 77, -1000000), 10**15 - 1)):
                check_answer(state, schedule, ticks, powers(state, schedule, ticks))
                large += 1
    assert periods == set(range(5, 11))
    assert small >= 220 and large == 18
    print(small, "small trials and", large, "matrix power checks passed.")


if __name__ == "__main__":
    main(sys.argv[1])
