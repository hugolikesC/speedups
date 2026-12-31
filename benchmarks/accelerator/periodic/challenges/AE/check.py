"""Validate the cases against independent hand calculations."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


def simulate(state, schedule, ticks):
    for tick in range(ticks):
        new = []
        for row in schedule[tick % len(schedule)]:
            total = row[-1]
            for i, value in enumerate(state):
                total += row[i] * value
            new.append(total)
        state = tuple(new)
    return state


def write_through(state, schedule, ticks):
    """Deliberately faulty update that exposes a new value to later rows."""
    working = list(state)
    for tick in range(ticks):
        for i, row in enumerate(schedule[tick % len(schedule)]):
            working[i] = row[-1] + sum(a * b for a, b in zip(row, working))
    return tuple(working)


def expected():
    # After the first growth period, y remains -14. The update for z is
    # z -> 10000 z - 140004 for the next 62 periods.
    power = 10_000 ** 62
    final_z = -30_004 * power - 140_004 * ((power - 1) // 9_999)
    return {
        "offset": (-5, -3 * -5 + 2),
        "zero": (2, -23),
        "pipeline": (11, 11, -77, 7 + 5 + 14 - 21),
        "fanout": (2 * 14 - 1, 14, -27, 4),
        # 37 quarter turns, then only the first field is reset.
        "ring": (-6, 31, 5, 9),
        "copytail": (3 * -6 - 5, -4 * -7 + 2, -7),
        "growth": (-5, -14, final_z),
        # The six copies add -9, 4, 10, 10, 10 and 10.
        "wrap": (-15, 10, 5 - 9 + 4 + 4 * 10),
    }


def validate(case):
    assert type(case) is tuple and len(case) == 4
    label, state, schedule, ticks = case
    assert type(label) is str and label.isascii() and label.isalpha()
    assert label.islower() and 1 <= len(label) <= 10
    assert type(state) is tuple and 1 <= len(state) <= 16
    assert all(type(x) is int and abs(x) <= 1_000_000 for x in state)
    assert type(ticks) is int and 0 <= ticks <= 255
    assert type(schedule) is tuple and 1 <= len(schedule) <= 16
    norms = []
    for step in schedule:
        assert type(step) is tuple and len(step) == len(state)
        for row in step:
            assert type(row) is tuple and len(row) == len(state) + 1
            assert all(type(x) is int and abs(x) <= 1_000_000 for x in row)
        # The implicit final row of each augmented matrix has norm one.
        norms.append(max(1, max(sum(map(abs, row)) for row in step)))

    # Each factor is at least one. Their product bounds every contiguous
    # subproduct, including the partial sums of absolute matrix products.
    bound = max(1, max(map(abs, state)))
    for i in range(ticks):
        bound *= norms[i % len(norms)]
    assert bound.bit_length() <= 4096
    return bound.bit_length()


def main():
    tests = tuple(cases())
    assert len(tests) == 8 and tests == tuple(cases())
    limits = [validate(test) for test in tests]
    targets = expected()
    assert len(targets) == len(tests) and set(targets) == {t[0] for t in tests}
    for label, state, schedule, ticks in tests:
        assert simulate(state, schedule, ticks) == targets[label], label
        if label in ("pipeline", "fanout", "ring", "copytail", "growth", "wrap"):
            assert write_through(state, schedule, ticks) != targets[label], label
        tail = ticks % len(schedule)
        if tail:
            assert simulate(state, schedule, ticks - tail) != targets[label], label
        if label in ("offset", "zero"):
            # Dropping a constant row would preserve the old source value.
            broken = (((1, 0, 0), schedule[0][1]),) + schedule[1:]
            assert simulate(state, broken, ticks) != targets[label], label
    print("Eight exact targets verified. Largest conservative bit bound", max(limits))


if __name__ == "__main__":
    main()
