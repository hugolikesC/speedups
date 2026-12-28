"""Standalone differential and workload checks."""

from random import Random

from workload import cases, special


LIMIT = 10**12


def compare(spec, requests):
    initial, k = spec
    scores = list(initial)
    engine = special(spec)
    saved = []
    for request in requests:
        for i, score in request:
            scores[i] = score
        # Start with ascending IDs on every call. Stable sorting breaks ties.
        order = sorted(range(len(scores)), key=scores.__getitem__, reverse=True)
        expected = tuple(order[:k])
        answer = engine.apply(request)
        assert type(answer) is tuple and all(type(i) is int for i in answer)
        assert answer == expected
        saved.append((answer, expected))
    del engine
    assert all(answer == expected for answer, expected in saved)
    return [answer for answer, _ in saved]


def check_case(seed):
    data = cases(seed)
    assert list(data) == ["video-charts"] and cases(seed) == data
    spec, requests = data["video-charts"]
    initial, k = spec
    n = len(initial)
    assert type(initial) is tuple and 2048 <= n <= 12288
    assert all(type(v) is int and abs(v) <= LIMIT for v in initial)
    assert type(k) is int and 1 <= k <= min(1024, n)
    assert type(requests) is list and 64 <= len(requests) <= 100
    assert requests[0] == ()
    total = sum(map(len, requests))
    assert 0 < total <= 160000

    answers = compare(spec, requests)
    scores = list(initial)
    winners = set(answers[0])
    hits = 0
    directions = set()
    turnover = tied = False
    for batch, answer in zip(requests, answers):
        assert type(batch) is tuple and len({i for i, _ in batch}) == len(batch)
        # At most the last edit can be outside the contiguous episode run.
        for offset, pair in enumerate(batch):
            assert type(pair) is tuple
            i, score = pair
            assert type(i) is int and 0 <= i < n
            assert type(score) is int and abs(score) <= LIMIT
            if offset < len(batch) - 1:
                start = batch[0][0]
                assert i == start + offset and i // 32 == start // 32
            hits += i in winners
            directions.add((score > scores[i]) - (score < scores[i]))
            scores[i] = score
        turnover |= winners != set(answer)
        winners = set(answer)
        cutoff = scores[answer[-1]]
        tied |= scores.count(cutoff) > sum(scores[i] == cutoff for i in answer)
    assert directions == {-1, 0, 1} and turnover and tied
    assert hits < total and 5 * hits >= 4 * total
    return n, tuple(map(len, requests))


def check_edges():
    compare(((0,), 1), [(), ((0, -LIMIT),), ((0, LIMIT),), ((0, LIMIT),)])
    # Promote past a tied cutoff twice, then demote the whole retained set.
    spec = ((0,) * 12, 2)
    drop = tuple((i, -1) for i in (*range(8), 10, 11))
    answers = compare(spec, [((11, 1),), ((10, 1),), drop, ()])
    assert answers == [(11, 0), (10, 11), (8, 9), (8, 9)]

    a, b = special(spec), special(spec)
    old = a.apply(((11, 1),))
    assert b.apply(((8, 1),)) == (8, 0)
    assert a.apply(((10, 1),)) == (10, 11)
    assert b.apply(((8, -1),)) == (0, 1)
    del a, b
    assert old == (11, 0)


def stress(seed):
    draw = Random(seed).random
    values = (-LIMIT, -3, -1, 0, 0, 1, 3, LIMIT)
    for n, k in ((16, 16), (32, 1), (65, 9), (257, 96)):
        spec = ((0,) * n, k)
        requests = []
        for t in range(120):
            width = (0, 1, 3, k, n // 2, n)[t % 6]
            start = int(draw() * n)
            requests.append(tuple(
                ((start - j) % n, values[int(draw() * len(values))])
                for j in range(width)
            ))
        compare(spec, requests)


def main():
    check_edges()
    n1, shapes1 = check_case(1)
    n2, shapes2 = check_case(2)
    assert n1 != n2 and shapes1 != shapes2
    for seed in (1, 2):
        stress(seed)
    print("Video chart checks passed.")


if __name__ == "__main__":
    main()
