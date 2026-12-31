"""Validate the timetable and compare dispatches with simultaneous updates."""

from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import direct, generate


def reference(state, schedule, ticks):
    phase = 0
    for _ in range(ticks):
        step = schedule[phase]
        state = tuple(row[-1] + sum(c * x for c, x in zip(row[:-1], state))
                      for row in step)
        phase += 1
        if phase == len(schedule):
            phase = 0
    return state


def bounded(row, size):
    assert type(row) is tuple and len(row) == size
    assert all(type(v) is int and abs(v) <= 1_000_000 for v in row)


def schema(state, schedule, ticks):
    bounded(state, 8)
    assert type(ticks) is int and 0 <= ticks <= 10**15
    assert type(schedule) is tuple and 1 <= len(schedule) <= 10
    corridors = {}
    for step in schedule:
        assert type(step) is tuple and len(step) == 8
        for row in step:
            bounded(row, 9)
        # The first three fields permute the car blocks. The five ledger
        # fields carry over independently and never affect a later dispatch.
        for i, row in enumerate(step):
            assert row[3:8] == tuple(int(i == j) for j in range(3, 8))
        origin = step[2][:3].index(1)
        assert origin in (0, 1)
        distance = step[6][2]
        assert 0 < distance <= 123
        assert corridors.setdefault(origin, distance) == distance
        for i in range(3):
            source = 2 if i == origin else origin if i == 2 else i
            assert step[i][:3] == tuple(int(source == j) for j in range(3))
        assert step[3][:3] == step[2][:3]
        assert step[4][:3] == (0, 0, 1)
        assert step[5][:3] == tuple(distance * c for c in step[3][:3])
        assert step[6][:3] == (0, 0, distance)
        assert step[7][:3] == (0, 0, 0)
        assert tuple(row[-1] for row in step) == (0,) * 7 + (2 * distance,)
    assert set(corridors) == {0, 1}
    assert corridors[0] < corridors[1]


def hand_example():
    # West travels 60 km and east travels 26 km. The sixth exchange repeats
    # the first route of the five-step plan with a different outgoing block.
    state, schedule, _ = generate(0, 0)
    assert state == (30, 46, 62, 62, 30, 1612, 780, 52)
    assert tuple(step[6][2] for step in schedule) == (60, 26, 60, 60, 26)
    expected = (
        (30, 62, 46, 108, 92, 4372, 4500, 172),
        (46, 62, 30, 138, 138, 5152, 5696, 224),
        (46, 30, 62, 200, 168, 8872, 7496, 344),
        (46, 62, 30, 230, 230, 10672, 11216, 464),
        (30, 62, 46, 276, 260, 11868, 11996, 516),
        (30, 46, 62, 338, 306, 15588, 14756, 636),
    )
    assert direct(state, schedule, 0) == state
    for ticks, answer in enumerate(expected, 1):
        assert reference(state, schedule, ticks) == answer
        assert direct(state, schedule, ticks) == answer
    assert reference(state, schedule[::-1], 2) != expected[1]


def main():
    hand_example()
    rng = Random(354)
    periods = set()
    for _ in range(256):
        seed = rng.randint(-(2**70), 2**70)
        ticks = rng.randrange(49)
        job = generate(seed, ticks)
        assert type(job) is tuple and len(job) == 3 and job[2] == ticks
        assert job == generate(seed, ticks)
        state, schedule, _ = job
        assert generate(seed, 10**15) == (state, schedule, 10**15)
        periods.add(len(schedule))
        schema(*job)
        result = direct(*job)
        assert type(result) is tuple and all(type(x) is int for x in result)
        assert result == reference(*job)
        assert sorted(result[:3]) == sorted(state[:3])
        assert result[3] - result[4] - state[3] + state[4] == result[2] - state[2]
    assert periods == {5, 6, 7, 8}


if __name__ == "__main__":
    main()
