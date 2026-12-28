"""Standalone checks for quiz standings."""

from random import Random

from workload import cases, special


def replay(spec, requests):
    initial, k = spec
    scores = list(initial)
    engine = special(spec)
    history = []
    for request in requests:
        ids = set()
        assert type(request) is tuple
        for pair in request:
            assert type(pair) is tuple
            i, value = pair
            assert type(i) is int and 0 <= i < len(scores) and i not in ids
            assert type(value) is int and abs(value) <= 10**12
            ids.add(i)
            scores[i] = value
        want = tuple(sorted(range(len(scores)), key=lambda i: (-scores[i], i))[:k])
        got = engine.apply(request)
        assert type(got) is tuple and all(type(i) is int for i in got)
        assert got == want, (request, got, want)
        history.append((got, want))
    del engine
    assert all(reply == expected for reply, expected in history)
    return len({reply for reply, _ in history})


def sample(seed):
    data = cases(seed)
    assert data == cases(seed)
    assert list(data) == ["quiz-standings"]
    spec, requests = data["quiz-standings"]
    initial, k = spec
    assert type(spec) is tuple and type(initial) is tuple
    assert 2048 <= len(initial) <= 12288 and 1 <= k <= 1024
    assert all(type(x) is int and 0 <= x <= 24 for x in initial)
    assert len(set(initial)) < len(initial)
    assert type(requests) is list and 64 <= len(requests) <= 100
    assert requests.count(()) > len(requests) // 2
    assert 0 < sum(map(len, requests)) <= 160000
    assert replay(spec, requests) > 1


def stress(seed):
    rng = Random(seed)
    n = 97
    ids = list(range(n))
    scores = (-10**12, -1, 0, 1, 1, 2, 24, 10**12)
    requests = []
    for t in range(120):
        batch = []
        for j in range((0, 1, 3, 7, n // 2, n)[t % 6]):
            p = j + int(rng.random() * (n - j))
            ids[p], ids[j] = ids[j], ids[p]
            batch.append((ids[j], scores[int(rng.random() * len(scores))]))
        requests.append(tuple(batch))
    for k in (1, 8, n):
        replay(((0,) * n, k), requests)


def edges():
    replay(((0,), 1), [(), ((0, 0),), ((0, -10**12),), (), ((0, 10**12),)])
    spec = ((7, 9, 7, 8, 8), 2)
    replay(spec, [(), ((3, 8),), ((0, 8),), ((1, 8), (0, 9)), ((1, -2),), ()])
    a, b = special(spec), special(spec)
    saved = a.apply(((4, 10),))
    assert b.apply(()) == (1, 3)
    assert b.apply(((2, 11),)) == (2, 1)
    assert a.apply(()) == (4, 1)
    del a, b
    assert saved == (4, 1)

    # Fill the reserve without changing winners, then displace the whole pool.
    replay(((9, 8) + (2,) * 16 + (0,) * 62, 2), [
        tuple((i, 5) for i in range(18, 80)),
        ((79, 6),),
        ((0, 4), (1, 4)),
        tuple((i, -1) for i in range(18, 80)),
        ((0, 1), (1, 1)),
        (),
    ])


if __name__ == "__main__":
    edges()
    for seed in (1, 2):
        sample(seed)
        stress(seed)
    print("Quiz standings checks passed.")
