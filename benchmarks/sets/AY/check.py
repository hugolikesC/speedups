"""Standalone differential and workload checks."""

from random import Random

from workload import cases, special


LIMIT = 10**12


def replay(spec, requests, sample=False):
    initial, k = spec
    n = len(initial)
    assert type(initial) is tuple and type(k) is int and 1 <= k <= n
    assert all(type(x) is int and abs(x) <= LIMIT for x in initial)
    if sample:
        assert 2048 <= n <= 12288 and k <= 1024
        assert type(requests) is list and 64 <= len(requests) <= 100
        assert sum(map(len, requests)) <= 160_000

    board = special(spec)
    state = list(initial)
    ids = range(n)
    order = sorted(ids, key=state.__getitem__, reverse=True)
    saved = []
    small = near = mass = 0
    changed = tied = False
    for batch in requests:
        assert type(batch) is tuple
        assert all(type(pair) is tuple and len(pair) == 2 for pair in batch)
        assert len({i for i, _ in batch}) == len(batch)
        if 1 <= len(batch) <= 5:
            small += 1
            front = set(order[:k])
            near += any(i in front for i, _ in batch)
        if len(batch) >= n // 8:
            mass += 1
        for i, value in batch:
            assert type(i) is int and 0 <= i < n
            assert type(value) is int and abs(value) <= LIMIT
            changed |= state[i] != value
            state[i] = value
        # Stable sort in ID order is the independent reference.
        order = sorted(ids, key=state.__getitem__, reverse=True)
        tied |= k < n and state[order[k - 1]] == state[order[k]]
        result = board.apply(batch)
        expected = tuple(order[:k])
        assert type(result) is tuple and all(type(i) is int for i in result)
        assert result == expected
        saved.append((result, expected))
    del board
    assert all(result == expected for result, expected in saved)
    if sample:
        assert () in requests and changed and tied
        assert 2 * small > len(requests) and 2 * near > small
        assert 1 <= mass <= 5


def interleave():
    spec = ((7,) * 8, 2)
    a, b = special(spec), special(spec)
    saved = a.apply(((0, 6), (1, 6), (2, 6), (3, 6), (6, 8), (7, 8)))
    assert b.apply(()) == (0, 1)
    assert a.apply(((4, 8), (5, 8), (2, 8))) == (2, 4)
    assert b.apply(((1, -LIMIT), (3, LIMIT))) == (3, 0)
    assert a.apply(((2, 5), (4, 5), (5, 5))) == (6, 7)
    assert b.apply(()) == (3, 0)
    del a, b
    assert saved == (6, 7)


def stress(seed):
    random = Random(seed).random
    values = (-LIMIT, -1, 0, 0, 1, LIMIT)
    for n, k in ((1, 1), (19, 1), (97, 9), (97, 48), (97, 97)):
        requests = [(), ((0, 0),)]
        for t in range(96):
            fraction = (0.03, 0.2, 0.6, 1.0)[t % 4]
            requests.append(tuple((i, values[int(random() * len(values))])
                                  for i in reversed(range(n)) if random() < fraction))
        requests.append(tuple((i, -LIMIT) for i in range(n)))
        replay(((0,) * n, k), requests)


def main():
    interleave()
    shapes = []
    for seed in (1, 2):
        data = cases(seed)
        assert type(data) is dict and list(data) == ["transit-delays"]
        assert data == cases(seed)
        assert type(data["transit-delays"]) is tuple
        spec, requests = data["transit-delays"]
        assert type(spec) is tuple
        replay(spec, requests, sample=True)
        shapes.append(tuple(map(len, requests)))
        stress(seed)
    assert shapes[0] != shapes[1]
    print("OK")


if __name__ == "__main__":
    main()
