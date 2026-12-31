"""Compare literal frames and an independently composed linear map."""

from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from specialist import advance


def apply(columns, state):
    return tuple(
        sum(a * b for a, b in zip(row, state))
        for row in zip(*columns)
    )


def compose(after, before):
    return tuple(apply(after, column) for column in before)


def power(step, identity, ticks):
    # Left-to-right binary powering. No difference formulas are needed.
    result = identity
    for bit in bin(ticks)[2:]:
        result = compose(result, result)
        if bit == "1":
            result = compose(step, result)
    return result


def check(state, ticks, expected):
    actual = advance(state, ticks)
    assert type(actual) is tuple and all(type(v) is int for v in actual)
    assert actual == expected, (state, ticks, actual, expected)


def main(path):
    spec = spec_from_file_location("camera_workload", path)
    workload = module_from_spec(spec)
    spec.loader.exec_module(workload)
    assert workload.NAMES == ("x", "dx", "ax", "jx", "y", "dy", "ay", "jy")

    identity = tuple(tuple(int(i == j) for i in range(8)) for j in range(8))
    zero = (0,) * 8
    edge = 1_000_000
    states = [
        zero, (edge,) * 8, (-edge,) * 8, (edge, -edge) * 4,
        (0, 0, 0, -edge, 0, 0, 0, edge), *identity,
    ]
    rng = Random(56271)
    states.extend(tuple(rng.randint(-edge, edge) for _ in range(8)) for _ in range(16))
    states.extend(workload.generate(seed) for seed in range(8))
    ticks = (*range(12), 15, 16, 17, 31, 32, 33, 47, 48, 49, 79)
    for state in states:
        assert len(state) == 8 and all(abs(v) <= edge for v in state)
        for n in ticks:
            check(state, n, workload.direct(state, n))

    # Recover the one-frame map from its action on each basis vector.
    assert workload.direct(zero, 1) == zero
    step = tuple(workload.direct(unit, 1) for unit in identity)
    horizon = 10**15
    full = power(step, identity, horizon)
    split = horizon // 3
    first = power(step, identity, split)
    last = power(step, identity, horizon - split)
    assert full == compose(last, first)
    for state in states:
        check(state, horizon, apply(full, state))
        check(state, split, apply(first, state))
        check(state, horizon - split, apply(last, state))
    print(f"Passed {len(states) * len(ticks)} literal and {3 * len(states)} composed cases.")


if __name__ == "__main__":
    main(*sys.argv[1:])
