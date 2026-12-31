"""Compare literal simultaneous updates against hand-derived results."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


def simulate(state, schedule, ticks):
    for tick in range(ticks):
        next_state = []
        for row in schedule[tick % len(schedule)]:
            result = row[-1]
            for j, value in enumerate(state):
                result += row[j] * value
            next_state.append(result)
        state = tuple(next_state)
    return state


def answers():
    # One scalar period is x -> -32768*x - 1221. The last tick applies
    # only the first half of the next period.
    geometric = (1 - (-32768)**125) // 32769
    # In late, each complete period changes y by -3 and x by y + 7.
    # The 15 remaining shears add the final y once more to x.
    periods = 15
    y = -3 * periods
    x = 7 * periods - 3 * periods * (periods - 1) // 2
    return {
        "untouched": (0, 0),
        "washout": (-3, 6, 16),
        "shears": (21 * 99, 0),
        "late": (x + y, y),
        "amplify": (37 - 1024 * 1221 * geometric,),
        "reset": (11, -12, -6),
        # Six ticks add four to every field. Five more ticks add (8,-3,3).
        "rotation": (72, 61, 67),
        # Every 48 strokes add 3 - 5 + 7 to each station. Five further
        # deliveries appear at the front of the belt, newest first.
        "carousel": (20, 28, 32, 20, 28) + (25,) * 11,
    }


def validate(case):
    assert type(case) is tuple and len(case) == 4
    label, state, schedule, ticks = case
    assert type(label) is str and label.isascii() and label.islower() and label.isalpha()
    assert 1 <= len(label) <= 12
    assert type(state) is tuple and 1 <= len(state) <= 16
    assert all(type(x) is int and x == 0 for x in state)
    assert type(schedule) is tuple and 1 <= len(schedule) <= 16
    assert type(ticks) is int and 0 <= ticks <= 255
    norm = 1
    offsets = set()
    for step in schedule:
        assert type(step) is tuple and len(step) == len(state)
        for row in step:
            assert type(row) is tuple and len(row) == len(state) + 1
            assert all(type(c) is int and abs(c) <= 1_000_000 for c in row)
            norm = max(norm, sum(map(abs, row)))
        offsets.add(tuple(row[-1] for row in step))
    assert len(offsets) > 1
    # The augmented last row has absolute sum one. The product of s
    # augmented matrices has every absolute row sum at most norm**s.
    assert norm.bit_length() * max(ticks, 1) <= 4096


def main():
    batch = tuple(cases())
    assert len(batch) == 8 and batch == tuple(cases())
    expected = answers()
    seen = set()
    for case in batch:
        validate(case)
        label, state, schedule, ticks = case
        assert label not in seen
        seen.add(label)
        result = simulate(state, schedule, ticks)
        assert result == expected[label], (label, result, expected[label])
        assert type(result) is tuple and all(type(x) is int for x in result)
        if label == "late":
            assert simulate(state, schedule, 15) == state
            assert simulate(state, schedule, 16) == (7, -3)
        elif label == "washout":
            assert simulate(state, schedule, 252) == state
        elif label == "shears":
            assert simulate(state, schedule, 2) == (21, 0)
        elif label == "reset":
            assert simulate(state, schedule, 2) == (-9, 2, 11)
        elif label == "rotation":
            assert simulate(state, schedule, 2) == (-2, 2, 4)
            assert simulate(state, schedule[::-1], 2) == (9, -4, -1)
        elif label == "carousel":
            assert simulate(state, schedule, 48) == (5,) * 16
    assert seen == set(expected)
    print("Eight deterministic zero-start cases passed shape, growth and hand-answer checks.")


if __name__ == "__main__":
    main()
