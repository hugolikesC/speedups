"""Differential checks for all four output and input combinations."""
from random import Random

from candidate import run


def direct(score, post, k, payload):
    initial, frames = payload
    fields = dict(initial)
    replies = []
    for changes, items in frames:
        fields.update(changes)

        def read(name):
            return fields[name]

        values = [post(score(x, read) if initial else score(x)) for x in items]
        if k:
            order = sorted(range(len(items)), key=lambda i: (-values[i], i))
            replies.append(tuple(order[:k]))
        else:
            replies.append(tuple(values))
    return tuple(replies)


def compare(score, post, k, payload, calls=None):
    expected = direct(score, post, k, payload)
    if calls is None:
        actual = run(score, post, k, payload)
    else:
        # Test-only observation. The return value never depends on the log.
        seen = []

        def observed(value):
            seen.append(value)
            return post(value)

        actual = run(score, observed, k, payload)
        assert len(seen) == calls, (len(seen), calls)
    assert actual == expected, (actual, expected)
    assert type(actual) is tuple
    for reply in actual:
        assert type(reply) is tuple and all(type(x) is int for x in reply)
    return actual


def identity(x):
    return x


def badge(x):
    return -abs(x // 5 - 3)


def watched(x, read):
    if x < 0:
        return x
    name = "left" if (read("gate") ^ x) & 1 else "right"
    value = read(name)
    if value & 1:
        return value + read(name) + read("offset") - x
    return value - x


def hand():
    assert compare(identity, identity, 2, ((), (((), (4, 7, 4)),))) == ((1, 0),)
    compare(identity, badge, 0, ((), ()))
    compare(identity, badge, 1, ((), ()))
    compare(identity, badge, 0, ((), (((), ()),)))
    compare(identity, badge, 0, ((), (((), (-8,)),)), 1)
    compare(identity, badge, 0, ((), (((), ()), ((), (9,)), ((), ()))))
    compare(identity, badge, 1, ((), (((), (8,)),)), 0)
    huge = 10 ** 150
    data = (huge, 19, 15, -huge, -huge, -1, 0, 19, huge)
    for k in (0, 1, 4, len(data)):
        compare(identity, badge, k, ((), (((), data), ((), data[::-1]))))

    initial = (("left", 7), ("right", 7), ("gate", 0), ("offset", -3))
    compare(watched, badge, 0, (initial, (((("offset", 20),), (0,)),)), 1)
    compare(watched, badge, 1, (initial, (((("offset", 20),), (0,)),)), 0)
    items = (0, 1, 1, 2, 0, 2, -4, -4, 3, 3)
    frames = (((), items), ((("gate", 1),), items), ((("gate", 1),), items),
              ((("left", huge),), items), ((("right", -3),), items[::-1]),
              ((("offset", huge),), items), ((("gate", 0),), items),
              ((("left", 7), ("offset", -3), ("right", 7)), items))
    for k in (0, 1, 5, 10):
        compare(watched, badge, k, (initial, frames))
    compare(watched, badge, 0, (initial, ()))
    gap = (((), items), ((("offset", -99),), ()), ((), items), ((), (1,)))
    compare(watched, badge, 0, (initial, gap))
    reset = (((), items), ((("gate", 1),), (8,)), ((), items))
    compare(watched, badge, 1, (initial, reset))


def projections():
    items = tuple(range(2048))
    one = ((), (((), items),))
    compare(lambda x: x % 8, badge, 0, one, 8)
    compare(lambda x: x % 8, identity, 12, one, 8)
    compare(lambda x: -9, badge, 0, one, 1)
    compare(lambda x: -9, badge, 12, one, 0)
    compare(identity, identity, 3, one, len(items))

    # Disjoint sources with the same intermediate range, then one new score.
    base = tuple(range(256))
    shifted = base[31:] + base[:31]
    frames = (((), base), ((), tuple(1024 + x for x in base)),
              ((), tuple(2048 + x for x in shifted)),
              ((), tuple(3072 + x for x in base + (256,))))
    for k in (0, 1, 7, 256):
        compare(lambda x: x % 1024, badge, k, ((), frames), 257)
    changed_ends = ((), (((), base), ((), (-7,) + base[1:-1] + (999,))))
    compare(identity, badge, 0, changed_ends, 258)

    # Only one sampled pair need expose a long, unaligned period.
    interval = tuple(range(257))
    compare(lambda x: x % 241, badge, 0, ((), (((), interval),)), 241)

    # A poor sample can miss almost every duplicate. Equality still holds.
    def scattered(x):
        return x if x < 16 or x % 16 == 0 else -1

    compare(scattered, badge, 9, ((), (((), interval),)))

    # A single winning key can supply all k positions, then too few of them.
    rows = ((3, 2, 1) * 80, (3,) + (2, 1) * 80, (1, 3, 2) * 80)
    repeated = ((), tuple(((), row) for row in rows))
    for k in (1, 4, 160):
        compare(identity, identity, k, repeated)
        compare(identity, lambda x: x // 2, k, repeated)

    # A tie-only frame separates two different rankings on the same layout.
    fields = (("scale", 1),)
    row = (2, 5, 5, -1, 2, -1)
    updates = (((), row), ((("scale", 0),), row), ((("scale", 1),), row),
               ((("scale", -1),), row))
    for k in (0, 1, 3):
        compare(lambda x, read: x * read("scale"), identity, k, (fields, updates))


def random_cases(seed):
    rng = Random(seed)
    names = ("gate", "left", "right", "offset")
    pool = tuple(range(-8, 17)) + (-(1 << 170), 1 << 145)
    for is_watch in (False, True):
        for trial in range(32):
            initial = tuple((name, rng.choice(pool)) for name in names) if is_watch else ()
            k = rng.choice((0, 0, 1, 2, 5))
            items = tuple(range(k))
            frames = []
            for _ in range(rng.randint(2, 9)):
                edits = ()
                if is_watch:
                    keys = rng.sample(names, rng.randint(0, len(names)))
                    edits = tuple((name, rng.choice(pool)) for name in keys)
                mode = rng.randrange(6)
                n = max(k, rng.choice((0, 1, 4, 16, 48, 49, 67, 128)))
                if mode == 0:
                    items = items[::-1]
                elif mode == 1:
                    items = (rng.choice(pool),) * n
                elif mode == 2:
                    items = tuple(rng.sample(range(-100, 160), n))
                elif mode in (3, 4):
                    items = tuple(rng.choices(pool, k=n))
                frames.append((edits, items))
            score = watched if is_watch else (lambda x: (x * x - 11) % 39)
            compare(score, badge if trial % 2 else identity, k, (initial, tuple(frames)))


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Run with assertions enabled")
    hand()
    projections()
    random_cases(1)
    random_cases(2)
