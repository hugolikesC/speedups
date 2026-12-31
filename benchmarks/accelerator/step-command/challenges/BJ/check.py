"""Verify control answers independently by homogeneous matrix composition."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


def dot(row, column):
    total = 0
    for a, b in zip(row, column):
        if a and b:
            product = a * b
            total += product
            assert product.bit_length() <= 4096 and total.bit_length() <= 4096
    return total


def compose(after, before):
    columns = tuple(zip(*before))
    return tuple(tuple(dot(row, col) for col in columns) for row in after)


def prefixes(schedule):
    d = len(schedule[0])
    identity = tuple(tuple(int(i == j) for j in range(d + 1)) for i in range(d + 1))
    maps = (identity,)
    for step in schedule:
        maps += (compose(step + (identity[-1],), maps[-1]),)
    return maps


def apply(matrix, vector):
    return tuple(dot(row, vector) for row in matrix)


def answer(state, maps, ticks):
    periods, tail = divmod(ticks, len(maps) - 1)
    vector = state + (1,)
    power = maps[-1]
    while periods:
        if periods & 1:
            vector = apply(power, vector)
        periods >>= 1
        if periods:
            power = compose(power, power)
    vector = apply(maps[tail], vector)
    assert vector[-1] == 1
    return vector[:-1]


def literal_step(state, step):
    return tuple(
        row[-1] + sum(c * x for c, x in zip(row[:-1], state))
        for row in step
    )


def validate(state, schedule, ticks, expected):
    assert type(state) is tuple and 1 <= len(state) <= 16
    assert all(type(v) is int and abs(v) <= 1_000_000 for v in state)
    assert type(schedule) is tuple and 1 <= len(schedule) <= 16
    for step in schedule:
        assert type(step) is tuple and len(step) == len(state)
        for row in step:
            assert type(row) is tuple and len(row) == len(state) + 1
            assert all(type(v) is int and abs(v) <= 1_000_000 for v in row)
    assert type(ticks) is int and 0 <= ticks <= 10**15
    assert type(expected) is tuple and len(expected) == len(state)
    assert all(type(v) is int and v.bit_length() <= 4096 for v in expected)


def main():
    controls = cases()
    assert type(controls) is tuple and len(controls) == 8 and controls == cases()
    assert all(type(case) is tuple and len(case) == 5 for case in controls)
    labels = tuple(case[0] for case in controls)
    identity_cases = ("roundtrip", "reordered", "upperedge", "widecycle", "widepartial")
    low, high = -(2**63), 2**63 - 1
    small = near_limit = incomplete = wide = endpoints = 0
    for label, state, schedule, ticks, expected in controls:
        assert type(label) is str and 1 <= len(label) <= 40
        assert label.isascii() and label.isalpha() and label.islower()
        assert labels.count(label) == 1
        validate(state, schedule, ticks, expected)
        maps = prefixes(schedule)
        assert (maps[-1] == maps[0]) == (label in identity_cases), label
        if label in identity_cases:
            assert any(mapping != maps[0] for mapping in maps[1:-1])
        actual = answer(state, maps, ticks)
        assert actual == expected, (label, actual, expected)
        # Include every residual phase both before and after a full cycle.
        live = state
        for i in range(2 * len(schedule) + 2):
            assert answer(state, maps, i) == live, (label, i)
            live = literal_step(live, schedule[i % len(schedule)])
        small += int(ticks <= 16)
        near_limit += int(ticks >= 10**15 - 16)
        incomplete += int(ticks % len(schedule) != 0)
        if ticks > 10**12:
            if all(low <= v <= high for v in actual):
                endpoints += int(low in actual or high in actual)
            else:
                wide += 1
    assert small >= 2 and near_limit >= 3 and incomplete >= 1
    assert wide >= 2 and endpoints >= 2
    print(f"Verified {len(controls)} controls and all short phases, including "
          f"{len(identity_cases)} identity periods, {endpoints} endpoints and {wide} wide results.")


if __name__ == "__main__":
    main()
