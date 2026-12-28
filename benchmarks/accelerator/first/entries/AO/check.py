"""Check complete replies against a fresh per-position implementation."""

from random import Random

from candidate import run


HUGE = 1 << 153
START = (("route", 0), ("a", -1), ("b", -1), ("extra", HUGE), ("idle", 1))


def _reference(score, post, k, payload):
    initial, frames = payload
    fields = dict(initial)
    answers = []
    for changes, items in frames:
        fields.update(changes)
        if initial:
            result = [post(score(x, fields.__getitem__)) for x in items]
        else:
            result = [post(score(x)) for x in items]
        if k:
            order = sorted(range(len(items)), key=lambda p: (-result[p], p))
            answers.append(tuple(order[:k]))
        else:
            answers.append(tuple(result))
    return tuple(answers)


def _test(score, post, initial, frames):
    payload = (initial, tuple(frames))
    shortest = min((len(items) for _, items in frames), default=0)
    for k in sorted({0, min(shortest, 1), min(shortest, 5), shortest}):
        expected = _reference(score, post, k, payload)
        result = run(score, post, k, payload)
        assert type(result) is tuple
        assert all(type(row) is tuple and all(type(x) is int for x in row)
                   for row in result)
        assert result == expected, (k, result, expected)


def _identity(x):
    return x


def _routed(x, read):
    if x % 7 == 0:
        return -x
    name = "a" if (x + read("route")) % 2 else "b"
    first = read(name)
    if (x + first) % 3:
        return x + first + read(name)
    return read("extra") - x + read(name)


def _post(x):
    return x * HUGE if x % 11 == 0 else x % 9 - 5


def _examples():
    assert run(_identity, _identity, 2, ((), (((), (4, 7, 4)),))) == ((1, 0),)
    tied = ((), (((), (3, -5, HUGE, 0, 3)),))
    assert run(_identity, lambda x: -HUGE, 4, tied) == ((0, 1, 2, 3),)
    for score, initial in ((_identity, ()), (_routed, START)):
        _test(score, _post, initial, ())
        _test(score, _post, initial, (((), ()),))
        _test(score, _post, initial, (((), (-HUGE,)),))
        _test(score, _post, initial, (((), ()), ((), (1, -2)), ((), ())))
    _test(_routed, _post, START, (((("a", 4), ("route", 1)), (2,)),))


def _bursts():
    a = tuple(range(-86, 86))
    b = a[::-1]
    c = a[:5] + (HUGE, -HUGE, HUGE) + a[8:]
    d = (11, -1, -2, HUGE, -HUGE) * 38
    e = (0,) + tuple(range(1001, 1301)) + (1,)
    f = tuple(range(600, 655))
    # Alternation, overlap with new keys, index overflow and a new hot page.
    pages = (a, a, b, a, b, c, e, f, d, a, b, b, b, a, f, d, b, d, d, d, b)
    frames = tuple(((), items) for items in pages)
    _test(_identity, _post, (), frames)
    _test(lambda x: x % 5, _post, (), frames)
    _test(_routed, _post, START, frames)

    # Route switches can have the same immediate result. Only a full field
    # restoration allows reusing earlier results without observing the reads.
    edits = (
        ((), a), ((), b), ((("route", 1),), b),
        ((("a", 7), ("b", -2)), d), ((("route", 0),), a),
        ((("a", -1),), a), ((("b", -1),), a), ((), c),
        ((("extra", 4),), d), ((("extra", 4),), d), ((), d),
        ((), a), ((("extra", HUGE),), a), ((), e),
        ((("idle", 0),), b), ((("idle", 1), ("extra", 4)), d),
        ((), a), ((), d), ((("route", HUGE),), d), ((), d),
    )
    _test(_routed, _post, START, edits)


def _random():
    rng = Random(7621)
    pool = (-HUGE, -2, -1, 0, 1, 2, 4, HUGE + 1)
    for i in range(36):
        watched = i % 2
        initial = START if watched else ()
        score = _routed if watched else _identity
        fields = dict(initial)
        frames = []
        for _ in range(rng.randrange(3, 17)):
            names = rng.sample(list(fields), rng.randrange(len(fields) + 1))
            edits = tuple((s, rng.choice(pool + (fields[s],))) for s in names)
            fields.update(edits)
            if frames and rng.randrange(3):
                items = rng.choice(frames)[1]
                if rng.randrange(4) == 0:
                    items = tuple(rng.sample(items, len(items)))
            else:
                size = rng.choice((1, 7, 23, 24, 51, 95, 96, 127, 128, 161))
                if rng.randrange(2):
                    items = tuple(rng.choice(pool) for _ in range(size))
                else:
                    items = tuple(rng.randrange(-200, 200) for _ in range(size))
            frames.append((edits, items))
        _test(score, _post, initial, frames)


if __name__ == "__main__":
    _examples()
    _bursts()
    _random()
