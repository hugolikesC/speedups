"""Check closed answers against literal updates and bounded affine powers."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import _answer, cases


def product(left, right):
    columns = tuple(zip(*right))
    result = tuple(
        tuple(sum(a * b for a, b in zip(row, col)) for col in columns)
        for row in left
    )
    assert all(v.bit_length() <= 4096 for row in result for v in row)
    return result


def powered(state, schedule, ticks):
    size = len(state) + 1
    identity = tuple(tuple(int(i == j) for j in range(size)) for i in range(size))
    steps = tuple(step + (identity[-1],) for step in schedule)
    periods, tail = divmod(ticks, len(steps))
    v = tuple((x,) for x in state + (1,))
    power = identity
    for step in steps:
        power = product(step, power)
    while periods:
        if periods & 1:
            v = product(power, v)
        periods >>= 1
        if periods:
            power = product(power, power)
    for step in steps[:tail]:
        v = product(step, v)
    assert v[-1] == (1,)
    return tuple(row[0] for row in v[:-1])


def check_inputs(state, schedule, ticks, expected):
    assert type(state) is tuple and 1 <= len(state) <= 16
    assert all(type(v) is int and abs(v) <= 10**6 for v in state)
    assert type(schedule) is tuple and 1 <= len(schedule) <= 16
    for step in schedule:
        assert type(step) is tuple and len(step) == len(state)
        for row in step:
            assert type(row) is tuple and len(row) == len(state) + 1
            assert all(type(v) is int and abs(v) <= 10**6 for v in row)
    assert type(ticks) is int and 0 <= ticks <= 10**15
    assert type(expected) is tuple and len(expected) == len(state)
    assert all(type(v) is int and v.bit_length() <= 4096 for v in expected)


def check_prefixes(label, state, schedule):
    current = state
    length = 4 * len(schedule) + 16
    for t in range(length + 1):
        assert current == _answer(label, state, t), (label, t)
        if t < length:
            step = schedule[t % len(schedule)]
            current = tuple(
                row[-1] + sum(row[j] * current[j] for j in range(len(state)))
                for row in step
            )
    return length + 1


def main():
    controls = cases()
    assert type(controls) is tuple and len(controls) == 8
    for case in controls:
        assert type(case) is tuple and len(case) == 5
        label = case[0]
        assert type(label) is str and label.isascii() and label.isalpha()
        assert label.islower() and len(label) <= 40
    labels = {case[0] for case in controls}
    assert len(labels) == 8 and {"upperedge", "loweredge"} <= labels

    small = long = partial = wide = prefixes = 0
    low, high = -(2**63), 2**63 - 1
    for label, state, schedule, ticks, expected in controls:
        check_inputs(state, schedule, ticks, expected)
        assert powered(state, schedule, ticks) == expected, label
        prefixes += check_prefixes(label, state, schedule)
        small += int(ticks <= 10)
        long += int(ticks >= 10**15 - 10)
        partial += int(ticks % len(schedule) != 0)
        if ticks >= 10**15 - 10 and any(v < low or v > high for v in expected):
            wide += 1
        if label == "upperedge":
            assert expected == (high, -1)
        if label == "loweredge":
            assert expected == (low, 2**32 + 1)
    assert small >= 2 and long >= 3 and partial >= 1 and wide >= 2
    print(f"Matched 8 powered states and {prefixes} short prefixes.")
    print(f"{long} near the horizon, {wide} of them beyond signed 64 bits.")


if __name__ == "__main__":
    main()
