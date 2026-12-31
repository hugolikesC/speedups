"""Check the transient and the entire constant tail of every case."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


def apply_step(state, step):
    augmented = state + (1,)
    return tuple(sum(a*x for a, x in zip(row, augmented)) for row in step)


def trace(state, schedule, ticks):
    history = [state]
    phase = 0
    for _ in range(ticks):
        state = apply_step(state, schedule[phase])
        history.append(state)
        phase += 1
        if phase == len(schedule):
            phase = 0
    return history


def validate(case):
    assert type(case) is tuple and len(case) == 4
    label, state, schedule, ticks = case
    assert type(label) is str and label.isascii() and label.isalpha() and label.islower()
    assert type(ticks) is int and 0 <= ticks <= 255
    assert type(state) is tuple and 1 <= len(state) <= 16
    assert all(type(x) is int and abs(x) <= 1_000_000 for x in state)
    assert type(schedule) is tuple and 1 <= len(schedule) <= 16
    assert schedule[0] != schedule[1] and schedule[-8:] == (schedule[-1],) * 8
    for step in schedule:
        assert type(step) is tuple and len(step) == len(state)
        for row in step:
            assert type(row) is tuple and len(row) == len(state) + 1
            assert all(type(x) is int and abs(x) <= 1_000_000 for x in row)


def certify(schedule, settling_tick):
    # Equality of affine maps on zero and every unit vector proves equality
    # everywhere. Each phase must fix every image at the settling tick.
    n = len(schedule[0])
    for i in range(n + 1):
        basis = tuple(int(j == i) for j in range(n))
        image = trace(basis, schedule, settling_tick)[-1]
        assert all(apply_step(image, step) == image for step in schedule)

    # From any phase the next period boundary takes fewer than one period.
    # Once settled, any further matrices on the left have no effect.
    # Bound each augmented product by the product of maximum absolute row
    # sums, then allow another full dot product of two such matrices.
    norm = max(1, max(sum(abs(x) for x in row) for step in schedule for row in step))
    bits = (settling_tick + len(schedule)) * norm.bit_length()
    assert 2 * max(bits, 20) + (n + 1).bit_length() <= 4096


def main():
    # The oblique projection preserves 8 - (-3) = 11, giving 2*11+4 and 11+4.
    # Taking the second field first adds -4+3 to 7. Amending it first
    # increases this result by 9-4. Both drains then settle to -3 and 4.
    expected = {
        "relay": (3, (5,)),
        "oblique": (3, (26, 15)),
        "forward": (4, (6, -3, 4)),
        "reverse": (4, (11, -3, 4)),
        "plateau": (18, (3, 5, -1)),
        "echo": (5, (2, -5)),
        "wide": (4, (0, 0, 999_999_000_001_000_000_000_023)),
        "delay": (143, (1, -2, 3, -4, 5, -6, 7, -8, 9, -10, 11, -12, 13, -14, 15, -16)),
    }
    batch = tuple(cases())
    assert len(batch) == 8 and batch == tuple(cases())
    assert {case[0] for case in batch} == set(expected)
    for case in batch:
        validate(case)
        label, initial, schedule, ticks = case
        start, answer = expected[label]
        history = trace(initial, schedule, ticks)
        assert ticks - start >= 100
        assert history[start - 1] != answer, label
        assert all(state == answer for state in history[start:]), label
        assert all(x.bit_length() <= 4096 for state in history for x in state)
        if label == "plateau":
            assert history[3:17] == [(12, 5, 8)] * 14
            assert history[17] == (3, 5, 8)
        if label == "echo":
            assert history[3] == initial and history[4] == (-4, -11)
        certify(schedule, start)
    print("Verified eight hand totals, settlement ticks, constant tails and growth bounds.")


if __name__ == "__main__":
    main()
