"""Compare short runs literally and long runs by independent linear composition."""

import importlib.util
from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from specialist import advance


def apply_columns(columns, state):
    return tuple(sum(value * weight for value, weight in zip(row, state))
                 for row in zip(*columns))


def composed(app, ticks):
    # The step is linear in all four inputs. Recover its columns from
    # literal unit steps, then square and compose the selected powers.
    identity = tuple(tuple(int(i == j) for j in range(4)) for i in range(4))
    assert app.direct((0, 0, 0, 0), 1) == (0, 0, 0, 0)
    power = tuple(app.direct(axis, 1) for axis in identity)
    result = identity
    while ticks:
        if ticks & 1:
            result = tuple(apply_columns(power, col) for col in result)
        ticks >>= 1
        if ticks:
            power = tuple(apply_columns(power, col) for col in power)
    return result


def verify(state, ticks, expected):
    result = advance(state, ticks)
    assert type(result) is tuple and len(result) == 4
    assert all(type(value) is int for value in result)
    assert result == expected, (state, ticks, result, expected)


def check(app):
    assert app.NAMES == ("offset_mm", "face_mm", "next_face_mm", "joint_mm")
    bound = 10**6
    states = [
        (0, 0, 0, 0),
        (bound,) * 4,
        (-bound,) * 4,
        (bound, -bound, bound, -bound),
        (-bound, 0, 0, 7),
        (81, 64, 64, -64),
        (-5, 19, -23, 2),
        (34, -9, 1, 4),
    ]
    states.extend(app.generate(seed) for seed in range(-8, 8))
    rng = Random(342)
    states.extend(tuple(rng.randint(-bound, bound) for _ in range(4))
                  for _ in range(40))
    short = (0, 1, 2, 3, 4, 5, 7, 8, 15, 16, 31, 32, 63, 64, 127, 128)
    for state in states:
        for ticks in short:
            verify(state, ticks, app.direct(state, ticks))

    limit = 10**15
    for length in (limit - 1, limit):
        whole = composed(app, length)
        for state in states:
            expected = apply_columns(whole, state)
            verify(state, length, expected)
            for tail in (1, 2, 17):
                partial = advance(state, length - tail)
                assert app.direct(partial, tail) == expected
    print("Verified", len(states) * len(short), "literal cases and both long parities")


if __name__ == "__main__":
    spec = importlib.util.spec_from_file_location("assigned_workload", sys.argv[1])
    workload = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(workload)
    check(workload)
