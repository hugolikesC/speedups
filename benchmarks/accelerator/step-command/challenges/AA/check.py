"""Check closed answers by independent homogeneous matrix composition."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import _cascade, _mirror, _phases, cases


def literal(state, schedule, ticks):
    assert 0 <= ticks <= 40
    for t in range(ticks):
        rows = schedule[t % len(schedule)]
        state = tuple(row[-1] + sum(row[j] * x for j, x in enumerate(state))
                      for row in rows)
    return state


def width(matrix):
    return max(abs(x).bit_length() for row in matrix for x in row)


def product(left, right):
    # Bound even an unsigned sum of all product magnitudes, so no
    # individual term or partial sum can violate the arithmetic limit.
    assert width(left) + width(right) + (len(right) - 1).bit_length() <= 4096
    columns = tuple(zip(*right))
    return tuple(tuple(sum(a * b for a, b in zip(row, column)) for column in columns)
                 for row in left)


def powered(state, schedule, ticks):
    last = (0,) * len(state) + (1,)
    steps = tuple(step + (last,) for step in schedule)
    vector = tuple((value,) for value in state + (1,))
    count, extra = divmod(ticks, len(steps))
    if count:
        period = steps[0]
        for step in steps[1:]:
            period = product(step, period)
        while count:
            if count & 1:
                vector = product(period, vector)
            count //= 2
            if count:
                period = product(period, period)
    for step in steps[:extra]:
        vector = product(step, vector)
    assert vector[-1] == (1,)
    return tuple(row[0] for row in vector[:-1])


def schema(case):
    assert type(case) is tuple and len(case) == 5
    label, state, schedule, ticks, expected = case
    assert type(label) is str and label.isascii() and label.isalpha() and label.islower()
    assert 1 <= len(label) <= 40
    assert type(state) is tuple and 1 <= len(state) <= 16
    assert all(type(x) is int and abs(x) <= 1000000 for x in state)
    assert type(ticks) is int and 0 <= ticks <= 10**15
    assert type(schedule) is tuple and 1 <= len(schedule) <= 16
    for step in schedule:
        assert type(step) is tuple and len(step) == len(state)
        for row in step:
            assert type(row) is tuple and len(row) == len(state) + 1
            assert all(type(c) is int and abs(c) <= 1000000 for c in row)
    assert type(expected) is tuple and len(expected) == len(state)
    assert all(type(x) is int and abs(x).bit_length() <= 4096 for x in expected)


def main():
    entries = cases()
    assert type(entries) is tuple and len(entries) == 8 and entries == cases()
    for i, case in enumerate(entries):
        schema(case)
        label, state, schedule, ticks, expected = case
        assert all(label != previous[0] for previous in entries[:i])
        assert powered(state, schedule, ticks) == expected, label
        if ticks <= 40:
            assert literal(state, schedule, ticks) == expected
        for count in (*range(2 * len(schedule) + 2), 17, 37):
            assert literal(state, schedule, count) == powered(state, schedule, count), (label, count)

    for family in (_cascade, _mirror, _phases):
        for count in (0, 1, 2, 3, 15, 16, 17, 31, 32, 33):
            label, state, schedule, _, expected = family(count)
            assert literal(state, schedule, count) == expected, (label, count)

    assert sum(t <= 4 for _, _, _, t, _ in entries) >= 2
    assert sum(t >= 10**15 - 10 for _, _, _, t, _ in entries) >= 3
    assert any(t % len(s) for _, _, s, t, _ in entries)
    large = tuple(v for _, _, _, t, v in entries if t >= 10**12)
    assert (2**63 - 1,) in large and (-(2**63),) in large
    assert sum(any(x < -2**63 or x >= 2**63 for x in v) for v in large) >= 2
    print("Verified eight long-range controls, bit bounds and short literal evolutions.")


if __name__ == "__main__":
    main()
