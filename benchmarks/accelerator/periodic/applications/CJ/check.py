"""Compare the game rules against simultaneous affine updates."""

from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import direct, generate


def simulate(state, schedule, ticks):
    phase = 0
    for _ in range(ticks):
        step = schedule[phase]
        state = tuple(row[-1] + sum(row[k] * state[k] for k in range(len(state)))
                      for row in step)
        phase += 1
        if phase == len(schedule):
            phase = 0
    return state


def integers(values, length):
    assert type(values) is tuple and len(values) == length
    assert all(type(v) is int and abs(v) <= 1_000_000 for v in values)


def validate(job, ticks):
    assert type(job) is tuple and len(job) == 3
    state, schedule, limit = job
    assert type(limit) is int and limit == ticks and 0 <= limit <= 10**15
    integers(state, 3)
    assert type(schedule) is tuple and 6 <= len(schedule) <= 9
    payouts, misses = [], []
    for i, step in enumerate(schedule):
        assert type(step) is tuple and len(step) == len(state)
        for row in step:
            integers(row, len(state) + 1)
        score, streak, pending = step
        if score[2]:
            payouts.append(i)
            assert score[:3] == (1, 1, 1) and score[3] in (26, 51, 76, 101)
            assert streak == (0, 1, 0, 1) and pending == (0, 0, 0, 0)
        elif not score[3]:
            misses.append(i)
            assert score == (1, 0, 0, 0) and streak == pending == (0, 0, 0, 0)
        else:
            assert score[:3] == (1, 0, 0) and score[3] in (25, 50, 75, 100)
            assert streak == (0, 1, 0, 1) and pending == (0, 1, 1, 1)
    assert payouts in ([1], [2])
    assert misses in ([], [len(schedule) - 2])
    return len(schedule), payouts[0], bool(misses)


def hand():
    start = (300, 3, 5)
    hit = (0, 1, 0, 1)
    save = (0, 1, 1, 1)
    clear = (0, 0, 0, 0)
    phrase = (
        ((1, 0, 0, 25), hit, save),
        ((1, 1, 1, 51), hit, clear),
        ((1, 0, 0, 75), hit, save),
        ((1, 0, 0, 25), hit, save),
        ((1, 0, 0, 0), clear, clear),
        ((1, 0, 0, 100), hit, save),
    )
    # The checkpoint pays 50 base points plus 9 saved and 5 for this hit.
    expected = (start, (325, 4, 9), (389, 5, 0), (464, 6, 6), (489, 7, 13),
                (489, 0, 0), (589, 1, 1), (614, 2, 3), (670, 3, 0))
    for ticks, result in enumerate(expected):
        assert direct(start, phrase, ticks) == simulate(start, phrase, ticks) == result
    clean = phrase[:4] + (phrase[0], phrase[-1])
    assert direct(start, clean, 8) == simulate(start, clean, 8) == (740, 11, 0)
    assert simulate(start, tuple(reversed(phrase)), 6) != expected[6]


def main():
    hand()
    rng = Random(41091)
    patterns = set()
    horizon = 10**15
    for _ in range(288):
        seed = rng.randint(-(1 << 70), 1 << 70)
        ticks = rng.randrange(81)
        job = generate(seed, ticks)
        assert job == generate(seed, ticks)
        size, payout, missed = validate(job, ticks)
        patterns.add((size, payout, missed))
        state, schedule, _ = job
        assert generate(seed, 0) == (state, schedule, 0)
        assert generate(seed, horizon) == (state, schedule, horizon)
        # Every step can add at most 100 + initial streak + horizon points
        # to posted and pending combined. No long simulation is needed.
        bound = state[0] + state[2] + horizon * (100 + state[1] + horizon)
        assert bound.bit_length() <= 100
        for count in (0, payout + 1, size - 1, size, size + 1, ticks):
            actual = direct(state, schedule, count)
            assert type(actual) is tuple and all(type(x) is int for x in actual)
            assert actual == simulate(state, schedule, count), (seed, count)
        assert direct(direct(state, schedule, size), schedule, ticks) == simulate(
            state, schedule, size + ticks)
    assert len(patterns) == 16
    print("Hand examples and 288 seeded tests passed across all 16 phrase patterns")


if __name__ == "__main__":
    main()
