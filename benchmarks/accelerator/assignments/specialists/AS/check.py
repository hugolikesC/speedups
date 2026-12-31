"""Check the literal loop and independent compositions of its linear map."""

import importlib.util
import sys
from pathlib import Path
from random import Random

sys.path.insert(0, str(Path(__file__).resolve().parent))
from specialist import advance


def load(path):
    spec = importlib.util.spec_from_file_location("lamp_workload", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def states(work):
    m = 1_000_000
    yield (0,) * 7
    yield (m, -m, m, -m, m, m, -m)
    yield (-m, m, -m, m, -m, -m, m)
    yield (15, -19, 0, 15, -19, 15, -19)
    yield (-4, 7, -1, 17, 31, 17, 31)
    yield (1, 5, 0, -8, 13, -4, -9)
    for seed in range(10):
        yield work.generate(seed)
    rng = Random(5681)
    for _ in range(24):
        yield tuple(rng.randint(-m, m) for _ in range(7))


def apply(columns, vector):
    return tuple(sum(a * b for a, b in zip(row, vector)) for row in zip(*columns))


def compose(left, right):
    return tuple(apply(left, col) for col in right)


def power(step, ticks, identity):
    result = identity
    while ticks:
        if ticks & 1:
            result = compose(step, result)
        step = compose(step, step)
        ticks //= 2
    return result


def compare(state, ticks, expected):
    result = advance(state, ticks)
    assert type(result) is tuple and all(type(item) is int for item in result)
    assert result == expected, (state, ticks, result, expected)


def check(work):
    starts = tuple(states(work))
    short = (*range(13), 15, 16, 17, 30, 31, 32, 33, 63, 64, 65, 129)
    for state in starts:
        for ticks in short:
            compare(state, ticks, work.direct(state, ticks))

    # All three assignments are linear in the seven inputs. Construct
    # columns using literal one-tick results without geometric assumptions.
    zero = (0,) * 7
    assert work.direct(zero, 1) == zero
    identity = tuple(tuple(int(i == j) for i in range(7)) for j in range(7))
    step = tuple(work.direct(col, 1) for col in identity)
    limit = 10**15
    split = limit // 3
    prefix = power(step, split, identity)
    for state in starts:
        compare(state, split, apply(prefix, state))

    for ticks in range(limit - 3, limit + 1):
        whole = power(step, ticks, identity)
        suffix = power(step, ticks - split, identity)
        assert compose(suffix, prefix) == whole
        for state in starts:
            compare(state, ticks, apply(whole, state))
            assert apply(suffix, advance(state, split)) == advance(state, ticks)
    print(f"Verified {len(starts) * len(short)} small cases and "
          f"{len(starts) * 5} large states across all rotation phases.")


if __name__ == "__main__":
    check(load(sys.argv[1]))
