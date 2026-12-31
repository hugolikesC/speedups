"""Compare plain updates, homogeneous matrices, hand totals and faulty offsets."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


def plain(state, schedule, ticks):
    for t in range(ticks):
        current = []
        for row in schedule[t % len(schedule)]:
            x = row[-1]
            for j, field in enumerate(state):
                x += field * row[j]
            current.append(x)
        state = tuple(current)
    return state


def multiply(left, right):
    columns = tuple(zip(*right))
    return tuple(tuple(sum(x * y for x, y in zip(row, column)) for column in columns)
                 for row in left)


def compose(schedule, identity):
    out = identity
    for step in schedule:
        out = multiply(step + (identity[-1],), out)
    return out


def blocks(state, schedule, ticks, fault=None):
    d = len(state)
    eye = tuple(tuple(int(i == j) for j in range(d + 1)) for i in range(d + 1))
    periods, tail = divmod(ticks, len(schedule))
    block = compose(schedule, eye)
    power = eye
    while periods:
        if periods & 1:
            power = multiply(block, power)
        periods >>= 1
        if not periods:
            break
        squared = multiply(block, block)
        if fault == "reverse":
            # Preserve the new linear part but store offset coordinates backward.
            offsets = [r[-1] for r in reversed(squared[:-1])]
        elif fault == "transpose":
            # Multiply the offset as a row vector instead of a column.
            offsets = [block[j][-1] + sum(r[j] * r[-1] for r in block[:-1])
                       for j in range(d)]
        elif fault == "overwrite":
            # Read the new linear part too early while forming the new offset.
            offsets = [block[i][-1] + sum(row[j] * block[j][-1] for j in range(d))
                       for i, row in enumerate(squared[:-1])]
        else:
            block = squared
            continue
        block = tuple(row[:-1] + (b,) for row, b in zip(squared, offsets)) + (eye[-1],)
    rest = compose(schedule[:tail], eye)
    full = multiply(rest, power)
    if fault == "early":
        # This negative control isolates the translation of the remaining steps.
        wrong = multiply(power, rest)
        assert all(a[:-1] == b[:-1] for a, b in zip(full, wrong))
        full = wrong
    return tuple(r[0] for r in multiply(full, tuple((x,) for x in state + (1,)))[:-1])


def shape(label, state, schedule, ticks):
    assert type(label) is str and label.isascii() and label.isalpha() and label.islower()
    assert len(label) <= 16
    assert type(state) is tuple and 1 <= len(state) <= 16
    assert type(schedule) is tuple and 1 <= len(schedule) <= 16
    assert type(ticks) is int and 0 <= ticks <= 255
    assert all(type(x) is int and abs(x) < 16 for x in state)
    for step in schedule:
        assert type(step) is tuple and len(step) == len(state)
        for row in step:
            assert type(row) is tuple and len(row) == len(state) + 1
            assert all(type(x) is int for x in row)
            # The augmented infinity norm grows by a factor below 16 per tick.
            assert sum(map(abs, row)) < 16
    assert 4 * (ticks + 1) <= 4096


def main():
    # The quarter turn squares to -I plus (-4,-10). In the shear the
    # four y inputs are -4, 1, 6, 11. The delay line settles after three ticks.
    hand = {"turn": (-9, -8), "shear": (23, 16), "delay": (9, 4, 6),
            "twins": (3714, 127), "prefix": (61956, 647)}
    jobs = tuple(cases())
    assert len(jobs) == 8 and jobs == tuple(cases())
    labels = set()
    for job in jobs:
        assert type(job) is tuple and len(job) == 4
        shape(*job)
        label, state, schedule, ticks = job
        assert label not in labels
        labels.add(label)
        answer = plain(state, schedule, ticks)
        assert blocks(state, schedule, ticks) == answer, label
        if label in hand:
            assert hand[label] == answer, (label, answer)
        for fault in ("reverse", "transpose", "overwrite"):
            assert blocks(state, schedule, ticks, fault) != answer, (label, fault)
        if ticks % len(schedule):
            assert blocks(state, schedule, ticks, "early") != answer, label
        if label == "twins":
            assert plain((0, 0), schedule, 2) == (-6, 4)
            assert plain((0, 0), schedule[::-1], 2) == (4, 4)
            assert plain(state, schedule[::-1], ticks) != answer
    assert hand.keys() <= labels
    print("Passed eight schedules, five hand totals and offset fault checks.")


if __name__ == "__main__":
    main()
