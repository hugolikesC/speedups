"""Deterministic differential checks. Run with python3 -B check.py."""

from random import Random

from workload import cases, special


_MIN = -(10**12)
_MAX = 10**12


def _compare(engine, scores, k, batch, saved):
    for i, score in batch:
        scores[i] = score
    order = sorted(range(len(scores)), key=lambda i: (-scores[i], i))
    expected = tuple(order[:k])
    answer = engine.apply(batch)
    assert type(answer) is tuple and all(type(i) is int for i in answer)
    assert answer == expected
    saved.append((answer, expected))
    return order


def _edges():
    # Interleave a partial dispatch list and a full one over the same input.
    initial = (7, 7, 7, 7, 1, _MIN)
    a, b = special((initial, 3)), special((initial, 6))
    left, right = list(initial), list(initial)
    saved = []
    batches = [
        (), ((0, _MIN),), ((0, 7), (4, 7)), ((1, 7),),
        tuple((i, _MIN) for i in reversed(range(6))),
        ((5, 1),), ((1, -5), (2, -4)), ((1, -2),),
        ((3, _MAX), (4, 80), (0, 80)), ((3, 33),),
        ((3, 80), (0, 32), (1, 0)), (),
    ]
    for batch in batches:
        _compare(a, left, 3, batch, saved)
        _compare(b, right, 6, tuple(reversed(batch[1:])), saved)
    del a, b
    assert all(answer == expected for answer, expected in saved)


def _stress(seed):
    draw = Random(seed).random
    choices = (_MIN, _MIN + 1, -2, 0, 1, 2, 2, 31, 32, 33, 34, _MAX)
    for n, k in ((1, 1), (45, 1), (45, 23), (45, 45), (521, 512)):
        scores = [int(draw() * 32) + 1 for _ in range(n)]
        engine = special((tuple(scores), k))
        saved = []
        for step in range(64):
            count = n if step % 7 == 0 else int(draw() * (n + 1))
            start = int(draw() * n)
            batch = tuple(((start - j) % n, choices[int(draw() * len(choices))])
                          for j in range(count))
            _compare(engine, scores, k, batch, saved)
        del engine
        assert all(answer == expected for answer, expected in saved)


def _generated(seed):
    sample = cases(seed)
    assert type(sample) is dict and list(sample) == ["dispatch-queue"]
    assert sample == cases(seed)
    spec, requests = sample["dispatch-queue"]
    initial, k = spec
    n = len(initial)
    assert type(spec) is tuple and type(initial) is tuple
    assert 2048 <= n <= 12288 and type(k) is int and 512 <= k <= min(n, 1024)
    assert all(type(s) is int and (s == _MIN or 1 <= s <= 32) for s in initial)
    assert type(requests) is list and 64 <= len(requests) <= 100 and () in requests
    assert sum(map(len, requests)) <= 160_000

    scores = list(initial)
    engine = special(spec)
    saved = []
    removed = refilled = tied = False
    for batch in requests:
        assert type(batch) is tuple and len({i for i, _ in batch}) == len(batch)
        for change in batch:
            i, s = change
            assert type(change) is tuple and type(i) is int and 0 <= i < n
            assert type(s) is int and (s == _MIN or 1 <= s <= 32)
            removed |= scores[i] != _MIN and s == _MIN
            refilled |= scores[i] == _MIN and s != _MIN
        order = _compare(engine, scores, k, batch, saved)
        tied |= scores[order[k - 1]] == scores[order[k]]
    assert removed and refilled and tied
    del engine
    assert all(answer == expected for answer, expected in saved)
    return initial, tuple(map(len, requests))


def main():
    _edges()
    _stress(1)
    _stress(2)
    first, shape1 = _generated(1)
    second, shape2 = _generated(2)
    assert first != second and shape1 != shape2
    print("Dispatch queue checks passed.")


if __name__ == "__main__":
    main()
