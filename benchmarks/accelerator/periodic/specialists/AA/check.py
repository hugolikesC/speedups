"""Cross-check the archive formula with literal updates and matrix powers."""

import importlib.util
import sys
from pathlib import Path
from random import Random

sys.path.insert(0, str(Path(__file__).resolve().parent))
from specialist import advance


def literal(state, schedule, ticks):
    assert ticks <= 140
    for day in range(ticks):
        rows = schedule[day % len(schedule)]
        state = tuple(row[-1] + sum(row[j] * state[j] for j in range(len(state)))
                      for row in rows)
    return state


def multiply(left, right):
    columns = tuple(zip(*right))
    return tuple(tuple(sum(x * y for x, y in zip(row, col)) for col in columns)
                 for row in left)


def by_matrix(state, schedule, ticks):
    # Independent homogeneous-coordinate calculation, including the tail.
    d = len(state) + 1
    identity = tuple(tuple(int(i == j) for j in range(d)) for i in range(d))
    steps = tuple(step + (identity[-1],) for step in schedule)
    cycle = identity
    for step in steps:
        cycle = multiply(step, cycle)
    count, tail = divmod(ticks, len(steps))
    result = identity
    while count:
        if count & 1:
            result = multiply(cycle, result)
        count >>= 1
        if count:
            cycle = multiply(cycle, cycle)
    for step in steps[:tail]:
        result = multiply(step, result)
    point = tuple((x,) for x in state + (1,))
    out = multiply(result, point)
    assert out[-1] == (1,)
    return tuple(row[0] for row in out[:-1])


def signed_schedule(schedule):
    # Keep shifts and copy days. Reverse selected per-feed rates, fixed
    # imports and the Sunday feed change independently.
    steps = []
    for i, step in enumerate(schedule):
        rows = []
        for j, row in enumerate(step):
            rate = -row[0] if j and i in (0, 3, 5) else row[0]
            bias = -row[-1] if not j or i in (1, 2, 4, 6) else row[-1]
            rows.append((rate,) + row[1:-1] + (bias,))
        steps.append(tuple(rows))
    return tuple(steps)


def compare(state, schedule, ticks, expected):
    result = advance(state, schedule, ticks)
    assert type(result) is tuple and all(type(v) is int for v in result)
    assert result == expected, (state, schedule, ticks, expected, result)


def run(workload):
    rng = Random(22103)
    for trial in range(24):
        seed = rng.randint(-(2**80), 2**80)
        weeks = trial if trial < 4 else rng.randrange(20)
        for tail in range(7):
            ticks = 7 * weeks + tail
            initial, schedule, _ = workload.generate(seed, ticks)
            changed = tuple(rng.randint(-1000000, 1000000) for _ in initial)
            for state, steps in ((initial, schedule), (changed, schedule),
                                 (changed, signed_schedule(schedule))):
                expected = literal(state, steps, ticks)
                assert expected == workload.direct(state, steps, ticks)
                compare(state, steps, ticks, expected)
                if trial == 2:
                    assert expected == by_matrix(state, steps, ticks)

    initial, schedule, _ = workload.generate(-47, 10**15)
    altered = (-1000000, 17, -1000000, 1000000, -91, -42, 1000000)
    signed = signed_schedule(schedule)
    for state, steps in ((initial, schedule), (altered, signed)):
        compare(state, steps, 10**15, by_matrix(state, steps, 10**15))
    final_week = (10**15 // 7 - 1) * 7
    for tail in range(7):
        ticks = final_week + tail
        compare(altered, signed, ticks, by_matrix(altered, signed, ticks))


if __name__ == "__main__":
    spec = importlib.util.spec_from_file_location("archive_application", sys.argv[1])
    workload = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(workload)
    run(workload)
