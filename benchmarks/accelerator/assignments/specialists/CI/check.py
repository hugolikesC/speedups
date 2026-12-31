"""Check small runs by direct cutting and long runs by linear composition."""

import importlib.util
from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from specialist import advance


def load_workload(path):
    spec = importlib.util.spec_from_file_location("frame_shop", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def states(app):
    limit = 1000000
    rng = Random(43501)
    return (tuple(app.generate(i) for i in range(12))
            + tuple(tuple(rng.randint(-limit, limit) for _ in range(7)) for _ in range(12))
            + ((0,) * 7, (limit,) * 7, (-limit,) * 7,
               (limit, -limit, 0, 0, 0, 1, -1),
               (7, 11, -3, 2, 100, 1, 2),
               (0, 0, 1, -1, -limit, 0, limit)))


def verify(state, ticks, expected):
    result = advance(state, ticks)
    assert type(result) is tuple and len(result) == 7
    assert all(type(x) is int for x in result)
    assert result == expected, (state, ticks, result, expected)
    assert sum(result[4:]) == sum(state[4:])
    assert result[2:4] == state[2:4]


def apply_columns(matrix, vector):
    return tuple(sum(weight * entry for weight, entry in zip(vector, row))
                 for row in zip(*matrix))


def compose(after, before):
    return tuple(apply_columns(after, column) for column in before)


def check(app):
    assert app.NAMES == ("length", "following", "pitch", "kerf", "balance", "usable", "loss")
    samples = states(app)
    verify((7, 11, -3, 2, 100, 1, 2), 3, (8, 1, -3, 2, 44, 45, 14))
    for state in samples:
        assert all(type(x) is int and abs(x) <= 1000000 for x in state)
        for ticks in (0, 1, 2, 3, 4, 5, 6, 7, 12, 13, 32, 33, 64, 127):
            verify(state, ticks, app.direct(state, ticks))

    # The literal body is linear. Derive the step from single-tick images,
    # independently of the arithmetic-series expression in the specialist.
    basis = tuple(tuple(int(i == j) for i in range(7)) for j in range(7))
    assert app.direct((0,) * 7, 1) == (0,) * 7
    step = tuple(app.direct(unit, 1) for unit in basis)
    horizon = 10**15
    powers = [step]
    for _ in range(1, horizon.bit_length()):
        powers.append(compose(powers[-1], powers[-1]))
    for ticks in (horizon - 1, horizon):
        matrix = basis
        for bit, power in enumerate(powers):
            if ticks & (1 << bit):
                matrix = compose(power, matrix)
        for state in samples:
            verify(state, ticks, apply_columns(matrix, state))
        # Both partial transformations are obtained from legal unit inputs.
        split = ticks // 3
        first = tuple(advance(unit, split) for unit in basis)
        second = tuple(advance(unit, ticks - split) for unit in basis)
        assert compose(second, first) == matrix


if __name__ == "__main__":
    check(load_workload(sys.argv[1]))
