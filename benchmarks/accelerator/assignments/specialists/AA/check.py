"""Compare with literal layouts and power the measured one-step columns."""

import sys
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
from random import Random

sys.path.insert(0, str(Path(__file__).resolve().parent))
from specialist import advance


def load_workload(path):
    spec = spec_from_file_location("staircase_layout", path)
    app = module_from_spec(spec)
    spec.loader.exec_module(app)
    return app


def apply_columns(columns, vector):
    return tuple(sum(x * y for x, y in zip(row, vector)) for row in zip(*columns))


def compose(after, before):
    return tuple(apply_columns(after, column) for column in before)


def power(columns, identity, count):
    result = identity
    while count:
        if count & 1:
            result = compose(columns, result)
        count //= 2
        if count:
            columns = compose(columns, columns)
    return result


def compare(state, ticks, expected):
    actual = advance(state, ticks)
    assert type(actual) is tuple and len(actual) == 6
    assert all(type(v) is int for v in actual)
    assert actual == expected, (state, ticks, actual, expected)


def main():
    app = load_workload(sys.argv[1])
    assert app.NAMES == ("station", "height", "tread_depth", "rise", "post_stock", "side_trim")
    zero = (0,) * 6
    high = 1000000
    states = [
        zero, (high,) * 6, (-high,) * 6,
        (high, -high, high, -high, high, -high),
        (-50, 13, 0, -2, 8, -11),
        (18, -5, 0, 0, 500, 60),
        (21, -5, 33, 0, -800, -2),
        (0, -9, -3, 3, 0, 0),
    ]
    states.extend(app.generate(seed) for seed in range(-4, 8))
    rng = Random(92839)
    states.extend(tuple(rng.randint(-high, high) for _ in range(6)) for _ in range(24))
    durations = (*range(10), 15, 16, 17, 31, 32, 33, 63, 64, 65)
    for state in states:
        for ticks in durations:
            compare(state, ticks, app.direct(state, ticks))

    # The literal step is linear and fixes zero. Determine its map from
    # six one-tick calls, without using a formula for the post lengths.
    assert app.direct(zero, 1) == zero
    identity = tuple(tuple(int(i == j) for i in range(6)) for j in range(6))
    step = tuple(app.direct(unit, 1) for unit in identity)
    horizon = 10**15
    split = 2**48 - 1
    first = power(step, identity, split)
    second = power(step, identity, horizon - split)
    combined = compose(second, first)
    assert combined == power(step, identity, horizon)
    previous = power(step, identity, horizon - 1)
    assert compose(step, previous) == combined
    for state in [*states, *identity]:
        compare(state, horizon, apply_columns(combined, state))
        compare(state, horizon - 1, apply_columns(previous, state))
    print(f"Checked {len(states) * len(durations)} short layouts and two long horizons.")


if __name__ == "__main__":
    main()
