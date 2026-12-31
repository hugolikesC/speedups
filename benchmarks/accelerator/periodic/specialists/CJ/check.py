"""Check all phrase boundaries against direct replay and an affine power oracle."""

from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from specialist import advance


def load_application(path):
    spec = spec_from_file_location("scoring_workload", path)
    application = module_from_spec(spec)
    spec.loader.exec_module(application)
    return application


def product(left, right):
    columns = tuple(zip(*right))
    return tuple(tuple(sum(x * y for x, y in zip(row, col)) for col in columns)
                 for row in left)


def matrix_answer(state, schedule, ticks):
    # Homogeneous coordinates, independent of the scoring rules.
    d = len(state) + 1
    identity = tuple(tuple(int(i == j) for j in range(d)) for i in range(d))
    matrices = tuple(step + (identity[-1],) for step in schedule)
    period = identity
    for step in matrices:
        period = product(step, period)
    whole, tail = divmod(ticks, len(matrices))
    result = identity
    while whole:
        if whole & 1:
            result = product(period, result)
        whole >>= 1
        if whole:
            period = product(period, period)
    for step in matrices[:tail]:
        result = product(step, result)
    vector = tuple((x,) for x in state + (1,))
    answer = product(result, vector)
    assert answer[-1] == (1,)
    return tuple(row[0] for row in answer[:-1])


def verify(state, schedule, ticks, expected):
    answer = advance(state, schedule, ticks)
    assert type(answer) is tuple and all(type(x) is int for x in answer)
    assert answer == expected, (state, schedule, ticks, answer, expected)


def main():
    app = load_application(sys.argv[1])
    rng = Random(45321)
    patterns = {}
    small_checks = 0
    for seed in range(256):
        initial, schedule, _ = app.generate(seed, 0)
        size = len(schedule)
        checkpoint, = [i for i, step in enumerate(schedule, 1) if step[0][2]]
        misses = [i for i, step in enumerate(schedule, 1) if step[1][-1] == 0]
        assert size in (6, 7, 8, 9) and checkpoint in (2, 3)
        assert misses in ([], [size - 1])
        patterns[size, checkpoint, bool(misses)] = (initial, schedule)
        altered = (rng.randint(-1_000_000, 1_000_000), -rng.randint(1, 1_000_000),
                   rng.randint(-1_000_000, 1_000_000))
        # Test every prefix before and after the first reset opportunity.
        for state in (initial, altered):
            for whole in (0, 1, 4):
                for tail in range(size):
                    ticks = whole * size + tail
                    verify(state, schedule, ticks, app.direct(state, schedule, ticks))
                    small_checks += 1
    assert len(patterns) == 16

    horizon = 10**15
    large_checks = 0
    for initial, schedule in patterns.values():
        size = len(schedule)
        altered = (-1_000_000, -1_000_000, 1_000_000)
        for state in ((0, 0, 0), (5, -3, -17), altered):
            for ticks in range(2 * size + 1):
                literal = app.direct(state, schedule, ticks)
                verify(state, schedule, ticks, literal)
                small_checks += 1
            # Check the independent oracle itself on manageable inputs.
            sample = size * 7 + 3
            assert matrix_answer(state, schedule, sample) == app.direct(state, schedule, sample)
        verify(initial, schedule, horizon, matrix_answer(initial, schedule, horizon))
        large_checks += 1
        for ticks in range(horizon - size + 1, horizon + 1):
            verify(altered, schedule, ticks, matrix_answer(altered, schedule, ticks))
            large_checks += 1
    print(small_checks, "literal comparisons and", large_checks,
          "large matrix comparisons passed across all 16 phrase patterns")


if __name__ == "__main__":
    main()
