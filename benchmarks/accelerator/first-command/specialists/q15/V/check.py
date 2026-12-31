"""Check literal batches and an independent matrix formulation."""

from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from specialist import solve


def product(a, b):
    columns = tuple(zip(*b))
    return tuple(tuple(sum(x*y for x, y in zip(row, col)) for col in columns)
                 for row in a)


def apply(a, v):
    return tuple(sum(x*y for x, y in zip(row, v)) for row in a)


def matrix_control(state, schedule, ticks):
    size = len(state) + 1
    identity = tuple(tuple(int(i == j) for j in range(size)) for i in range(size))
    transforms = tuple(step + (identity[-1],) for step in schedule)
    cycle = identity
    for step in transforms:
        cycle = product(step, cycle)
    rounds, tail = divmod(ticks, len(schedule))
    v = state + (1,)
    while rounds:
        if rounds & 1:
            v = apply(cycle, v)
        rounds >>= 1
        if rounds:
            cycle = product(cycle, cycle)
    for step in transforms[:tail]:
        v = apply(step, v)
    assert v[-1] == 1
    return v[:-1]


def compare(job, expected):
    got = solve(*job)
    assert type(got) is tuple and len(got) == 5
    assert all(type(x) is int and x >= 0 for x in got)
    assert got == expected, (job[2], got, expected)


def main(path):
    spec = spec_from_file_location("assigned_workload", path)
    source = module_from_spec(spec)
    spec.loader.exec_module(source)

    deviations = set()
    for seed in range(-32, 32):
        for ticks in (0, 1, 2, 3, 4, 5, 6, 7, 9, 10, 11, 27, 58, 103):
            job = source.generate(seed, ticks)
            state, schedule, _ = job
            deviations.add(state[2] - schedule[4][2][-1])
            compare(job, source.direct(*job))
    assert {-5, 0, 5} <= deviations

    for seed in (-9, 0, 137, 10**18):
        for tail in range(5):
            job = source.generate(seed, 10**15 - tail)
            compare(job, matrix_control(*job))

    # Move a single blank from stock into opening sales. Immediately after
    # the change all current stock is identical, with one more settled sale
    # and one less discarded blank. This holds at every later phase.
    initial, schedule, _ = source.generate(29, 0)
    left, spare, issued, settled, waste = initial
    shift = 1 if issued < schedule[4][2][-1] + 5 else -1
    adjusted = (left-shift, spare, issued+shift, settled, waste)
    for ticks in (2, 4, 5, 6, 11, 10**15-3):
        a, b, c, d, e = solve(initial, schedule, ticks)
        compare((adjusted, schedule, ticks), (a, b, c, d+shift, e-shift))


if __name__ == "__main__":
    main(sys.argv[1])
