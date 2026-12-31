"""Check the simultaneous matrices against daily work and individual trays."""

from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import direct, generate


def generic(state, schedule, ticks):
    """Apply every row to the same opening state."""
    for day in range(ticks):
        step = schedule[day % len(schedule)]
        state = tuple(row[-1] + sum(c * v for c, v in zip(row[:-1], state))
                      for row in step)
    return state


def unpack(count, total_age, base):
    """Reconstruct one group of trays at two consecutive possible ages."""
    older = total_age - base * count
    assert 0 <= older <= count
    return [base] * (count - older) + [base + 1] * older


def trays(state, schedule, ticks):
    """Simulate physical movements using lists of individual ages."""
    k, q, u, v, shipped, elapsed, labor = state
    kits = unpack(k, u, 1)
    queue = unpack(q, v, 2)
    for day in range(ticks):
        step = schedule[day % len(schedule)]
        assembly, inspection = step[6][:2]
        before_count = len(kits) + len(queue) + shipped
        before_days = sum(kits) + sum(queue) + elapsed
        opening = len(kits) + len(queue)
        assert len(kits) * assembly <= 360
        assert len(queue) * inspection <= 270
        kits = [age + 1 for age in kits]
        queue = [age + 1 for age in queue]
        labor += step[6][-1]
        # Inspect the opening queue before receiving today's assembly.
        if inspection:
            labor += inspection * len(queue)
            shipped += len(queue)
            elapsed += sum(queue)
            queue.clear()
        if assembly:
            labor += assembly * len(kits)
            queue.extend(kits)
            kits.clear()
        incoming, age = step[0][-1], step[2][-1]
        kits.extend(unpack(incoming, age, 1))
        assert len(kits) + len(queue) + shipped == before_count + incoming
        assert sum(kits) + sum(queue) + elapsed == before_days + opening + age
        assert len(kits) <= 20 and len(queue) <= 30
        assert all(1 <= a <= 5 for a in kits + queue)
    return len(kits), len(queue), sum(kits), sum(queue), shipped, elapsed, labor


def validate(seed, ticks):
    args = generate(seed, ticks)
    assert type(args) is tuple and len(args) == 3
    state, schedule, count = args
    assert type(count) is int and count == ticks
    assert args == generate(seed, ticks)
    # A changed horizon must never alter the opening balance or day plan.
    assert generate(seed, 10**15) == (state, schedule, 10**15)
    assert type(state) is tuple and len(state) == 7
    assert all(type(v) is int and abs(v) <= 1_000_000 for v in state)
    assert type(schedule) is tuple and 5 <= len(schedule) <= 9
    pauses_a, pauses_i = [], []
    for day, step in enumerate(schedule):
        assert type(step) is tuple and len(step) == len(state)
        for row in step:
            assert type(row) is tuple and len(row) == len(state) + 1
            assert all(type(c) is int and abs(c) <= 1_000_000 for c in row)
        assembly, inspection = step[6][:2]
        assert assembly or inspection
        assert 5 <= step[0][-1] <= 10
        if not assembly:
            pauses_a.append(day)
        if not inspection:
            pauses_i.append(day)
        assert (step[6][-1] > 0) == (not assembly or not inspection)
    assert len(pauses_a) == len(pauses_i) == 1
    assert 2 <= (pauses_i[0] - pauses_a[0]) % len(schedule) <= len(schedule) - 2
    answer = direct(*args)
    assert type(answer) is tuple and all(type(v) is int for v in answer)
    assert answer == generic(*args) == trays(*args), (seed, ticks, answer)
    # Every opening tray leaves during one roster. After that the buffers
    # repeat and each subsequent roster reports the same additions.
    n = len(schedule)
    once = generic(state, schedule, n)
    twice = generic(once, schedule, n)
    thrice = generic(twice, schedule, n)
    assert once[:4] == twice[:4] == thrice[:4]
    assert twice[4] - once[4] == sum(step[0][-1] for step in schedule)
    assert all(c - b == b - a for a, b, c in zip(once, twice, thrice))
    return len(schedule)


def hand_example():
    # Day one holds seven trays for inspection while assembly adds five.
    # Their combined age is (17 + 7) + (7 + 5) = 36 tray-days. On day
    # two all twelve leave with 48 tray-days. The roster restarts on day six.
    expected = (
        (5, 7, 7, 17, 31, 113, 925),
        (7, 12, 13, 36, 31, 113, 1190),
        (6, 7, 6, 20, 43, 161, 1417),
        (13, 0, 19, 0, 50, 188, 1660),
        (10, 13, 19, 32, 50, 188, 1881),
        (7, 10, 10, 29, 63, 233, 2168),
        (7, 17, 13, 56, 63, 233, 2467),
        (6, 7, 6, 20, 80, 306, 2739),
    )
    for t, row in enumerate(expected):
        args = generate(1, t)
        assert len(args[1]) == 5
        assert direct(*args) == generic(*args) == trays(*args) == row
    # An extra one-day kit needs assembly and inspection. An extra
    # two-day assembled tray needs only inspection. Both leave on day two.
    for opening, extra in (
        ((6, 7, 8, 17, 31, 113, 925), (0, 0, 0, 0, 1, 3, 26)),
        ((5, 8, 7, 19, 31, 113, 925), (0, 0, 0, 0, 1, 4, 9)),
    ):
        roster = generate(1, 5)[1]
        target = tuple(x + y for x, y in zip(expected[5], extra))
        for model in (direct, generic, trays):
            assert model(opening, roster, 5) == target


def main():
    hand_example()
    rng = Random(300719)
    lengths = set()
    for trial in range(252):
        seed = rng.randrange(-(1 << 80), 1 << 80)
        length = len(generate(seed, 0)[1])
        ticks = (0, 1, length - 1, length, length + 1, 2 * length,
                 3 * length - 1, rng.randrange(2, 55), rng.randrange(2, 55))[trial % 9]
        lengths.add(validate(seed, ticks))
    assert lengths == set(range(5, 10))
    for seed in (None, 0, -1, 1 << 1000, -(1 << 1000) - 17, "shift", b"trays"):
        validate(seed, 49)
    print("Passed 252 random jobs, seven extra seeds, eight hand-calculated states"
          " and two independent buffer changes.")


if __name__ == "__main__":
    main()
