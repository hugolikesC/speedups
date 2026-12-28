"""Standalone differential checks for the hottest-device workload."""

import random

from workload import cases, special


LIMIT = 10**12


def generated(seed):
    samples = cases(seed)
    assert samples == cases(seed) and list(samples) == ["hottest-device"]
    spec, requests = samples["hottest-device"]
    initial, k = spec
    assert type(spec) is tuple and type(initial) is tuple
    assert type(k) is int and k == 1 and 2048 <= len(initial) <= 12288
    assert all(type(x) is int and abs(x) <= LIMIT for x in initial)
    assert type(requests) is list and 64 <= len(requests) <= 100
    assert () in requests and 0 < sum(map(len, requests)) <= 160000
    for batch in requests:
        assert type(batch) is tuple
        assert len({i for i, _ in batch}) == len(batch)
        for pair in batch:
            i, value = pair
            assert type(pair) is tuple and type(i) is int and 0 <= i < len(initial)
            assert type(value) is int and abs(value) <= LIMIT
    # A smaller ID catches the leader and then falls back.
    a, b = requests[1][0][0], initial.index(max(initial))
    assert a < b and initial[a] < requests[1][0][1] == initial[b]
    assert requests[2] == ((a, initial[a]),)
    return spec, requests


def stress(seed):
    draw = random.Random(seed).random
    levels = (-LIMIT, -8, -4, -1, 0, 1, 4, 5, LIMIT)
    n = 65
    batches = []
    for t in range(240):
        if t % 17 == 0:
            # Empty the candidate list, refill it, and create a fleet-wide tie.
            batches.append(tuple((i, -LIMIT + 240 - t) for i in reversed(range(n))))
        else:
            batches.append(tuple((i, levels[int(draw() * len(levels))])
                                 for i in range(n) if draw() < 0.25))
    return ((0,) * n, 1), batches


def replay(*samples):
    active = [(special(spec), list(spec[0]), requests) for spec, requests in samples]
    saved = []
    for t in range(max(len(requests) for _, requests in samples)):
        for engine, scores, requests in active:
            if t >= len(requests):
                continue
            batch = requests[t]
            for i, value in batch:
                scores[i] = value
            expected = (min(range(len(scores)), key=lambda i: (-scores[i], i)),)
            answer = engine.apply(batch)
            assert type(answer) is tuple and answer == expected and type(answer[0]) is int
            saved.append((answer, expected))
    return saved


def main():
    first, second = generated(1), generated(2)
    assert first[0] != second[0] and list(map(len, first[1])) != list(map(len, second[1]))
    solo = (((7,), 1), [(), ((0, 7),), ((0, -LIMIT),), ((0, LIMIT),), ()])
    spec = ((5, 10, 9, 9, 6, 5), 1)
    changes = [(), ((1, 8),), ((0, 9), (2, 5)), ((0, 4), (3, 3)),
               ((4, 5), (1, 6)), ((5, 7),), ((0, 7),), ((1, 7),), ()]
    reverse = [tuple(reversed(batch)) for batch in changes]
    saved = replay(first, second, solo, (spec, changes), (spec, reverse),
                   stress(1), stress(2))
    # Only the replies and reference answers survive the replay.
    assert all(answer == expected for answer, expected in saved)
    print("hottest-device checks passed")


if __name__ == "__main__":
    main()
