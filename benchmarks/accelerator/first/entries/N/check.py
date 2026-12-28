"""Differential tests with an uncached, position-by-position oracle."""

from random import Random

from candidate import run


def _check(score, post, k, payload, known=None):
    initial, frames = payload
    fields = dict(initial)
    expected = []
    for changes, items in frames:
        fields.update(changes)
        results = []
        for x in items:
            raw = score(x, fields.__getitem__) if initial else score(x)
            results.append(post(raw))
        if k:
            results = sorted(range(len(items)), key=lambda i: (-results[i], i))[:k]
        expected.append(tuple(results))
    expected = tuple(expected)
    if known is not None:
        assert expected == known
    actual = run(score, post, k, payload)
    assert type(actual) is tuple
    assert all(type(row) is tuple and all(type(x) is int for x in row) for row in actual)
    assert actual == expected, (k, payload, actual, expected)


_BIG = (1 << 277) + 41
_INITIAL = (("gate", 0), ("left", 7), ("right", 7), ("scale", -3),
            ("step", -2), ("other", 8), ("offset", _BIG), ("idle", -1))


def _plain(x):
    return x * (x % 3 - 1)


def _watch(x, read):
    if x < 0:
        return x
    if x % 3 == 0:
        side = "right" if read("gate") % 2 else "left"
        return read(side) + read("gate") // 2
    if x % 3 == 1:
        return read("scale") * (x % 11) + read("step")
    return read("other") if read("step") < 0 else read("offset") + x


def _post(raw):
    if raw % 7:
        return (raw // 2) % 11 - 5
    return -raw


def _hand():
    _check(int, int, 2, ((), (((), (4, 7, 4)),)), ((1, 0),))
    _check(int, int, 0, ((), ()), ())
    _check(_watch, _post, 1, (_INITIAL, ()), ())
    _check(int, int, 1, ((), (((), (-_BIG,)),)), ((0,),))
    _check(int, abs, 3, ((), (((), (-_BIG, _BIG, 1, 1)),)), ((0, 1, 2),))
    empty = (((), ()), ((("gate", 1),), ()), ((("right", -9),), (3,)), ((), ()))
    _check(_watch, int, 0, (_INITIAL, empty), ((), (), (-9,), ()))

    # Branches switch on a raw tie, then the old and new inputs change.
    keys = (0, 1, 2, 0)
    deltas = ((), (("gate", 1),), (("left", -20),), (("right", 9),),
              (("step", 0), ("gate", 0)), (("idle", 23),), (("idle", 23),))
    payload = (_INITIAL, tuple((d, keys) for d in deltas))
    _check(_watch, int, 2, payload, ((2, 0),) * 3 + ((0, 3),) + ((2, 1),) * 3)
    _check(_watch, _post, 0, payload)

    # A field edit while a key is absent must also invalidate its answer.
    a = tuple(range(36))
    b = a[:3] + a[4:] + (45,)
    frames = (((), a), ((), a[::-1]), ((("gate", 1),), a),
              ((("idle", 4),), b), ((("right", -11),), b),
              ((), b[::-1]), ((), a), (_INITIAL, a))
    for k in (0, 1, 4, 36):
        _check(_watch, int, k, (_INITIAL, frames))

    # Repeated raw scores from new keys, then ties on repeated source keys.
    frames = tuple(((), tuple(range(i, i + 32))) for i in (0, 64, -96))
    frames += (((), (3, -1, _BIG, 0) * 10), ((), (4,) * 19))
    for k in (0, 1, 7, 19):
        _check(lambda x: x % 4, _post, k, ((), frames))


def _frontier():
    # Scores can change several times below the cut. Reaching it in an
    # earlier position wins a tie. A later equal position stays behind.
    fields = (("a", 9), ("b", 7), ("c", 1), ("d", 0))
    items = (2, 0, 1, 2, 3, 2)
    edits = (("c", 6), ("d", 5), ("c", 7), ("d", 7),
             ("b", 8), ("a", 5), ("d", 9))
    frames = (((), items),) + tuple(((pair,), items) for pair in edits)

    def score(x, read):
        return read("abcd"[x])

    _check(score, int, 2, (fields, frames),
           ((1, 2), (1, 2), (1, 2), (1, 0), (1, 0), (1, 2), (2, 0), (4, 2)))
    _check(score, lambda x: x // 5, 0, (fields, frames))


def _turnover():
    # The overlap probe succeeds, although only two keys survive each turn.
    frames = []
    for i in range(12):
        fresh = tuple(range(100 * (i + 1), 100 * (i + 1) + 22))
        items = (0,) + fresh[:11] + (1,) + fresh[11:]
        frames.append(((("gate", i), ("step", 1 - i)), items))
    for k in (0, 1, 6):
        _check(_watch, _post, k, (_INITIAL, tuple(frames)))


def _randomized():
    rng = Random(2503)
    small = (*range(-4, 12), -_BIG, _BIG)
    for initial, score in (((), _plain), (_INITIAL, _watch)):
        for trial in range(24):
            frames = []
            floor = trial % 6
            items = tuple(rng.choices(small, k=rng.randint(floor, 40)))
            for step in range(14):
                action = rng.randrange(6)
                if action == 0:
                    items = tuple(rng.sample(items, len(items)))
                elif action == 1:
                    items = tuple(rng.choices(small, k=rng.randint(floor, 45)))
                elif action == 2:
                    items = tuple(range(100 * step, 100 * step + rng.randint(floor, 36)))
                elif action == 3 and items:
                    items = items[:-1] + (rng.choice(small),)
                count = rng.choice((0, 1, 2, len(initial))) if initial else 0
                edits = tuple((n, rng.choice(small)) for n, _ in rng.sample(initial, count))
                frames.append((edits, items))
            payload = initial, tuple(frames)
            minimum = min(len(xs) for _, xs in frames)
            for k in {0, min(1, minimum), minimum}:
                _check(score, _post, k, payload)


if __name__ == "__main__":
    _hand()
    _frontier()
    _turnover()
    _randomized()
