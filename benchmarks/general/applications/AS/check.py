"""Differential checks against a complete stable sort after every update."""

from random import Random

from workload import cases, special


_LIMIT = 10**12


def _validate(initial, k, batches):
    n = len(initial)
    assert type(initial) is tuple and 256 <= n <= 8192
    assert type(k) is int and 1 <= k <= n
    assert all(type(s) is int and abs(s) <= _LIMIT for s in initial)
    assert type(batches) is tuple and 4 <= len(batches) <= 64
    assert n * len(batches) <= 240000 and k * len(batches) <= 80000
    assert sum(map(len, batches)) <= 60000
    for batch in batches:
        assert type(batch) is tuple
        seen = set()
        for pair in batch:
            assert type(pair) is tuple and len(pair) == 2
            i, value = pair
            assert type(i) is int and 0 <= i < n and i not in seen
            assert type(value) is int and abs(value) <= _LIMIT
            seen.add(i)


def _step(board, scores, k, batch):
    for i, value in batch:
        scores[i] = value
    expected = tuple(sorted(range(len(scores)), key=lambda i: -scores[i])[:k])
    result = board.apply(batch)
    assert type(result) is tuple and len(result) == k
    assert all(type(i) is int for i in result)
    assert result == expected, (k, batch, result, expected)
    return result, expected


def _replay(initial, k, batches):
    _validate(initial, k, batches)
    a, b = special(initial, k), special(initial, k)
    left, right = list(initial), list(initial)
    saved = []
    for forward, backward in zip(batches, reversed(batches)):
        saved.append(_step(a, left, k, forward))
        saved.append(_step(b, right, k, backward[::-1]))
    del a, b
    assert all(reply == reference for reply, reference in saved)


def _edges():
    # Change the boundary ID first. Replacement ties can come from either side.
    tied = (15,) * 256
    batches = (
        (), ((3, 14), (5, 16)), ((5, 15), (3, 15)),
        ((0, 10),), ((0, 15), (1, 14)), ((1, 15),),
        ((4, 15), (100, 15)), ((255, _LIMIT), (0, -_LIMIT)),
        tuple((i, -i) for i in range(255, -1, -1)), (),
        tuple((i, _LIMIT) for i in range(256)),
        tuple((i, -_LIMIT) for i in range(256)), (),
    )
    for k in (1, 4, 64, 65, 256):
        _replay(tied, k, batches)
    n = 8192
    initial = tuple(i % 17 - 12 for i in range(n))
    _replay(initial, n, ((), ((n - 1, _LIMIT),), tuple(enumerate(initial)), ()))


def _mixed(seed):
    draw = Random(seed).random
    n = 287
    levels = (-_LIMIT, -100, 0, 14, 15, 16, 100, _LIMIT)

    def value():
        return levels[int(draw() * len(levels))]

    initial = tuple(value() for _ in range(n))
    batches = []
    for step in range(56):
        pool = list(range(n))
        size = (0, 1, 3, 35, 36, 7, n, 5)[step % 8]
        batches.append(tuple((pool.pop(int(draw() * len(pool))), value())
                             for _ in range(size)))
    for k in (1, 23, 71, 72, n - 1):
        _replay(initial, k, tuple(batches))


def main():
    _edges()
    previous = None
    for seed in (1, 2):
        _mixed(seed)
        generated = cases(seed)
        assert type(generated) is dict and len(generated) == 1
        assert generated == cases(seed)
        name, payload = next(iter(generated.items()))
        assert type(name) is str and name.isascii() and 1 <= len(name) <= 60
        assert all(c.isalnum() or c in " -" for c in name)
        assert type(payload) is tuple and len(payload) == 3
        if previous is not None:
            assert name in previous and previous[name] != payload
        previous = generated
        _replay(*payload)
        initial, k, batches = payload
        assert len(batches) == 45
        concentrated = 0
        for offset in range(0, 45, 9):
            day = batches[offset:offset + 9]
            assert len(day[0]) == len(initial) and () in day[2:7]
            assert sorted(i for batch in day[7:] for i, _ in batch) == list(range(len(initial)))
            concentrated += sum(len(day[i]) for i in (0, 1, 7, 8))
        total = sum(map(len, batches))
        assert concentrated > total // 2
        print(seed, "stops, width, batches, opening and closing pairs, total pairs",
              len(initial), k, len(batches), concentrated, total)
    print("ok")


if __name__ == "__main__":
    main()
