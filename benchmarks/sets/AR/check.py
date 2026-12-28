"""Run independent, exact comparisons with a plain full sort."""

from random import Random

from engine import make


def _step(board, scores, k, request):
    for i, score in request:
        scores[i] = score
    order = sorted(range(len(scores)), key=lambda i: (-scores[i], i))
    expected = tuple(order[:k])
    actual = board.apply(request)
    assert type(actual) is tuple and all(type(i) is int for i in actual)
    assert actual == expected, (k, request, expected, actual)
    return actual, expected


def _exercise(initial, k, requests):
    spec = initial, k
    a, b = make(spec), make(spec)
    left, right = list(initial), list(initial)
    saved = [_step(a, left, k, ())]
    for index, request in enumerate(requests):
        saved.append(_step(a, left, k, request))
        if index % 3 == 0:
            saved.append(_step(b, right, k, ()))
        elif index % 3 == 1:
            saved.append(_step(b, right, k, request[::-1]))
    saved.append(_step(a, left, k, ()))
    del a, b
    assert all(actual == expected for actual, expected in saved)


def _small():
    # Every pair of ternary score vectors, for every valid k at N=3.
    vectors = [(x, y, z) for x in range(3) for y in range(3) for z in range(3)]
    for k in (1, 2, 3):
        for initial in vectors:
            for target in vectors:
                batch = tuple((i, s) for i, s in enumerate(target)
                              if s != initial[i])
                _exercise(initial, k, (batch, batch, tuple(enumerate(initial))))


def _edges():
    high = 10**12
    _exercise((0,), 1, ((), ((0, -high),), ((0, high),), ()))
    _exercise((9, 7, 7, 1), 2, (((0, 6), (3, 7)), ((0, 7),), ()))
    # Fill the reserve with ties, move its boundary, drain it and refill.
    _exercise((0,) * 160, 4, (
        ((159, -high),), ((0, -1),), ((0, 0),), ((35, high),),
        ((1, 1),), ((1, 2),), ((1, high),), ((35, -high),),
        tuple((i, 1) for i in range(40, 78)),
        tuple((i, -1) for i in range(40, 78)),
        tuple((i, -high) for i in range(36)),
        tuple((i, high) for i in reversed(range(160))),
        ((0, -high), (159, high - 1)), ((0, high),), (),
    ))
    # Cross the reserve floor without changing any winner.
    _exercise(tuple(range(128)), 5, (
        tuple((i, 95) for i in range(33)),
        tuple((i, -1) for i in range(91, 128)),
        ((0, 95), (127, 95)), ((127, 96),), (),
    ))
    # Replace a winner and churn the reserve in the same request.
    _exercise(tuple(range(512)), 160, (
        ((0, 352), (1, 345), (2, 330), (312, -1)),
        ((0, 511), (1, 346), (2, 331), (312, 312)),
        ((0, 353), (352, 353)), ((0, 352), (352, 352)),
        tuple((i, -high) for i in range(470, 512)),
    ))


def _random(seed):
    rng = Random(seed)
    for n, k in ((87, 1), (173, 17), (128, 94), (63, 63), (2048, 73)):
        initial = tuple(int(rng.random() * 13) - 6 for _ in range(n))
        requests = []
        for turn in range(84):
            size = (0, 1, 2, 9, n // 3, n // 2, n)[turn % 7]
            ids = list(range(n))
            batch = []
            for j in range(size):
                pick = j + int(rng.random() * (n - j))
                ids[j], ids[pick] = ids[pick], ids[j]
                score = int(rng.random() * (13 if turn % 3 else 10001)) - 6
                batch.append((ids[j], score))
            requests.append(tuple(batch))
        _exercise(initial, k, requests)


def main():
    _small()
    _edges()
    for seed in (1, 2):
        _random(seed)
    print("All checks passed.")


if __name__ == "__main__":
    main()
