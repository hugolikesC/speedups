"""Verify the formula against literal updates and independent affine powers."""

import importlib.util
from pathlib import Path
from random import Random
import sys


sys.path.insert(0, str(Path(__file__).resolve().parent))
from specialist import advance


LIMIT = 10**15
NAMES = ("benches", "staged", "stored", "carton_months", "charges_cents")
ZERO = (0,) * len(NAMES)
PROBES = (ZERO,) + tuple(
    tuple(int(i == j) for j in range(len(NAMES))) for i in range(len(NAMES))
)


def load_workload(path):
    spec = importlib.util.spec_from_file_location("archive_workload", path)
    assert spec is not None and spec.loader is not None
    workload = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(workload)
    assert workload.NAMES == NAMES
    return workload


def homogeneous(images):
    """Convert the images of zero and unit inputs to a homogeneous matrix."""
    offset, *axes = images
    rows = tuple(tuple(axis[j] - b for axis in axes) + (b,)
                 for j, b in enumerate(offset))
    return rows + (ZERO + (1,),)


def compose(after, before):
    columns = tuple(zip(*before))
    return tuple(tuple(sum(a * b for a, b in zip(row, col)) for col in columns)
                 for row in after)


def power(matrix, n):
    size = len(matrix)
    result = tuple(tuple(int(i == j) for j in range(size)) for i in range(size))
    while n:
        if n & 1:
            result = compose(matrix, result)
        n >>= 1
        if n:
            matrix = compose(matrix, matrix)
    return result


def projected(matrix, state):
    column = state + (1,)
    return tuple(sum(a * b for a, b in zip(row, column)) for row in matrix[:-1])


def checked(state, n):
    assert 0 <= n <= LIMIT and all(abs(x) <= 1_000_000 for x in state)
    got = advance(state, n)
    assert type(got) is tuple and len(got) == len(NAMES)
    assert all(type(x) is int for x in got)
    return got


def main(path):
    workload = load_workload(path)
    example = (1, 5, 7, 11, 13)
    assert checked(example, 1) == (2, 48, 12, 23, 3709)
    assert checked(example, 2) == (3, 72, 60, 83, 9589)
    rng = Random(5609)
    states = list(PROBES) + [
        example, (-1, 25, -25, 6, -1), (0, 73, 0, -18, 3),
        (1_000_000, -1_000_000, 1_000_000, -1_000_000, 1_000_000),
        (-1_000_000, 1_000_000, -1_000_000, 1_000_000, -1_000_000),
    ]
    states.extend(workload.generate(seed) for seed in range(8))
    states.extend(tuple(rng.randint(-1_000_000, 1_000_000) for _ in NAMES)
                  for _ in range(12))
    small = (*range(13), 17, 23, 24, 25, 47, 48, 49, 63, 64, 65, 127)
    for state in states:
        for n in small:
            assert checked(state, n) == workload.direct(state, n), (state, n)

    # Only a single literal month supplies the matrix for all large checks.
    step = homogeneous([workload.direct(point, 1) for point in PROBES])
    whole = power(step, LIMIT)
    for n in (0, 1, 2, 23, LIMIT // 3 + 1, LIMIT // 2, LIMIT - 1):
        left = homogeneous([checked(point, n) for point in PROBES])
        right = homogeneous([checked(point, LIMIT - n) for point in PROBES])
        assert compose(right, left) == whole, n
    for n in (LIMIT - 2, LIMIT - 1, LIMIT):
        exact = whole if n == LIMIT else power(step, n)
        for state in states:
            assert checked(state, n) == projected(exact, state), (state, n)
    print(len(states) * len(small), "literal cases, seven splits and",
          3 * len(states), "large projections verified")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Provide the assigned workload.py path")
    main(sys.argv[1])
