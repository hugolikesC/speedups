"""Cross-check the recurrence, actual tick order and event accounting."""

from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import direct, generate


def generic(state, schedule, ticks):
    for t in range(ticks):
        step = schedule[t % len(schedule)]
        state = tuple(row[-1] + sum(row[j] * state[j] for j in range(len(state)))
                      for row in step)
    return state


def timestamps(state, schedule, ticks):
    # Sum the arrival times of pending events. Events already waiting at
    # time zero have negative arrival times whose sum equals minus their age.
    frames, count, age, last, tagged, delay = state
    arrivals = -age
    for now in range(ticks):
        step = schedule[now % len(schedule)]
        capture = step[3][3] == 0
        events = step[4][-1] if capture else step[2][-1]
        count += events
        arrivals += now * events
        if capture:
            frames += 1
            delay += (now + 1) * count - arrivals
            last = count
            tagged += count
            count = arrivals = 0
    return frames, count, ticks * count - arrivals, last, tagged, delay


def verify(state, schedule, ticks, known=None):
    expected = generic(state, schedule, ticks)
    assert expected == timestamps(state, schedule, ticks)
    if known is not None:
        assert expected == known
    result = direct(state, schedule, ticks)
    assert type(result) is tuple and all(type(v) is int for v in result)
    assert result == expected, (state, schedule, ticks, result, expected)


def validate(seed, ticks):
    job = generate(seed, ticks)
    assert type(job) is tuple and job == generate(seed, ticks)
    state, schedule, steps = job
    assert type(steps) is int and steps == ticks
    assert generate(seed, 10**15) == (state, schedule, 10**15)
    assert type(state) is tuple and len(state) == 6
    assert type(schedule) is tuple and 1 <= len(schedule) <= 10
    assert all(type(v) is int and 0 <= v <= 1_000_000 for v in state)
    captures = []
    for i, step in enumerate(schedule, 1):
        assert type(step) is tuple and len(step) == len(state)
        for row in step:
            assert type(row) is tuple and len(row) == len(state) + 1
            assert all(type(v) is int and abs(v) <= 1_000_000 for v in row)
        if step[0][-1]:
            captures.append(i)
    assert len(captures) == 2 and captures[-1] == len(schedule)
    assert 2 <= captures[0] < len(schedule) - captures[0] <= 6
    verify(*job)


def hand_example():
    # One event has waited a second. Three arrive now, two next second.
    # The first frame receives six events with 3 + 3*2 + 2*1 = 11 event-seconds.
    start = (2, 1, 1, 5, 9, 13)
    collect = ((1, 0, 0, 0, 0, 0, 0),
               (0, 1, 0, 0, 0, 0, 3),
               (0, 1, 1, 0, 0, 0, 3),
               (0, 0, 0, 1, 0, 0, 0),
               (0, 0, 0, 0, 1, 0, 0),
               (0, 0, 0, 0, 0, 1, 0))
    capture = ((1, 0, 0, 0, 0, 0, 1),
               (0, 0, 0, 0, 0, 0, 0),
               (0, 0, 0, 0, 0, 0, 0),
               (0, 1, 0, 0, 0, 0, 2),
               (0, 1, 0, 0, 1, 0, 2),
               (0, 1, 1, 0, 0, 1, 2))
    verify(start, (collect, capture), 0, start)
    verify(start, (collect, capture), 1, (2, 4, 5, 5, 9, 13))
    verify(start, (collect, capture), 2, (3, 0, 0, 6, 15, 24))
    verify(start, (collect, capture), 3, (3, 3, 3, 6, 15, 24))
    verify(start, (capture, collect), 2, (3, 3, 3, 3, 12, 17))


if __name__ == "__main__":
    hand_example()
    for seed in (0, 1, -1, 1 << 100, -(1 << 100)):
        state, schedule, _ = generate(seed, 0)
        for ticks in range(2 * len(schedule) + 1):
            validate(seed, ticks)
    rng = Random(517329)
    for _ in range(240):
        validate(rng.randint(-10**12, 10**12), rng.randint(0, 69))
    print("Passed hand example, period boundaries and 240 random jobs.")
