"""Validate the schedules and compare a plain simulator with hand results."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


def simulate(state, schedule, ticks):
    for i in range(ticks):
        step = schedule[i % len(schedule)]
        next_state = []
        for row in step:
            value = row[-1]
            for j, old in enumerate(state):
                value += row[j] * old
            next_state.append(value)
        state = tuple(next_state)
    return state


def validate(state, schedule, ticks):
    d = len(state)
    assert type(state) is tuple and 1 <= d <= 16
    assert all(type(x) is int and abs(x) <= 1_000_000 for x in state)
    assert type(schedule) is tuple and 1 <= len(schedule) <= 16
    assert type(ticks) is int and 0 <= ticks <= 255
    norm, bias = 1, 0
    entry = state
    for step in schedule:
        assert type(step) is tuple and len(step) == d
        for row in step:
            assert type(row) is tuple and len(row) == d + 1
            assert all(type(x) is int and abs(x) <= 1_000_000 for x in row)
            norm = max(norm, sum(abs(x) for x in row[:-1]))
            bias = max(bias, abs(row[-1]))
            assert row[-1] in state or row[-1] in entry
        entry = simulate(entry, (step,), 1)
    # At least one counter equal to a first-step offset moves before that
    # step runs again. Initial equality cannot establish a permanent alias.
    assert ticks > len(schedule)
    assert any(row[-1] == old and old != later
               for row in schedule[0] for old, later in zip(state, entry))
    # Each offset is propagated by at most ticks linear factors. Starting
    # from one also covers the basis vectors of any composed linear part.
    size = max(1, max(map(abs, state)))
    assert (norm**ticks * (size + ticks * bias)).bit_length() <= 4096


def hand_answers():
    # The first two complete drains give (16, 10, 24). Each later pair
    # adds 20 to z. The last drain uses the old y and adds 15.
    drain_z = 24 + 16 * 20 + 15

    # The turn and shift pair has order three. Tick 251 ends on the third turn.
    phase = (2, -1, -1)

    # The dense adjustment uses 2x + 3y - 5z. Its coefficients sum to zero,
    # so this adjustment starts at -52 and decreases by 52 each tick.
    adjustment = -52 * (97 * 98 // 2)

    # After 15 full passes, field i is (15 - 2i) times its bias. The next
    # nine steps reflect fields 0 through 8 while adding to all the others.
    factors = (-6,) * 9 + (6, 4, 2, 0, -2, -4, -6)
    offsets = (1000000, -1000000, 1, -1, 7, 7, -9, 2, 11, 4, -3, 8, 6, -5, 13, -2)
    return {
        "one": (256,),
        "twins": (-7 * 24, 0, 4 * 24 - 7 * (23 * 24 // 2) + 7 * 12),
        "drain": (8, 13, drain_z),
        "crossed": (-22 - 64 * 5, 12 - 64 * 5),
        "zero": (5 * 63 * 64 // 2, 320, 5 * 64 * 63 * 62 // 6 - 2 * 64),
        "phase": phase,
        "dense": tuple(98 * x + adjustment for x in (4, -5, 9)),
        "reflect": tuple(k * x for k, x in zip(factors, offsets)),
    }


def main():
    jobs = tuple(cases())
    assert len(jobs) == 8 and jobs == tuple(cases())
    answers = hand_answers()
    labels = set()
    for job in jobs:
        assert type(job) is tuple and len(job) == 4
        name, state, schedule, ticks = job
        assert type(name) is str and name.isascii() and name.isalpha() and name.islower()
        assert name not in labels
        labels.add(name)
        validate(state, schedule, ticks)
        actual = simulate(state, schedule, ticks)
        assert actual == answers[name], (name, actual, answers[name])
    assert labels == answers.keys()


if __name__ == "__main__":
    main()
