"""Verify the pallet manifest against simultaneous affine updates."""

import sys
from pathlib import Path
from random import Random

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import direct, generate


def simulate(state, schedule, ticks):
    for t in range(ticks):
        step = schedule[t % len(schedule)]
        state = tuple(row[-1] + sum(row[j] * x for j, x in enumerate(state))
                      for row in step)
    return state


def example():
    # Store one orders 20 cases at 1000 and 30 at 1200 plus 500 cents.
    # Store two orders 18 at 1500 and 24 at 1400 plus 600 cents.
    def stage(feed, price):
        return ((0, 0, 0, 0, 0, 0, feed), (1, 0, 0, 0, 0, 0, 0),
                (0, 1, 1, 0, 0, 0, 0), (0, price, 0, 1, 0, 0, 0),
                (0, 0, 0, 0, 1, 0, 0), (0, 0, 0, 0, 0, 1, 0))

    def ship(feed, price, fee):
        return ((0, 0, 0, 0, 0, 0, feed), (1, 0, 0, 0, 0, 0, 0),
                (0, 0, 0, 0, 0, 0, 0), (0, 0, 0, 0, 0, 0, 0),
                (0, 1, 1, 0, 1, 0, 0), (0, price, 0, 1, 0, 1, fee))

    steps = (stage(18, 1000), ship(24, 1200, 500),
             stage(20, 1500), ship(30, 1400, 600))
    expected = (
        (30, 20, 0, 0, 0, 0),
        (18, 30, 20, 20000, 0, 0),
        (24, 18, 0, 0, 50, 56500),
        (20, 24, 18, 27000, 50, 56500),
        (30, 20, 0, 0, 92, 117700),
        (18, 30, 20, 20000, 92, 117700),
        (24, 18, 0, 0, 142, 174200),
    )
    for t, answer in enumerate(expected):
        assert simulate(expected[0], steps, t) == answer
        assert direct(expected[0], steps, t) == answer


def vector(row, length):
    assert type(row) is tuple and len(row) == length
    assert all(type(x) is int and abs(x) <= 1_000_000 for x in row)


def verify(seed, ticks):
    job = generate(seed, ticks)
    assert type(job) is tuple and job == generate(seed, ticks)
    state, schedule, requested = job
    assert type(requested) is int and requested == ticks
    assert generate(seed, 10**15) == (state, schedule, 10**15)
    vector(state, 6)
    p = len(schedule)
    assert type(schedule) is tuple and 4 <= p <= 9
    for step in schedule:
        assert type(step) is tuple and len(step) == 6
        for row in step:
            vector(row, 7)

    # Reconstruct each departing load from the feed two positions earlier.
    loads = [schedule[i-2][0][-1] for i in range(p)]
    assert state[:2] == (loads[1], loads[0])
    ends = [i for i, step in enumerate(schedule) if step[5][-1]]
    assert 2 <= len(ends) <= 3
    assert all((end - ends[i-1]) % p in (2, 3) for i, end in enumerate(ends))
    period_bill = 0
    for i, step in enumerate(schedule):
        price = step[5][1] if i in ends else step[3][1]
        assert 900 <= price <= 2500
        period_bill += loads[i] * price + step[5][-1]
    full = (*state[:4], state[4] + sum(loads), state[5] + period_bill)
    assert simulate(state, schedule, p) == direct(state, schedule, p) == full

    # Cover the first partial order, both sides of the wrap and a random stop.
    for t in (0, 1, 2, p-1, p+1, 2*p, ticks):
        answer = direct(state, schedule, t)
        assert type(answer) is tuple and all(type(x) is int for x in answer)
        assert answer == simulate(state, schedule, t), (seed, t, answer)
    assert generate(seed, ticks) == job
    return p, bool(state[2])


def main():
    example()
    rng = Random(3281)
    coverage = {verify(rng.randint(-10**12, 10**12), rng.randint(0, 64))
                for _ in range(256)}
    assert {p for p, _ in coverage} == {4, 5, 6, 7, 8, 9}
    assert {partial for _, partial in coverage} == {False, True}
    for seed in (0, -1, 2**166 + 11):
        verify(seed, 23)
    print("Passed 256 random jobs, three additional seeds and seven hand-calculated states.")


if __name__ == "__main__":
    main()
