"""Exhaust changeover positions and compare with independent affine powers."""

import importlib.util
from operator import mul
from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from specialist import advance


def load_application(path):
    spec = importlib.util.spec_from_file_location("assembly_app", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def literal(state, step):
    return tuple(row[-1] + sum(c * v for c, v in zip(row[:-1], state)) for row in step)


def product(left, right):
    columns = tuple(zip(*right))
    return tuple(tuple(sum(map(mul, row, col)) for col in columns) for row in left)


def powered(state, schedule, ticks):
    """Ordinary homogeneous coordinates, independent of the buffer model."""
    n = len(state) + 1
    unit = tuple(tuple(int(i == j) for j in range(n)) for i in range(n))
    matrix = unit
    for step in schedule:
        matrix = product(step + (unit[-1],), matrix)
    count, tail = divmod(ticks, len(schedule))
    vector = state + (1,)
    while count:
        if count & 1:
            vector = tuple(sum(map(mul, row, vector)) for row in matrix)
        count //= 2
        if count:
            matrix = product(matrix, matrix)
    assert vector[-1] == 1
    result = vector[:-1]
    for step in schedule[:tail]:
        result = literal(result, step)
    return result


def rosters(app):
    # Keep one unmodified generator result for every allowed pair of stops.
    wanted = {(p, a, b) for p in range(5, 10) for a in range(p) for b in range(p)
              if 2 <= (b - a) % p <= p - 2}
    examples = {}
    for seed in range(4096):
        state, schedule, _ = app.generate(seed, 0)
        a, = (i for i, day in enumerate(schedule) if day[6][0] == 0)
        b, = (i for i, day in enumerate(schedule) if day[6][1] == 0)
        key = (len(schedule), a, b)
        assert key in wanted
        examples.setdefault(key, (state, schedule))
        if len(examples) == len(wanted):
            return examples
    raise AssertionError(wanted.difference(examples))


def verify(state, schedule, ticks, expected):
    got = advance(state, schedule, ticks)
    assert type(got) is tuple and all(type(v) is int for v in got)
    assert got == expected, (state, schedule, ticks, got, expected)


def prefixes(app, state, schedule, last):
    expected = state
    for ticks in range(last + 1):
        assert expected == app.direct(state, schedule, ticks)
        verify(state, schedule, ticks, expected)
        if ticks < last:
            expected = literal(expected, schedule[ticks % len(schedule)])
    return last + 1


def main():
    app = load_application(sys.argv[1])
    samples = rosters(app)
    rng = Random(33517)
    zero = (0,) * 7
    small = large = 0
    for (p, a, b), (state, schedule) in sorted(samples.items()):
        signed = tuple(rng.randint(1, 1_000_000) * (-1)**(j + a + b) for j in range(7))
        small += prefixes(app, state, schedule, p)
        small += prefixes(app, signed, schedule, 2 * p)
        small += prefixes(app, zero, schedule, 4)

        # Isolate the effect of each opening field on the first holds.
        if p == 5 and (a, b) in ((0, 2), (3, 0), (4, 1)):
            for j in range(7):
                direction = zero[:j] + (-1_000_000,) + zero[j + 1:]
                small += prefixes(app, direction, schedule, 2 * p + 1)

        if (a, b) in ((0, 2), (p - 2, 0), (p - 1, 1)):
            # Validate the reference before using it far beyond direct replay.
            short = 3 * p + b
            assert powered(signed, schedule, short) == app.direct(signed, schedule, short)
            for ticks, initial in ((10**15, signed), (10**15 - 1, state)):
                verify(initial, schedule, ticks, powered(initial, schedule, ticks))
                large += 1
    print(f"Passed {small} small comparisons on {len(samples)} layouts and {large} large powers.")


if __name__ == "__main__":
    main()
