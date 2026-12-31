"""Check the hand results and certify each affine period on a basis."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


def simulate(state, schedule, ticks):
    phase = 0
    for _ in range(ticks):
        output = []
        for row in schedule[phase]:
            value = row[-1]
            for i, x in enumerate(state):
                value += row[i] * x
            assert value.bit_length() <= 4096
            output.append(value)
        state = tuple(output)
        phase += 1
        if phase == len(schedule):
            phase = 0
    return state


def certify(state, schedule):
    n = len(state)
    assert type(state) is tuple and 1 <= n <= 16
    assert all(type(x) is int and abs(x) <= 1_000_000 for x in state)
    assert type(schedule) is tuple and 1 <= len(schedule) <= 16
    norm = 1
    for step in schedule:
        assert type(step) is tuple and len(step) == n
        for row in step:
            assert type(row) is tuple and len(row) == n + 1
            assert all(type(x) is int and abs(x) <= 1_000_000 for x in row)
            norm = max(norm, sum(abs(x) for x in row))

    # Zero determines the offset. The unit inputs then determine each column.
    # Check all phase rotations so any consecutive product loses whole periods.
    basis = [(0,) * n]
    basis.extend(tuple(int(j == i) for j in range(n)) for i in range(n))
    for cut in range(len(schedule)):
        rotated = schedule[cut:] + schedule[:cut]
        for probe in basis:
            assert simulate(probe, rotated, len(rotated)) == probe

    # In homogeneous coordinates, one period bounds any leftover product.
    # Two such bounds cover multiplication before cancellations are applied.
    bound = norm ** len(schedule)
    assert (bound * bound * max(1, max(map(abs, state)))).bit_length() <= 4096


def main():
    m = 1_000_000
    expected = {
        "reflect": (16,),
        "translate": (1_999_999,),
        "swap": (6, 11),
        "quiet": (-5, 3),
        "mixed": (8, 12, -5),
        "wide": (23 * m**3 - m**2 - 46 * m + 1, 23 * m**2 - m - 23),
        "carousel": (9, 2, 8, -6),
        "moving": (7, -16) + tuple(range(-7, 7)),
    }
    records = tuple(cases())
    assert len(records) == 8 and records == tuple(cases())
    seen = set()
    for record in records:
        assert type(record) is tuple and len(record) == 4
        label, state, schedule, ticks = record
        assert type(label) is str and label.isascii() and label.isalpha() and label.islower()
        assert label not in seen and len(label) <= 12
        seen.add(label)
        assert type(ticks) is int and 0 <= ticks <= 255
        certify(state, schedule)
        periods, remainder = divmod(ticks, len(schedule))
        assert periods and remainder
        answer = simulate(state, schedule, ticks)
        assert answer != state and answer == expected[label]
        assert answer == simulate(state, schedule, remainder)
        assert simulate(state, schedule, ticks - remainder) == state
    assert seen == expected.keys()
    print("All eight hand results, identity periods, phase rotations and size bounds passed")


if __name__ == "__main__":
    main()
