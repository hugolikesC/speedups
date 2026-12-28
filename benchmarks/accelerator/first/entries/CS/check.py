"""Compare complete answers against fresh evaluation at every position."""

from random import Random

from candidate import run


def _direct(score, post, k, payload):
    initial, frames = payload
    state = dict(initial)
    answers = []
    for changes, items in frames:
        state.update(changes)
        values = []
        for x in items:
            raw = score(x, state.__getitem__) if initial else score(x)
            values.append(post(raw))
        if k:
            order = sorted(range(len(items)), key=lambda i: (-values[i], i))
            answers.append(tuple(order[:k]))
        else:
            answers.append(tuple(values))
    return tuple(answers)


def _check(score, post, payload, ks):
    for k in ks:
        reference = _direct(score, post, k, payload)
        answer = run(score, post, k, payload)
        assert type(answer) is tuple
        assert all(type(row) is tuple and all(type(x) is int for x in row) for row in answer)
        assert answer == reference, (k, answer, reference)


def _same(x):
    return x


def _large(x):
    return x * (2**130 + 7) - 2**157


def _bins(x):
    return ((x + 3) // 7) % 5 - 3


_FIELDS = (("mode", 0), ("front", 8), ("back", 8), ("offset", 13))


def _watched(x, read):
    if x % 7 == 0:
        return -x
    key = "front" if read("mode") % 2 else "back"
    base = read(key)
    if base < 0:
        return x % 4 + read("offset") - read(key)
    return x + base


def _edges():
    assert run(_same, _same, 2, ((), (((), (4, 7, 4)),))) == ((1, 0),)
    _check(_same, _bins, ((), ()), (0, 1))
    _check(_watched, _large, (_FIELDS, ()), (0,))
    _check(_same, _large, ((), (((), ()), ((), (-2**201,)), ((), ()))), (0,))
    _check(_watched, _large, (_FIELDS, (((("mode", 1),), (5,)),)), (0, 1))

    blocks = ((), (((), tuple(range(192))), ((), tuple(range(192, 384)))))
    _check(lambda x: x % 4, _large, blocks, (0, 1, 5, 58))
    _check(_same, lambda x: -7, blocks, (0, 13))

    # A repeated raw vector under new keys, then one changed position,
    # then misleading aligned probes and a constant vector.
    a = tuple(range(-48, 48))
    b = tuple(x + 96 for x in a)
    c = b[:18] + (2**173,) + b[19:]
    d = tuple(x if i in (0, 48, 95) else -x * 129 for i, x in enumerate(c))
    flat = tuple(x * 96 for x in a)
    tiled = tuple(x % 5 for x in a)
    rows = (a, b, c, d, flat, flat[::-1], tiled, tiled[::-1], tiled, a)
    payload = (), tuple(((), items) for items in rows)
    for fn in (_same, lambda x: x % 96, lambda x: x % 5):
        _check(fn, _large, payload, (0, 1, 3, 32, 96))
        _check(fn, _bins, payload, (0, 2, 16))

    # Switching to an equal field changes which future edits matter.
    # Effective edits also have to survive an empty intervening batch.
    frames = (((), tiled), ((("mode", 1),), tiled), ((("back", -3),), tiled),
              ((("front", -3),), tiled), ((("front", -3),), tiled),
              ((("offset", 2**171),), tiled), ((("mode", 0),), a),
              ((("back", 7), ("offset", -5)), a), ((), c), ((), tiled))
    _check(_watched, _bins, (_FIELDS, frames), (0, 1, 3, 54, 96))
    with_gap = frames[:2] + (((("front", -17),), ()), ((), tiled)) + frames[2:]
    _check(_watched, _large, (_FIELDS, with_gap), (0,))


def _random_jobs():
    for seed in (1, 2):
        rng = Random(seed)
        for initial, score in (((), _large), ((), _bins), (_FIELDS, _watched)):
            for k in (0, 1, 4, 11):
                for _ in range(5):
                    items = ()
                    frames = []
                    for i in range(9):
                        if i % 3 == 0:
                            n = max(k, rng.choice((0, 1, 8, 31, 32, 47, 65, 121)))
                            bound = rng.choice((2, 10, 2**101))
                            items = tuple(rng.randint(-bound, bound) for _ in range(n))
                        elif i % 3 == 1 and items:
                            p = rng.randrange(len(items))
                            items = items[:p] + (rng.randint(-8, 8),) + items[p + 1:]
                        elif rng.randrange(2):
                            items = items[::-1]
                        changes = tuple((name, rng.randint(-9, 9)) for name, _ in initial
                                        if rng.randrange(4) == 0)
                        frames.append((changes, items))
                    _check(score, rng.choice((_large, _bins, _same)), (initial, tuple(frames)), (k,))


if __name__ == "__main__":
    _edges()
    _random_jobs()
    print("Passed hand cases and 120 seeded jobs against full evaluation and sorting.")
