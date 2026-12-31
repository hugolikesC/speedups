"""Test the formula against short replays and independent affine powers."""

from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from specialist import advance


def load_workload(path):
    spec = spec_from_file_location("playback_workload", path)
    if spec is None or spec.loader is None:
        raise ValueError("expected a workload module")
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    assert module.NAMES == ("screen_in", "screen_out", "cue_sample", "ideal_sample", "offset")
    return module


def one_step(workload):
    """Recover a homogeneous matrix solely from six one-tick observations."""
    origin = workload.direct((0,) * 5, 1)
    images = [
        workload.direct(tuple(int(i == j) for i in range(5)), 1)
        for j in range(5)
    ]
    rows = tuple(
        tuple(image[i] - base for image in images) + (base,)
        for i, base in enumerate(origin)
    )
    return rows + ((0, 0, 0, 0, 0, 1),)


def apply(matrix, vector):
    return tuple(sum(a * x for a, x in zip(row, vector, strict=True)) for row in matrix)


def compose(after, before):
    columns = [apply(after, column) for column in zip(*before)]
    return tuple(zip(*columns))


def power(matrix, exponent):
    result = tuple(tuple(int(i == j) for i in range(6)) for j in range(6))
    while exponent:
        if exponent & 1:
            result = compose(matrix, result)
        exponent >>= 1
        if exponent:
            matrix = compose(matrix, matrix)
    return result


def check_result(state, ticks, expected):
    actual = advance(state, ticks)
    assert type(actual) is tuple and len(actual) == 5
    assert all(type(x) is int for x in actual)
    assert actual == expected, (state, ticks, actual, expected)


def main(path):
    workload = load_workload(path)
    bound = 1_000_000
    unusual = (
        (0, 0, 0, 0, 0),
        (0, 0, 0, 0, -1),
        (0, 2, 1600, 2000, -400),
        (0, 3, 2400, 2000, 400),
        (5, 0, -15, 20, 12345),
        (-bound, bound, bound, -bound, 0),
        (bound, -bound, -bound, bound, bound),
        (bound, bound, -bound, -bound, -bound),
    )
    rng = Random(56103)
    arbitrary = tuple(
        tuple(rng.randint(-bound, bound) for _ in range(5)) for _ in range(16)
    )
    clips = tuple(workload.generate(seed) for seed in range(16))
    basis = tuple(tuple(int(i == j) for i in range(5)) for j in range(5))
    states = unusual + arbitrary + clips + basis
    durations = (0, 1, 2, 3, 4, 5, 6, 7, 14, 15, 62, 63)
    for state in states:
        for ticks in durations:
            check_result(state, ticks, workload.direct(state, ticks))

    horizon = 10**15
    step = one_step(workload)
    half = power(step, horizon // 2)
    full = compose(half, half)
    previous = power(step, horizon - 1)
    assert full == compose(step, previous)
    for state in states:
        for ticks, matrix in ((horizon - 1, previous), (horizon, full)):
            result = apply(matrix, state + (1,))
            assert result[-1] == 1
            check_result(state, ticks, result[:5])

    # Splitting a long run after an odd prefix exchanges the two phases.
    for state in clips:
        partial = workload.direct(state, 7)
        assert all(abs(x) <= bound for x in partial)
        check_result(partial, horizon - 7, apply(full, state + (1,))[:5])
    print(
        f"Passed {len(states) * len(durations)} short comparisons, "
        f"{2 * len(states)} power comparisons and {len(clips)} split runs."
    )


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Supply the path to workload.py")
    main(sys.argv[1])
