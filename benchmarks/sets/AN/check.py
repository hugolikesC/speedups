"""Standalone differential and representation checks."""

from itertools import product
from random import Random

from engine import make

_LIMIT = 10**12


def _step(engine, scores, k, request):
    for item, score in request:
        scores[item] = score
    expected = tuple(sorted(range(len(scores)), key=lambda i: (-scores[i], i))[:k])
    actual = engine.apply(request)
    assert type(actual) is tuple and all(type(i) is int for i in actual)
    assert actual == expected, (actual, expected)

    assert len(engine.winners) == k
    assert len(engine.others) == len(scores) - k
    assert set(engine.winners) == set(expected)
    for heap, minimum in ((engine.winners, True), (engine.others, False)):
        for j, item in enumerate(heap):
            assert engine.place[item] == (~j if minimum else j)
            assert engine.rank[item] == scores[item] * (2**31) - item
            if j:
                parent = heap[(j - 1) // 2]
                assert (engine.rank[parent] < engine.rank[item]) == minimum
    return actual, expected


def _replay(initial, k, requests):
    # Interleave two engines built from the same tuple, one request apart.
    spec = initial, k
    a, b = make(spec), make(spec)
    left, right = list(initial), list(initial)
    saved = [_step(a, left, k, ())]
    previous = ()
    for request in requests:
        saved.append(_step(a, left, k, request))
        saved.append(_step(b, right, k, previous))
        previous = request
    saved.append(_step(b, right, k, previous))
    del a, b
    assert all(reply == expected for reply, expected in saved)


def _tiny():
    # Every three-ID initial state and partial change over three scores.
    domain = (-1, 0, 1)
    for initial in product(domain, repeat=3):
        for k in (1, 2, 3):
            engine = make((initial, k))
            scores = list(initial)
            for values in product((None,) + domain, repeat=3):
                request = tuple((i, s) for i, s in enumerate(values) if s is not None)
                _step(engine, scores, k, request)
                _step(engine, scores, k, tuple(enumerate(initial)))


def _batches(rng, n):
    ids = list(range(n))
    for round_no in range(72):
        count = (0, 1, 2, n // 4, 3, n, 1, n // 2)[round_no % 8]
        for j in range(count):
            p = j + int(rng.random() * (n - j))
            ids[j], ids[p] = ids[p], ids[j]
        scale = _LIMIT if round_no % 3 == 0 else 2
        yield tuple((i, int(rng.random() * (2 * scale + 1)) - scale)
                    for i in ids[:count])


def main():
    _replay((0,), 1, ((), ((0, -_LIMIT),), ((0, _LIMIT),), ()))
    for k in (1, 4, 7, 8):
        reverse = tuple((i, i) for i in reversed(range(8)))
        _replay((0,) * 8, k, (
            ((7, 0),), ((0, -1),), ((0, 0),),
            ((7, _LIMIT), (1, -_LIMIT)), ((0, 1), (7, 0)),
            reverse, reverse, (), tuple((i, -i) for i in range(8)),
            tuple((i, 0) for i in range(8)), (),
        ))
    _tiny()
    for seed in (1, 2):
        rng = Random(seed)
        for n, k in ((17, 1), (33, 16), (64, 64), (257, 256), (2048, 127)):
            initial = tuple(int(rng.random() * 9) - 4 for _ in range(n))
            _replay(initial, k, _batches(rng, n))
    print("ok")


if __name__ == "__main__":
    main()
