"""Check short runs literally and long runs by composition of the linear step."""

from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from specialist import advance


def load_workload(path):
    spec = spec_from_file_location("assigned_backdrop", path)
    if spec is None or spec.loader is None:
        raise ValueError("expected a Python workload file")
    workload = module_from_spec(spec)
    spec.loader.exec_module(workload)
    assert workload.NAMES == (
        "speed", "ramp", "old_clouds", "clouds", "old_hills", "hills", "old_trees", "trees",
    )
    return workload


def states(workload):
    limit = 1_000_000
    yield (0,) * 8
    yield (0, 0, 9, -7, 5, 2, 10, 4)
    yield (17, -1, 3, 5, -9, -2, 1, 6)
    yield (-7, 2, -9, 12, 14, 18, -5, -17)
    yield (-limit, 0, 0, limit, 0, -limit, 91, 33)
    yield (limit, -limit) * 4
    yield (-limit, limit) * 4
    yield (limit,) * 8
    yield (-limit,) * 8
    for seed in range(-10, 11):
        yield workload.generate(seed)
    rng = Random(5603)
    for _ in range(32):
        yield tuple(rng.randint(-limit, limit) for _ in range(8))


def checked(state, ticks):
    answer = advance(state, ticks)
    assert type(answer) is tuple and len(answer) == 8
    assert all(type(v) is int for v in answer)
    return answer


def short_runs(workload, samples):
    durations = (*range(19), 31, 32, 33, 63, 64, 65, 97)
    for state in samples:
        assert all(abs(x) <= 1_000_000 for x in state)
        for t in durations:
            assert checked(state, t) == workload.direct(state, t), (state, t)
    return len(samples) * len(durations)


def apply(columns, vector):
    return tuple(sum(a * v for a, v in zip(row, vector)) for row in zip(*columns))


def compose(outer, inner):
    return tuple(apply(outer, column) for column in inner)


def power(step, identity, ticks):
    result = identity
    while ticks:
        if ticks & 1:
            result = compose(step, result)
        ticks >>= 1
        if ticks:
            step = compose(step, step)
    return result


def long_runs(workload, samples):
    # The given update is linear and fixes zero. One literal tick on each
    # basis vector gives its columns without using the specialist formula.
    zero = (0,) * 8
    assert workload.direct(zero, 1) == zero
    basis = tuple(tuple(int(i == j) for i in range(8)) for j in range(8))
    step = tuple(workload.direct(e, 1) for e in basis)
    horizon = 10**15
    a = horizon // 3
    b = horizon - a
    first = power(step, basis, a)
    second = power(step, basis, b)
    whole = power(step, basis, horizon)
    assert compose(second, first) == compose(first, second) == whole
    for state in basis + samples:
        expected = apply(whole, state)
        assert checked(state, horizon) == expected
        assert apply(second, checked(state, a)) == expected
        assert apply(first, checked(state, b)) == expected
        assert apply(step, checked(state, horizon - 1)) == expected


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Supply one path to workload.py")
    assignment = load_workload(Path(sys.argv[1]))
    inputs = tuple(states(assignment))
    count = short_runs(assignment, inputs)
    long_runs(assignment, inputs)
    print(f"Passed {count} literal comparisons and independent 10**15 tick compositions.")
