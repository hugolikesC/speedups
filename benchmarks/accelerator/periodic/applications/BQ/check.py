"""Check simultaneous updates, run order and paper accounting."""

import sys
from pathlib import Path
from random import Random

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import direct, generate


def literal(state, schedule, ticks):
    assert ticks <= 100
    position = 0
    for _ in range(ticks):
        fresh = []
        for row in schedule[position]:
            value = row[-1]
            for j, old in enumerate(state):
                value += old * row[j]
            fresh.append(value)
        state = tuple(fresh)
        position += 1
        if position == len(schedule):
            position = 0
    return state


def validate(job):
    assert type(job) is tuple and len(job) == 3
    state, schedule, ticks = job
    assert type(ticks) is int and 0 <= ticks <= 10**15
    assert type(state) is tuple and len(state) == 5
    assert all(type(v) is int and 0 <= v <= 1_000_000 for v in state)
    assert state[3] > state[4] > 0
    assert type(schedule) is tuple and 1 <= len(schedule) <= 10
    layouts = {}
    for step in schedule:
        assert type(step) is tuple and len(step) == 5
        for row in step:
            assert type(row) is tuple and len(row) == 6
            assert all(type(v) is int and 0 <= v <= 1_000_000 for v in row)
        a, b, units, paper, loss = step
        assert (a[:5], b[:5]) in (
            ((0, 0, 0, 0, 0), (0, 1, 0, 0, 0)),
            ((1, 0, 0, 0, 0), (0, 0, 0, 0, 0)),
        )
        assert a[-1] > 0 and b[-1] > 0 and a[-1] + b[-1] <= 470
        active = 0 if units[0] else 1
        assert step[active][active] == 0
        assert units[2:] == (1, 0, 0, 0)
        assert paper[2:5] == (0, 1, 0) and loss[2:5] == (0, 0, 1)
        assert 0 < paper[-1] == loss[-1] <= 1323
        assert all(row[1 - active] == 0 for row in (units, paper, loss))
        spec = units[active], paper[active], loss[active]
        assert 0 < spec[0] <= 6 and 0 < spec[2] < spec[1] <= 101
        assert layouts.setdefault(active, spec) == spec
    assert len(layouts) == 2

    # A repeat can contribute to a counter only once. This bound also
    # covers the affine offsets starting from zero and the unit columns.
    horizon = 10**15
    repeats = state[0] + state[1] + 470 * horizon
    assert (max(state) + 101 * repeats + 1323 * horizon).bit_length() <= 66
    return layouts


def check_balance(state, schedule, ticks, result, layouts):
    # Count serviced repeats from supply minus remaining orders, without
    # using the recurrence for the three reported production totals.
    cycles, tail = divmod(ticks, len(schedule))
    repeats = [state[i] - result[i] for i in range(2)]
    leaders = 0
    for i, step in enumerate(schedule):
        visits = cycles + int(i < tail)
        repeats[0] += visits * step[0][-1]
        repeats[1] += visits * step[1][-1]
        leaders += visits * step[3][-1]
    assert min(repeats) >= 0
    for field in range(3):
        expected = state[field + 2] + (leaders if field else 0)
        expected += sum(repeats[j] * layouts[j][field] for j in range(2))
        assert result[field + 2] == expected


def example():
    state = (3, 5, 20, 1000, 100)
    small = ((0, 0, 0, 0, 0, 4), (0, 1, 0, 0, 0, 2), (4, 0, 1, 0, 0, 0),
             (32, 0, 0, 1, 0, 100), (2, 0, 0, 0, 1, 100))
    wide = ((1, 0, 0, 0, 0, 1), (0, 0, 0, 0, 0, 3), (0, 2, 1, 0, 0, 0),
            (0, 70, 0, 1, 0, 80), (0, 5, 0, 0, 1, 80))
    # Three small repeats consume 196 mm. The following seven wide
    # repeats consume 570 mm. The next two runs each print five repeats.
    answers = (state, (4, 7, 32, 1196, 206), (5, 3, 46, 1766, 321),
               (4, 5, 66, 2026, 431), (5, 3, 76, 2456, 536))
    for n, expected in enumerate(answers):
        assert direct(state, (small, wide), n) == literal(state, (small, wide), n) == expected
    assert direct(state, (wide, small), 2) == (4, 5, 46, 1658, 313)


def main():
    example()
    rng = Random(51157)
    periods = set()
    for _ in range(288):
        seed = rng.randint(-(1 << 80), 1 << 80)
        ticks = rng.randrange(81)
        job = generate(seed, ticks)
        layouts = validate(job)
        state, schedule, requested = job
        assert requested == ticks and generate(seed, ticks) == job
        assert generate(seed, 0) == (state, schedule, 0)
        assert generate(seed, 10**15) == (state, schedule, 10**15)
        period = len(schedule)
        periods.add(period)
        for n in (0, 1, period - 1, period, period + 1, ticks):
            result = direct(state, schedule, n)
            assert type(result) is tuple and all(type(x) is int for x in result)
            assert result == literal(state, schedule, n), (seed, n)
            check_balance(state, schedule, n, result, layouts)
    assert periods == {2, 3, 4, 5, 6, 7, 8, 10}
    print("Verified 288 seeded schedules, both example orders and production balances.")


if __name__ == "__main__":
    main()
