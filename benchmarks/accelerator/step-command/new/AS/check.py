"""Check the bin transfers by direct row evaluation and conservation."""

from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import _gate, direct, generate


def validate(state, schedule, ticks):
    assert type(ticks) is int and 0 <= ticks <= 10**15
    assert type(state) is tuple and len(state) == 4
    assert all(type(v) is int and 0 <= v <= 10**6 for v in state)
    assert type(schedule) is tuple and len(schedule) == 3
    for step, source in zip(schedule, (0, 1, 0)):
        assert type(step) is tuple and len(step) == 4
        for row in step:
            assert type(row) is tuple and len(row) == 5
            assert all(type(v) is int and 0 <= v <= 10**6 for v in row)
        # Every existing part must have one destination, never two.
        assert all(sum(row[j] for row in step) == 1 for j in range(4))
        assert step[2][source] == 1 and step[3] == (0, 0, 1, 1, 0)
        assert step[1-source][1-source] == 1
        assert 32 <= step[0][-1] <= 115 and 16 <= step[1][-1] <= 55
        assert step[2][-1] == step[3][-1] == 0


def generic(state, schedule, ticks):
    assert ticks <= 100
    phase = 0
    for _ in range(ticks):
        step = schedule[phase]
        before = sum(state)
        state = tuple(
            row[-1] + sum(x * c for x, c in zip(state, row[:-1]))
            for row in step
        )
        assert sum(state) == before + step[0][-1] + step[1][-1]
        phase += 1
        if phase == len(schedule):
            phase = 0
    return state


def hand_example():
    # Sixteen and eight parts per stroke, with two, three and four strokes.
    schedule = (_gate(True, 32, 16), _gate(False, 48, 24), _gate(True, 64, 32))
    states = (
        (23, 11, 17, 100),
        (32, 27, 23, 117),
        (80, 24, 27, 140),
        (64, 56, 80, 167),
        (32, 72, 64, 247),
        (80, 24, 72, 311),
        (64, 56, 80, 383),
    )
    validate(states[0], schedule, 0)
    for ticks, expected in enumerate(states):
        assert generic(states[0], schedule, ticks) == expected
        assert direct(states[0], schedule, ticks) == expected


def main():
    hand_example()
    rng = Random(60219)
    for trial in range(256):
        seed = rng.getrandbits(80) - 2**79
        ticks = trial if trial < 10 else rng.randint(0, 100)
        data = generate(seed, ticks)
        assert type(data) is tuple and len(data) == 3 and data[2] == ticks
        assert data == generate(seed, ticks)
        assert generate(seed, 10**15) == (*data[:2], 10**15)
        validate(*data)
        actual = direct(*data)
        assert type(actual) is tuple and all(type(x) is int for x in actual)
        assert actual == generic(*data), (seed, ticks)
    print("Passed 256 generated cases and seven manual checkpoints.")


if __name__ == "__main__":
    main()
