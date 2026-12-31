"""Check short runs literally and long runs by affine map composition."""

from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from specialist import advance


HORIZON = 10**15


def load_workload(path):
    spec = spec_from_file_location("postcard_workload", path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    assert module.NAMES == (
        "stock", "due_today", "due_next", "lots", "growth", "cards", "waste",
    )
    return module


def one_step(workload):
    # Read the affine map from one-step responses, including its translation.
    d = len(workload.NAMES)
    offset = workload.direct((0,) * d, 1)
    columns = []
    for i in range(d):
        unit = tuple(int(i == j) for j in range(d))
        response = workload.direct(unit, 1)
        columns.append(tuple(x - b for x, b in zip(response, offset)))
    rows = tuple(tuple(col[i] for col in columns) + (offset[i],) for i in range(d))
    return rows + ((0,) * d + (1,),)


def apply(matrix, vector):
    return tuple(sum(a * b for a, b in zip(row, vector)) for row in matrix)


def powers_of_two(workload):
    powers = [one_step(workload)]
    for _ in range(1, HORIZON.bit_length()):
        matrix = powers[-1]
        # Apply the matrix to each of its own columns, then return to rows.
        columns = [apply(matrix, column) for column in zip(*matrix)]
        powers.append(tuple(zip(*columns)))
    return powers


def by_composition(powers, state, ticks):
    vector = state + (1,)
    for bit, matrix in enumerate(powers):
        if ticks & (1 << bit):
            vector = apply(matrix, vector)
    assert vector[-1] == 1
    return vector[:-1]


def same(state, ticks, expected):
    actual = advance(state, ticks)
    assert type(actual) is tuple and len(actual) == 7
    assert all(type(v) is int for v in actual)
    assert actual == expected, (state, ticks, expected, actual)
    assert sum(state[:3]) == sum(actual[:3])
    return actual


def samples(workload):
    bound = 1_000_000
    yield (0,) * 7
    for i in range(7):
        yield tuple(int(i == j) for j in range(7))
    yield (bound,) * 7
    yield (-bound,) * 7
    yield (0, 97, -101, 0, 0, 0, 0)
    yield (5, 0, -1, 3, -2, -100, 9)
    yield (-bound, bound, -bound, bound, -bound, bound, -bound)
    for seed in range(10):
        yield workload.generate(seed)
    rng = Random(847)
    for _ in range(16):
        yield tuple(rng.randint(-bound, bound) for _ in range(7))


def main(path):
    workload = load_workload(path)
    states = tuple(samples(workload))
    short = (0, 1, 2, 3, 4, 5, 6, 7, 12, 13, 30, 31, 62, 63)
    for state in states:
        for ticks in short:
            same(state, ticks, workload.direct(state, ticks))

    powers = powers_of_two(workload)
    for state in states:
        for ticks in (HORIZON - 1, HORIZON):
            same(state, ticks, by_composition(powers, state, ticks))

        # Crossing the initial queue boundary and a long uneven split must
        # give the same terminal ledger as one uninterrupted calculation.
        final = advance(state, HORIZON)
        for prefix in (1, 2, HORIZON // 3, HORIZON - 1):
            middle = advance(state, prefix)
            assert by_composition(powers, middle, HORIZON - prefix) == final

    print(len(states) * len(short), "direct comparisons and",
          len(states), "long-horizon composition checks with four splits each")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Supply the assigned workload.py path")
    main(sys.argv[1])
