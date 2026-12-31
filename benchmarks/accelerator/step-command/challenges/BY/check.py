"""Verify analytic trajectories against separate exact matrix and literal arithmetic."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import stress


def schema(case):
    assert type(case) is tuple and len(case) == 5
    label, state, schedule, ticks, expected = case
    assert type(label) is str and label.isascii() and label.isalpha() and label.islower()
    assert len(label) <= 40
    assert type(ticks) is int and 0 <= ticks <= 10**15
    assert type(state) is tuple and 1 <= len(state) <= 16
    assert type(schedule) is tuple and 1 <= len(schedule) <= 16
    assert all(type(x) is int and abs(x) <= 1_000_000 for x in state)
    for step in schedule:
        assert type(step) is tuple and len(step) == len(state)
        for row in step:
            assert type(row) is tuple and len(row) == len(state) + 1
            assert all(type(x) is int and abs(x) <= 1_000_000 for x in row)
    assert type(expected) is tuple and len(expected) == len(state)
    assert all(type(x) is int and x.bit_length() <= 4096 for x in expected)


def multiply(left, right):
    # At most 17 products per dot. Five extra bits cover even the sum of
    # absolute values, so cancellation cannot conceal excessive growth.
    a = max(x.bit_length() for row in left for x in row)
    b = max(x.bit_length() for row in right for x in row)
    assert a + b + 5 <= 4096
    columns = tuple(zip(*right))
    return tuple(tuple(sum(x * y for x, y in zip(row, column) if x)
                       for column in columns) for row in left)


def powered(state, schedule, ticks):
    # Append a constant coordinate, treating the state as a column matrix.
    bottom = (0,) * len(state) + (1,)
    operators = tuple(step + (bottom,) for step in schedule)
    vector = tuple((x,) for x in state + (1,))
    cycles, tail = divmod(ticks, len(operators))
    period = operators[0]
    for step in operators[1:]:
        period = multiply(step, period)
    while cycles:
        if cycles & 1:
            vector = multiply(period, vector)
        cycles >>= 1
        if cycles:
            period = multiply(period, period)
    for step in operators[:tail]:
        vector = multiply(step, vector)
    assert vector[-1] == (1,)
    return tuple(row[0] for row in vector[:-1])


def check_prefixes(case, factory):
    label, state, schedule, _, _ = case
    current = state
    p = len(schedule)
    end = max(7, 2 * p + 1)
    for ticks in range(end + 1):
        name, initial, steps, horizon, expected = factory(ticks)
        assert (name, initial, steps, horizon) == (label, state, schedule, ticks)
        assert current == expected, (label, ticks, current, expected)
        if ticks == end:
            assert current == powered(state, schedule, ticks)
            break
        current = tuple(row[-1] + sum(row[i] * value for i, value in enumerate(current))
                        for row in schedule[ticks % p])
    return end + 1


def main():
    cases = stress.cases()
    assert type(cases) is tuple and len(cases) == 8
    assert len({case[0] for case in cases}) == 8
    factories = (stress._pipeline, stress._reflection, stress._ring, stress._lower,
                 stress._past, stress._ladder, stress._depots, stress._redistribution)
    short = 0
    for case, factory in zip(cases, factories, strict=True):
        schema(case)
        label, state, schedule, ticks, expected = case
        assert powered(state, schedule, ticks) == expected, label
        short += check_prefixes(case, factory)

    assert sum(len(state) == 16 for _, state, _, _, _ in cases) == 6
    assert sum(ticks <= 3 for _, _, _, ticks, _ in cases) >= 2
    assert sum(ticks >= 10**15 - 100 for _, _, _, ticks, _ in cases) >= 3
    assert any(ticks % len(steps) for _, _, steps, ticks, _ in cases)
    answers = {label: expected for label, _, _, _, expected in cases}
    maximum, minimum = (1 << 63) - 1, -(1 << 63)
    assert max(answers["ringmaximum"]) == maximum
    assert min(answers["shearminimum"]) == minimum
    assert answers["onepastmaximum"] == (maximum + 1,)
    for label in ("ringmaximum", "shearminimum"):
        assert all(minimum <= x <= maximum for x in answers[label])
    for label in ("ladder", "depotcharges", "redistribution"):
        assert any(x < minimum or x > maximum for x in answers[label])
    print("Verified eight controls, six at full width, and", short, "short prefixes")


if __name__ == "__main__":
    main()
