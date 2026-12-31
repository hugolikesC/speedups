"""Small independent checks of the shuttle ledger."""

from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import _leg, direct, generate


def generic_step(state, step):
    return tuple(
        row[-1] + sum(row[j] * v for j, v in enumerate(state))
        for row in step
    )


def generic(state, schedule, ticks):
    assert 0 <= ticks <= 96
    phase = 0
    for _ in range(ticks):
        state = generic_step(state, schedule[phase])
        phase += 1
        if phase == len(schedule):
            phase = 0
    return state


def bounded(row, width):
    assert type(row) is tuple and len(row) == width
    assert all(type(v) is int and abs(v) <= 1_000_000 for v in row)


def check_period(state, schedule):
    bounded(state, 5)
    assert type(schedule) is tuple and len(schedule) == 8
    current = state
    board_sum = time_sum = 0
    for i, step in enumerate(schedule):
        assert type(step) is tuple and len(step) == 5
        for row in step:
            bounded(row, 6)
        new = generic_step(current, step)
        assert 24 <= new[0] <= 31
        # Recover per-leg counts from changes in the combined ledgers.
        board = new[1] + new[3] - current[1] - current[3]
        time = new[2] + new[4] - current[2] - current[4]
        alight = current[0] + board - new[0]
        assert 8 <= board <= 15 and 0 <= alight <= current[0]
        duration = time // new[0]
        assert 45 <= duration <= 60 and time == duration * new[0]
        if i in (1, 5):
            assert new[1:3] == (0, 0)
            assert new[3] > current[3] and new[4] > current[4]
        else:
            assert new[3:] == current[3:]
            assert new[1] > current[1] and new[2] > current[2]
        board_sum += board
        time_sum += time
        current = new
    assert current[:3] == state[:3]
    assert current[3:] == (state[3] + board_sum, state[4] + time_sum)


def hand_example():
    # The preceding two legs contributed 14 + 15 boardings and
    # 25 * 48 + 24 * 52 rider-minutes. They are still in the open shift.
    opening = (24, 29, 2448, 92, 10823)
    schedule = (
        _leg(3, 8, 50, False),
        _leg(-2, 10, 45, True),
        _leg(3, 12, 55, False),
        _leg(1, 9, 50, False),
        _leg(1, 13, 45, False),
        _leg(-4, 11, 60, True),
        _leg(-1, 14, 48, False),
        _leg(-1, 15, 52, False),
    )
    check_period(opening, schedule)
    for ticks, expected in (
        (0, opening),
        (1, (27, 37, 3798, 92, 10823)),
        (2, (25, 0, 0, 139, 15746)),
        (3, (28, 12, 1540, 139, 15746)),
        (5, (30, 34, 4340, 139, 15746)),
        (6, (26, 0, 0, 184, 21646)),
        (8, (24, 29, 2448, 184, 21646)),
        (9, (27, 37, 3798, 184, 21646)),
    ):
        assert direct(opening, schedule, ticks) == expected
        assert generic(opening, schedule, ticks) == expected


def main():
    hand_example()
    rng = Random(2819)
    for _ in range(240):
        seed = rng.getrandbits(72) - (1 << 71)
        ticks = rng.randint(0, 96)
        args = generate(seed, ticks)
        assert type(args) is tuple and len(args) == 3
        state, schedule, count = args
        assert type(count) is int and count == ticks
        assert args == generate(seed, ticks)
        assert generate(seed, 10**15) == (state, schedule, 10**15)
        check_period(state, schedule)
        result = direct(*args)
        assert type(result) is tuple and all(type(x) is int for x in result)
        assert result == generic(*args), (seed, ticks, result)
    print("240 randomized comparisons and 8 hand-calculated checkpoints passed")


if __name__ == "__main__":
    main()
