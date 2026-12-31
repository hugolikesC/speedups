"""Verify closed answers by independent homogeneous matrix composition."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import _carousel, _lagged, _reconciled, _settlement, cases


def dot(row, vector):
    value = sum(a * b for a, b in zip(row, vector) if a)
    assert value.bit_length() <= 4096
    return value


def compose(left, right):
    columns = tuple(zip(*right))
    return tuple(tuple(dot(row, col) for col in columns) for row in left)


def homogeneous(schedule):
    size = len(schedule[0]) + 1
    identity = tuple(tuple(int(i == j) for j in range(size)) for i in range(size))
    steps = tuple(step + (identity[-1],) for step in schedule)
    period = identity
    for step in steps:
        period = compose(step, period)
    return period, steps


def powered(state, period, steps, ticks):
    v = state + (1,)
    count, tail = divmod(ticks, len(steps))
    while count:
        if count & 1:
            v = tuple(dot(row, v) for row in period)
        count //= 2
        if count:
            period = compose(period, period)
    for step in steps[:tail]:
        v = tuple(dot(row, v) for row in step)
    assert v[-1] == 1
    return v[:-1]


def literal(state, schedule, ticks):
    assert ticks <= 50
    for t in range(ticks):
        new = ()
        for row in schedule[t % len(schedule)]:
            value = row[-1]
            for i, old in enumerate(state):
                value += row[i] * old
            new += (value,)
        state = new
    return state


def small_integers(row, length):
    assert type(row) is tuple and len(row) == length
    assert all(type(v) is int and abs(v) <= 1_000_000 for v in row)


def main():
    suite = cases()
    assert type(suite) is tuple and len(suite) == 8
    labels = ()
    short = large = wide = partial = 0
    edges = ()
    for case in suite:
        assert type(case) is tuple and len(case) == 5
        label, state, schedule, ticks, expected = case
        assert type(label) is str and 1 <= len(label) <= 40 and label not in labels
        assert label.isascii() and label.isalpha() and label.islower()
        labels += (label,)
        d = len(state)
        assert 1 <= d <= 16
        small_integers(state, d)
        assert type(schedule) is tuple and 2 <= len(schedule) <= 16
        for step in schedule:
            assert type(step) is tuple and len(step) == d
            for row in step:
                small_integers(row, d + 1)
        assert type(ticks) is int and 0 <= ticks <= 10**15
        assert type(expected) is tuple and len(expected) == d
        assert all(type(v) is int for v in expected)

        period, steps = homogeneous(schedule)
        answer = powered(state, period, steps, ticks)
        assert answer == expected, (label, answer, expected)
        for t in range(2 * len(steps) + 2):
            assert powered(state, period, steps, t) == literal(state, schedule, t), (label, t)
        # The order of the first two operations matters even on this initial state.
        assert literal(state, schedule, 2) != literal(state, schedule[1::-1], 2), label

        fits = all(-(2**63) <= v < 2**63 for v in answer)
        short += int(ticks <= 8)
        large += int(ticks >= 10**15 - 16)
        wide += int(not fits and ticks >= 10**15 - 16)
        partial += int(ticks % len(schedule) != 0)
        if fits:
            edges += tuple(v for v in answer if v in (-(2**63), 2**63 - 1))
    assert short >= 2 and large >= 3 and wide >= 2 and partial >= 1
    assert len(edges) == 2 and min(edges) == -(2**63) and max(edges) == 2**63 - 1
    # Check scaled versions of the four longest formulas against direct steps.
    for label, state, schedule, ticks, expected in (
        _lagged(11), _settlement(10), _carousel(35), _reconciled(31)
    ):
        assert literal(state, schedule, ticks) == expected, label
    print(f"Verified all eight schedules, including {large} near the maximum and {wide} wide results.")


if __name__ == "__main__":
    main()
