"""Compare each reply with a fresh ranking of the entire score table."""

from itertools import product
from random import Random

from engine import make


def _check(engine, scores, k, request, saved):
    for i, score in request:
        scores[i] = score
    ranked = sorted((-score, i) for i, score in enumerate(scores))
    expected = tuple(i for _, i in ranked[:k])
    got = engine.apply(request)
    assert type(got) is tuple and all(type(i) is int for i in got)
    assert got == expected, (k, request[:8], got[:8], expected[:8])
    saved.append((got, expected))


def _replay(initial, k, requests):
    scores = list(initial)
    engine = make((initial, k))
    saved = []
    _check(engine, scores, k, (), saved)
    for request in requests:
        _check(engine, scores, k, request, saved)
    _check(engine, scores, k, (), saved)
    del engine
    assert all(reply == expected for reply, expected in saved)


def _toys():
    limit = 10**12
    _replay((-limit,), 1, [(), ((0, limit),), ((0, limit),), ((0, -limit),)])
    for k in (1, 2, 3):
        for initial in product((-1, 0, 1), repeat=3):
            reset = tuple(enumerate(initial))
            requests = []
            for changes in product((None, -1, 0, 1), repeat=3):
                batch = tuple((i, s) for i, s in enumerate(changes) if s is not None)
                requests.extend((batch[::-1], reset))
            _replay(initial, k, requests)

    # Lose the cutoff owner, cross tied boundaries, grow past the trim
    # threshold, then demote the entire front to expose earlier writes.
    _replay((0,) * 257, 7, [
        ((63, -2), (64, 0), (250, -1)),
        ((6, -1), (200, 1)),
        ((7, 1), (6, 0), (63, 0)),
        tuple((i, 1) for i in range(120, 184)),
        ((190, 1),),
        tuple((i, -3) for i in range(250)),
        ((249, 0), (253, -limit)),
        tuple((i, limit) for i in reversed(range(257))),
    ])
    # Exactly 128 entries, then a one-key trim. Remove 57 of the 64
    # survivors in stages, leaving one final deletion to force a refill.
    _replay((0,) * 257, 7, [
        tuple((i, 1) for i in range(64, 128)),
        ((128, 1),),
        tuple((i, -1) for i in range(64, 80)),
        tuple((i, -1) for i in range(80, 97)),
        tuple((i, -1) for i in range(97, 121)),
        ((121, -1),),
    ])
    # Both extremes of sample bias, with ties across the sample boundary.
    for value in (-limit, limit):
        initial = tuple(value if i % 4 == 0 else i % 11 for i in range(1024))
        _replay(initial, 1, [tuple((i, -limit) for i in range(1024)),
                             ((1023, limit),), ((0, limit),)])


def _mixed(seed):
    rng = Random(seed)
    for n, k in ((65, 32), (171, 171), (2048, 1), (2048, 1024), (4096, 93)):
        initial = tuple(int(rng.random() * 9) - 4 for _ in range(n))
        engines = [make((initial, k)), make((initial, k))]
        states = [list(initial), list(initial)]
        saved = []
        ids = list(range(n))
        sizes = (0, 1, 8, 9, 16, 17, n // 3, n, 2, 1, 32)
        for step in range(55):
            side = step % 2
            count = sizes[step % len(sizes)]
            batch = []
            for j in range(count):
                p = j + int(rng.random() * (n - j))
                ids[p], ids[j] = ids[j], ids[p]
                i = ids[j]
                if j % 7 == 5:
                    score = states[side][i]
                elif step % 3 == 0:
                    score = int(rng.random() * 2_000_000_000_001) - 10**12
                else:
                    score = int(rng.random() * 5) - 2
                batch.append((i, score))
            _check(engines[side], states[side], k, tuple(batch), saved)
        del engines
        assert all(reply == expected for reply, expected in saved)


if __name__ == "__main__":
    _toys()
    for _seed in (1, 2):
        _mixed(_seed)
    print("All ranking checks passed.")
