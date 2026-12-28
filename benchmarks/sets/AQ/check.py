"""Differential checks for the blocked winners tree."""

from random import Random

from engine import make


def _step(engine, scores, k, request, saved):
    for i, score in request:
        scores[i] = score
    # Stable sort preserves increasing ID order among equal scores.
    ids = sorted(range(len(scores)), key=scores.__getitem__, reverse=True)
    expected = tuple(ids[:k])
    actual = engine.apply(request)
    assert type(actual) is tuple and all(type(i) is int for i in actual)
    assert actual == expected, (len(scores), k, request[:5], actual[:8], expected[:8])
    saved.append((actual, expected))


def _check(spec, requests):
    initial, k = spec
    a, b = make(spec), make(spec)
    left, right = list(initial), list(initial)
    saved = []
    _step(a, left, k, (), saved)
    for request in requests:
        _step(a, left, k, request, saved)
        _step(b, right, k, request[1::2], saved)
    _step(a, left, k, (), saved)
    del a, b
    assert all(actual == expected for actual, expected in saved)


def _adversarial():
    limit = 10**12
    _check(((0,), 1), [(), ((0, 0),), ((0, -limit),), ((0, limit),)])
    _check(((4, 7, 7, 2), 2), [((1, 3), (3, 7)), (), ((0, 7),)])

    # A changed leaf outsider and a changed winner of another leaf are
    # both below the root cut. A later batch must expose both.
    _check(((100, 90, 80) + (0,) * 128, 2), [
        ((31, 87), (32, 86)), (), ((1, -1), (0, -1)),
        ((31, 0), (32, 0), (130, 80)), ((2, 0), (130, 0)),
        tuple((i, -limit) for i in reversed(range(131))),
        ((129, limit), (128, limit), (127, limit), (0, limit)),
    ])

    # Every transition between binary assignments to five active IDs
    # straddling leaf boundaries, including a partial last leaf.
    active = (0, 31, 32, 64, 128)
    states = [tuple((i, (bits >> j) & 1) for j, i in enumerate(active))
              for bits in range(1 << len(active))]
    for k in (1, 2, 5):
        for before in states:
            scores = [-1] * 129
            for i, score in before:
                scores[i] = score
            _check((tuple(scores), k), (r for after in states for r in (after, before)))


def _randomized(seed):
    rng = Random(seed)

    def pick(n):
        return int(rng.random() * n)

    def score():
        return pick(9) - 4 if pick(4) else pick(2 * 10**12 + 1) - 10**12

    for n, k in ((31, 1), (32, 7), (33, 32), (64, 64), (65, 33),
                 (96, 3), (257, 256), (2048, 1), (4099, 41), (3103, 1024)):
        initial = tuple(score() for _ in range(n))
        ids = list(range(n))
        requests = []
        for size in (0, 1, 2, n // 5, pick(n), n, 1, 7) * 3:
            for i in range(size):
                j = i + pick(n - i)
                ids[i], ids[j] = ids[j], ids[i]
            requests.append(tuple((i, score()) for i in ids[:size]))
        _check((initial, k), requests)


def main():
    _adversarial()
    for seed in (1, 2):
        _randomized(seed)
    print("ok")


if __name__ == "__main__":
    main()
