"""Verify the three boundaries by simultaneous scalar simulation."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


def run(state, schedule, ticks):
    phase = 0
    for _ in range(ticks):
        updated = []
        for row in schedule[phase]:
            value = row[-1]
            for j, old in enumerate(state):
                value += old * row[j]
            updated.append(value)
        state = tuple(updated)
        phase += 1
        if phase == len(schedule):
            phase = 0
    return state


def validate(state, schedule, ticks):
    assert type(state) is tuple and 1 <= len(state) <= 16
    assert all(type(x) is int and abs(x) <= 1000000 for x in state)
    assert type(schedule) is tuple and 1 <= len(schedule) <= 16
    assert type(ticks) is int and 0 <= ticks <= 255
    norm = 1
    for step in schedule:
        assert type(step) is tuple and len(step) == len(state)
        for row in step:
            assert type(row) is tuple and len(row) == len(state) + 1
            assert all(type(x) is int and abs(x) <= 1000000 for x in row)
            norm = max(norm, sum(map(abs, row)))
    # The augmented matrix row norm also bounds absolute partial sums.
    bound = max(1, *map(abs, state)) * norm ** max(ticks, 2 * len(schedule))
    assert bound.bit_length() <= 4096


def main():
    expected = {
        "empty": (-7, 4, 10),
        "once": (7, 12, -2),
        # Before the transfer, the pending 9 must still be visible.
        "staged": (9, -1, 2),
        "flushed": (-4, 8, 9),
        "resumed": (-1, 8, 7),
        # Only the first shear survives at tick 15. Tick 16 adds (5, -3)
        # to the original input. Tick 17 shears that translated pair.
        "sheared": (-1999996, -2),
        "unwound": (8, -5),
        "again": (-4999991, -5),
    }
    jobs = tuple(cases())
    assert len(jobs) == 8 and jobs == tuple(cases())
    seen = set()
    horizons = {}
    for job in jobs:
        assert type(job) is tuple and len(job) == 4
        label, state, schedule, ticks = job
        assert type(label) is str and label.isascii() and label.isalpha() and label.islower()
        assert label not in seen
        seen.add(label)
        validate(state, schedule, ticks)
        horizons.setdefault((state, schedule), []).append(ticks)
        assert run(state, schedule, ticks) == expected[label], label
        if ticks == len(schedule) + 1:
            # Applying one prefix before the period gives a different answer.
            wrong = run(run(state, schedule, 1), schedule, len(schedule))
            assert wrong != expected[label]
    assert seen == expected.keys()
    assert sorted(horizons.values()) == [[0, 1], [2, 3, 4], [15, 16, 17]]

    # Check the full affine translation and the preceding shear on a basis.
    long_schedule = jobs[-1][2]
    for x, y in ((0, 0), (1, 0), (0, 1)):
        assert run((x, y), long_schedule, 15) == (x + 1000000 * y + 1, y)
        assert run((x, y), long_schedule, 16) == (x + 5, y - 3)
    assert abs(run((3, -2), long_schedule, 8)[0]) > 2**100
    print("Eight hand answers, dimensions, integer bounds and period order passed.")


if __name__ == "__main__":
    main()
