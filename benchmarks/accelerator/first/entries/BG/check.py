"""Differential checks against an independent full evaluation and stable sort."""

from random import Random
from sys import hash_info

from candidate import run


_BIG = 1 << 191
_INITIAL = (
    ("side", 0), ("east", 8), ("west", 8), ("unused", 7),
    ("a", 3), ("b", 0), ("c", -3), ("d", 14), ("e", 1), ("f", -6),
)


def plain(x):
    return x * x - 7 * x


def watched(x, read):
    branch = x % 8
    if branch == 0:
        name = "east" if read("side") else "west"
    elif branch == 7:
        return -x
    else:
        name = "abcdef"[branch - 1]
    return x + read(name) + read(name)


def post(raw):
    return raw // 7 if raw % 3 else -raw // 11


def identity(value):
    return value


def common_field(x, read):
    return read("side") * x + read("abcdef"[x % 6])


def reference(score, transform, k, payload):
    initial, frames = payload
    fields = dict(initial)
    results = []
    for changes, items in frames:
        fields.update(changes)
        values = []
        for x in items:
            y = score(x, fields.__getitem__) if initial else score(x)
            values.append(transform(y))
        if k:
            order = sorted(range(len(items)), key=lambda i: (-values[i], i))
            results.append(tuple(order[:k]))
        else:
            results.append(tuple(values))
    return tuple(results)


def compare(score, transform, k, payload):
    original = repr(payload)
    expected = reference(score, transform, k, payload)
    got = run(score, transform, k, payload)
    assert type(got) is tuple
    assert all(type(row) is tuple and all(type(x) is int for x in row) for row in got)
    assert got == expected, (k, got, expected)
    assert repr(payload) == original


def targeted():
    assert run(identity, identity, 2, ((), (((), (4, 7, 4)),))) == ((1, 0),)
    for initial, score in (((), plain), (_INITIAL, watched)):
        for k in (0, 1):
            compare(score, post, k, (initial, ()))
            compare(score, post, k, (initial, (((), (-_BIG,)),)))
        compare(score, post, 0, (initial, (((), ()),)))
    compare(watched, post, 0, (_INITIAL, (((("a", -6),), (1, 1, 2)),)))

    base = tuple(range(-32, 64))
    reversed_base = base[::-1]
    collisions = tuple(hash_info.modulus * i for i in range(-48, 48))
    frames = (
        ((), base),
        ((("unused", -100), ("side", 0)), tuple(list(base))),
        ((("side", 1),), base),  # A different path with the same result.
        ((("west", -99),), base),
        ((("east", 905),), base),
        ((("b", -8),), reversed_base),
        ((("side", 0),), reversed_base),
        ((("a", 61), ("west", 4)), reversed_base),
        ((), (8,) * 96),
        ((("west", 93),), base),
        ((), base[:8] + collisions[8:]),
        ((("f", _BIG),), base[:8] + collisions[8:]),
        (tuple((name, -val - 1) for name, val in _INITIAL), base),
        ((), (3, 8, 15, 16, -1, -2) * 16),
        ((), collisions),
        ((), collisions[::-1]),
        ((), (-_BIG,) * 96),
    )
    for k in (0, 1, 2, 17, 96):
        compare(watched, post, k, (_INITIAL, frames))
        compare(plain, post, k, ((), tuple(((), items) for _, items in frames)))
    compare(watched, post, 0, (_INITIAL, (
        ((), base), ((("side", 1),), base), ((("east", -2),), ()),
        ((("west", 20),), ()), ((), (0,)), ((), base), ((), ()),
    )))
    for k in (0, 1, 4, 98):
        repeated = tuple(range(33)) * 4
        compare(identity, identity, k, ((), (((), repeated), ((), repeated[::-1]))))
    fanout = tuple(((("side", side),), base) for side in (0, 1, -1, 3, 3, 0))
    churn = tuple(((), (0,) + tuple(range(i, i + 90)) + (999,)) for i in (5, 105, 205))
    for k in (0, 3):
        compare(common_field, post, k, (_INITIAL, fanout))
        compare(plain, post, k, ((), churn))


def randomized():
    rng = Random(21)
    names = tuple(name for name, _ in _INITIAL)
    pool = tuple(range(-18, 14)) + (_BIG, -_BIG)
    for initial, score in (((), plain), (_INITIAL, watched)):
        for k in (0, 1, 2, 11):
            for _ in range(9):
                items = ()
                frames = []
                for step in range(12):
                    edits = ()
                    if initial:
                        changed = rng.sample(names, rng.choice((0, 0, 1, 1, 2, 8)))
                        edits = tuple((f, rng.choice(pool)) for f in changed)
                    mode = rng.randrange(6)
                    if step == 0 or mode < 3:
                        n = rng.randint(k, 125)
                        keys = rng.choice((pool, range(6), range(-100, 100)))
                        items = tuple(rng.choices(keys, k=n))
                    elif mode == 3:
                        items = items[::-1]
                    elif mode == 4:
                        i = rng.randrange(len(items) + 1)
                        items = items[:i] + (rng.choice(pool),) + items[i:]
                    frames.append((edits, items))
                compare(score, post, k, (initial, tuple(frames)))


if __name__ == "__main__":
    targeted()
    randomized()
