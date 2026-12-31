"""Check the wheel shortcut against small walks and composed one-step maps."""

from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from specialist import advance


def apply(columns, state):
    return tuple(sum(a * b for a, b in zip(row, state)) for row in zip(*columns))


def compose(after, before):
    return tuple(apply(after, column) for column in before)


def power(columns, ticks, identity):
    result = identity
    while ticks:
        if ticks & 1:
            result = compose(columns, result)
        ticks //= 2
        if ticks:
            columns = compose(columns, columns)
    return result


def compare(state, ticks, expected):
    actual = advance(state, ticks)
    assert type(actual) is tuple and all(type(x) is int for x in actual)
    assert actual == expected, (state, ticks, actual, expected)


def main(path):
    spec = spec_from_file_location("wheel_workload", path)
    workload = module_from_spec(spec)
    spec.loader.exec_module(workload)
    assert workload.NAMES == ("drive_count", "idler_count", "drive_step", "alternate",
                              "idler_step", "position_um", "error_um")
    zero = (0,) * 7
    basis = tuple(tuple(int(i == j) for i in range(7)) for j in range(7))
    states = [
        zero,
        (0, 0, 0, 0, 0, 42, -39),
        (5, -3, 13, -13, 0, 7, -1),
        (-1, 9, -17, -17, 10, 0, 0),
        (1_000_000, -1_000_000, -1_000_000, 1_000_000, 1_000_000, 1, -1),
        (1_000_000,) * 7,
        (-1_000_000,) * 7,
        *basis,
    ]
    rng = Random(567)
    states.extend(tuple(rng.randint(-1_000_000, 1_000_000) for _ in range(7))
                  for _ in range(12))
    states.extend(workload.generate(seed) for seed in range(8))
    horizons = (0, 1, 2, 3, 4, 5, 6, 7, 8, 15, 16, 17, 31, 32, 33, 64, 99)
    assert len(states) * len(horizons) >= 260
    for state in states:
        assert len(state) == 7 and all(abs(x) <= 1_000_000 for x in state)
        for ticks in horizons:
            compare(state, ticks, workload.direct(state, ticks))

    # The update is linear. Recover its columns from single literal steps.
    assert workload.direct(zero, 1) == zero
    step = tuple(workload.direct(column, 1) for column in basis)
    limit = 10**15
    odd = power(step, limit - 1, basis)
    full = compose(step, odd)
    cut = limit // 3
    prefix = power(step, cut, basis)
    suffix = power(step, limit - cut, basis)
    assert full == compose(suffix, prefix)
    for state in states:
        compare(state, cut, apply(prefix, state))
        compare(state, limit - 1, apply(odd, state))
        compare(state, limit, apply(full, state))
        assert apply(suffix, advance(state, cut)) == apply(full, state)
    print("Verified", len(states) * len(horizons), "small cases and",
          len(states), "long composition checks.")


if __name__ == "__main__":
    main(sys.argv[1])
