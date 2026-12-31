"""Verify simultaneous updates, bill dates, balances and growth."""

from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import direct, generate


def simulate(state, schedule, ticks):
    for index in range(ticks):
        step = schedule[index % len(schedule)]
        state = tuple(row[-1] + sum(a * x for a, x in zip(row, state)) for row in step)
    return state


def fields(values, size):
    assert type(values) is tuple and len(values) == size
    assert all(type(v) is int and abs(v) <= 1000000 for v in values)


def check_structure(job):
    assert type(job) is tuple and len(job) == 3
    state, schedule, ticks = job
    fields(state, 5)
    assert type(ticks) is int and 0 <= ticks <= 10**15
    assert type(schedule) is tuple and len(schedule) == 8
    assert 0 <= state[1] < state[2] < state[0]
    deposit_rate = -schedule[4][3][1] - schedule[2][3][2] + 2
    for week, step in enumerate(schedule, 1):
        assert type(step) is tuple and len(step) == 5
        for row in step:
            fields(row, 6)
        km = step[0][-1]
        assert 690 <= km <= 1470
        assert step[0] == (1, 0, 0, 0, 0, km)
        care = week == 5
        tyres = week in (3, 7)
        assert step[1] == (step[0] if care else (0, 1, 0, 0, 0, 0))
        assert step[2] == (step[0] if tyres else (0, 0, 1, 0, 0, 0))
        rate, w, t, _, _, fixed = step[3]
        assert rate == -w - t
        assert (w < 0) == care and (t < 0) == tyres
        fee = fixed - rate * km
        if care:
            assert 4500 <= fee <= 8500
        elif tyres:
            assert 1000 <= fee <= 3000
        else:
            assert fee == 0
        assert tuple(a + b for a, b in zip(step[3], step[4])) == (
            0, 0, 0, 1, 1, deposit_rate * km
        )
    return deposit_rate


def check_growth(schedule):
    # Recover the period's linear part by evaluating its five basis columns.
    zero = (0,) * 5
    offset = simulate(zero, schedule, 8)

    def linear(vector):
        return tuple(x - y for x, y in zip(simulate(vector, schedule, 8), offset))

    for i in range(5):
        basis = tuple(int(i == j) for j in range(5))
        col = linear(basis)
        assert linear(col) == col
    # Every later period adds this same change, even for a giant horizon.
    drift = linear(offset)
    km = sum(step[0][-1] for step in schedule)
    assert drift[:3] == (km, km, km)
    assert all((abs(x) + 10**15 * abs(dx)).bit_length() < 80
               for x, dx in zip(offset, drift))


def hand_example():
    # A short illustrative plan. The first tyre invoice is 300 + 2*190.
    # The workshop invoice is 500 + 4*400. Each kilometre deposits ten cents.
    state = (1000, 800, 950, 7000, 5000)
    keep_w = (0, 1, 0, 0, 0, 0)
    keep_t = (0, 0, 1, 0, 0, 0)
    schedule = (
        ((1, 0, 0, 0, 0, 100), keep_w, keep_t,
         (0, 0, 0, 1, 0, 0), (0, 0, 0, 0, 1, 1000)),
        ((1, 0, 0, 0, 0, 40), keep_w, (1, 0, 0, 0, 0, 40),
         (2, 0, -2, 1, 0, 380), (-2, 0, 2, 0, 1, 20)),
        ((1, 0, 0, 0, 0, 60), (1, 0, 0, 0, 0, 60), keep_t,
         (4, -4, 0, 1, 0, 740), (-4, 4, 0, 0, 1, -140)),
    )
    expected = (
        state,
        (1100, 800, 950, 7000, 6000),
        (1140, 800, 1140, 7680, 5720),
        (1200, 1200, 1140, 9780, 4220),
        (1300, 1200, 1140, 9780, 5220),
        (1340, 1200, 1340, 10480, 4920),
    )
    for ticks, target in enumerate(expected):
        assert direct(state, schedule, ticks) == simulate(state, schedule, ticks) == target


def main():
    hand_example()
    rng = Random(18761)
    for i in range(240):
        seed = rng.randrange(-(2**80), 2**80)
        ticks = rng.randrange(73)
        job = generate(seed, ticks)
        assert job == generate(seed, ticks)
        assert job[:2] == generate(seed, 10**15)[:2]
        assert job[2] == ticks
        deposit = check_structure(job)
        state, schedule, _ = job
        if i < 12:
            check_growth(schedule)
        result = direct(*job)
        assert type(result) is tuple and all(type(x) is int for x in result)
        assert result == simulate(*job)
        distance = result[0] - state[0]
        assert result[3] + result[4] == state[3] + state[4] + distance * deposit
    for seed in (0, 1, 2, -5):
        for tick in range(18):
            job = generate(seed, tick)
            assert direct(*job) == simulate(*job)
    print("240 seeded cases, 72 phase checks, hand invoices and period growth checks passed.")


if __name__ == "__main__":
    main()
