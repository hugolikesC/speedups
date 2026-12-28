"""Independent position-by-position checks for the first-job candidate."""

from random import Random

from candidate import run


def _fresh(score, post, k, payload):
    initial, frames = payload
    state = dict(initial)
    results = []
    for changes, items in frames:
        state.update(changes)
        values = []
        for item in items:
            raw = score(item, state.__getitem__) if initial else score(item)
            values.append(post(raw))
        if k:
            order = sorted(range(len(items)), key=lambda i: (-values[i], i))
            results.append(tuple(order[:k]))
        else:
            results.append(tuple(values))
    return tuple(results)


def _check(score, post, payload, ks):
    before = repr(payload)
    saved = []
    for k in ks:
        expected = _fresh(score, post, k, payload)
        actual = run(score, post, k, payload)
        assert type(actual) is tuple
        for reply in actual:
            assert type(reply) is tuple and all(type(x) is int for x in reply)
        assert actual == expected
        saved.append((expected, actual))
    assert repr(payload) == before
    assert all(expected == actual for expected, actual in saved)


def _watched(x, read):
    if x % 11 == 0:
        return x
    name = "left" if (x + read("switch")) % 2 else "right"
    if read(name) < 0:
        return read(name) - x
    return x + read(name) + read("base")


def _examples():
    def identity(x):
        return x

    huge = 2**237 + 19
    initial = (("switch", 0), ("left", 7), ("right", 8), ("base", -5))
    assert run(identity, identity, 2, ((), (((), (4, 7, 4)),))) == ((1, 0),)
    repeated = ((), (((), tuple(range(16)) * 4),))
    assert run(lambda x: x % 2, lambda r: 7 - r, 3, repeated) == ((0, 2, 4),)
    _check(identity, identity, ((), ()), (0, 1))
    _check(_watched, identity, (initial, ()), (0, 1))
    _check(identity, identity, ((), (((), ()), ((), (-huge,)), ((), ()))), (0,))
    _check(identity, identity, ((), (((), (huge,)),)), (0, 1))
    _check(_watched, identity, (initial, (
        ((), (1,)), ((("left", -huge),), ()), ((), (1,)), ((), ()),
    )), (0,))

    # Constant, tied and sparse maxima, including a tie across distinct keys.
    keys = (huge, -huge, 1, -2, -huge, 0, 1, huge) * 8
    frames = (
        ((), keys), ((), keys[::-1]), ((), (-huge,) * 64),
        ((), (1,) * 63 + (huge,)), ((), (2,) * 64), ((), keys),
    )
    assert run(identity, abs, 5, ((), frames))[0] == (0, 1, 4, 7, 8)
    _check(identity, abs, ((), frames), (0, 1, 5, 16, 17, 64))

    # Unique inputs, a repeat, partial overlap, a reordered batch and new keys.
    first = tuple(range(-30, 30))
    wider = tuple(range(30, 90))
    plain = ((), tuple(((), row) for row in (
        first, first, first[::-1], first[10:] + wider[:10], wider,
        first + wider, tuple(range(-120, -60)), first * 3,
    )))
    _check(lambda x: x % 7, lambda x: huge * (x - 5), plain, (0, 1, 8, 60))
    _check(lambda x: -huge, abs, plain, (0, 7))
    _check(identity, lambda x: x // 6, plain, (0, 2, 30))

    # A branch can change while its projected result stays unchanged.
    edits = ((), (("switch", 1),), (("switch", 1),), (("right", -huge),),
             (("right", 8), ("base", 5)), (("left", -9),), ())
    frames = tuple((change, keys) for change in edits)
    _check(_watched, lambda x: x // 32, (initial, frames), (0, 1, 7, 64))
    _check(_watched, identity, (initial, frames), (0, 3))
    mixed = (((), first), ((), first), ((), first[::-1]), ((("switch", 1),), first),
             ((("base", huge),), first), ((), keys), ((("switch", 0),), keys))
    _check(_watched, abs, (initial, mixed), (0, 1, 6, 60))


def _random_cases():
    for seed in (1, 2):
        rng = Random(seed)
        for watched in (False, True):
            fields = ("switch", "left", "right", "base") if watched else ()
            for trial in range(10):
                initial = tuple((field, rng.randrange(-9, 10)) for field in fields)
                state = dict(initial)
                frames = []
                for i in range(9):
                    names = rng.sample(fields, rng.randrange(len(fields) + 1))
                    changes = tuple((name, rng.choice((state[name], rng.randint(-12, 12))))
                                    for name in names)
                    state.update(changes)
                    if i in (1, 4, 8):
                        items = tuple(list(frames[-1][1]))
                    elif i == 5:
                        items = frames[-1][1][::-1]
                    else:
                        n = rng.choice((3, 7, 8, 11, 12, 24, 49, 100))
                        width = rng.choice((1, 4, 14, 40, 500))
                        items = tuple(rng.randrange(width) - width // 2 for _ in range(n))
                    frames.append((changes, items))
                shortest = min(len(items) for _, items in frames)
                score = _watched if watched else lambda x: x * x - 55
                post = abs if trial % 2 else lambda x: (x % 13) - 6
                _check(score, post, (initial, tuple(frames)),
                       (0, 1, rng.randint(2, shortest), shortest))


if __name__ == "__main__":
    _examples()
    _random_cases()
