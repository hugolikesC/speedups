"""Independent checks for the launch demand report."""

import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
from workload import direct, generate


def validate(seed, n, horizon):
    result = generate(seed, n, horizon)
    assert type(result) is tuple and len(result) == 2
    assert result == generate(seed, n, horizon)
    h, events = result
    assert type(h) is int and h == horizon
    assert type(events) is tuple and len(events) == n
    for event in events:
        assert type(event) is tuple and len(event) == 3
        assert all(type(value) is int for value in event)
        a, b, load = event
        assert 0 <= a <= b <= h and (h == 0 or a < b)
        assert -1000000 <= load <= 1000000 and (load == 1 or load < 0)
    if n:
        assert any(v > 0 for _, _, v in events)
    if n > 1:
        assert any(v < 0 for _, _, v in events)
    return events


def compare(horizon, events):
    assert horizon <= 481
    oracle = {}
    for t in range(horizon):
        occupied = sum(v for a, b, v in events if a <= t < b)
        oracle[occupied] = oracle.get(occupied, 0) + 1
    answer = direct(horizon, events)
    assert type(answer) is tuple and answer == tuple(sorted(oracle.items()))
    for pair in answer:
        assert type(pair) is tuple and len(pair) == 2
        assert type(pair[0]) is int and type(pair[1]) is int and pair[1] > 0
    assert sum(d for _, d in answer) == horizon
    assert sum(v*d for v, d in answer) == sum((b-a)*w for a, b, w in events)
    return answer


def check():
    # Two seats, three calls and a one-minute transfer. The successive
    # balances are 0, -2, -1, 0, 1, 2, 0, -1, -2, -2, 0 and 0.
    hand = ((1, 10, -2), (2, 7, 1), (3, 6, 1), (4, 8, 1), (5, 6, 1))
    assert compare(12, hand) == ((-2, 3), (-1, 2), (0, 5), (1, 1), (2, 1))
    assert compare(5, ((0, 3, -1), (3, 5, -1), (0, 5, 1), (4, 4, 1))) == ((0, 5),)
    assert compare(3, ((0, 2, 1), (0, 2, 1))) == ((0, 1), (2, 2))

    trials = 0
    for seed in (-701, 0, 19, 8823, 2**57):
        for n in (0, 1, 2, 6, 23, 24, 47, 48, 71, 72, 173):
            for h in (0, 1, 2, 7, 29, 92):
                events = validate(seed, n, h)
                compare(h, events)
                trials += 1
    for h in (479, 480, 481):
        events = validate(629, 600, h)
        assert compare(h, events) == compare(h, tuple(reversed(events)))

    # The long horizon is never passed to the minute-indexed reference.
    h = 10**15
    validate(2, 0, h)
    validate(3, 1, h)
    batch = validate(8, 4096, h)
    assert batch != validate(9, 4096, h)
    assert len({a // (h // 5) for a, _, _ in batch}) >= 4
    assert len({v for _, _, v in batch}) > 4
    assert all(0 < a < b < h for a, b, _ in batch)
    print(trials, "tiny cases passed along with hand, boundary and generation checks")


if __name__ == "__main__":
    check()
