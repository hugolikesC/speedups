"""Differential checks against full recomputation and stable positional ranks."""

from random import Random
from sys import hash_info

from candidate import run


def reference(score, post, k, payload):
    initial, frames = payload
    fields = dict(initial)
    pages = []
    for changes, items in frames:
        fields.update(changes)
        values = []
        for x in items:
            raw = score(x, fields.__getitem__) if initial else score(x)
            values.append(post(raw))
        if k:
            order = sorted(range(len(items)), key=lambda i: (-values[i], i))
            pages.append(tuple(order[:k]))
        else:
            pages.append(tuple(values))
    return tuple(pages)


def identity(x):
    return x


def plain(x):
    return (x + 7) * (x - 2)


def watch(x, read):
    if x % 5 == 0:
        return x
    price = read("left" if (x + read("mode")) % 2 else "right")
    if price < 0:
        return x * price + read("offset") + read("offset")
    return x - price


def ties(x):
    return ((x % 9) - 4) << 140


INITIAL = (("mode", 0), ("left", -3), ("right", 11), ("offset", 1))


def check(score, post, payload, ks):
    for k in ks:
        expected = reference(score, post, k, payload)
        got = run(score, post, k, payload)
        assert type(got) is tuple
        assert all(type(page) is tuple for page in got)
        assert all(type(x) is int for page in got for x in page)
        assert got == expected, (score.__name__, k, tuple(len(v) for v in expected))


def fixed():
    assert run(identity, identity, 2, ((), (((), (4, 7, 4)),))) == ((1, 0),)
    for initial, score in (((), plain), (INITIAL, watch)):
        check(score, ties, (initial, ()), (0,))
        check(score, ties, (initial, (((), ()), ((), (-1,)), ((), ()))), (0,))
        check(score, identity, (initial, (((), (-1,)),)), (0, 1))

    huge = 1 << 300
    same_hash = tuple(i * hash_info.modulus for i in range(-12, 13))
    page = (same_hash + (huge, -huge, -1, -2, 0)) * 19
    history = (
        ((), page),
        ((("mode", 0),), page),
        ((), page[::-1]),
        ((("mode", 1),), page),
        ((("right", -7), ("left", 7)), page),
        ((("offset", -huge),), page[2:] + page[:2]),
        ((("offset", 1), ("mode", 0)), page),
    )
    for post in (identity, ties):
        check(watch, post, (INITIAL, history), (0, 1, 2, 30, len(page)))

    for n in (15, 16, 63, 64, 65, 511, 512, 513, 4096, 4097):
        a = tuple(range(n))
        b = a[1:] + a[:1]
        c = tuple(10 if i % 4 == 0 else i % 7 for i in a)
        d = tuple(0 if i % 8 == 0 else -i for i in a)
        batches = (a, b, b[::-1], b, c, d, (5,) * n)
        check(identity, identity, ((), tuple(((), p) for p in batches)),
              (0, 1, 2, max(1, n // 16), n))

    # Two highly repetitive sampled windows hide an otherwise fresh stream.
    churn = tuple(((), tuple(i % 4 if i % 512 < 32 else step * 1024 + i
                             for i in range(1024))) for step in range(12))
    check(plain, identity, ((), churn), (0, 7))

    # Half the keys survive while old entries accumulate up to the cap.
    rolling = tuple(((), tuple(i if i % 1024 < 512 else i + step * 2048
                               for i in range(2048))) for step in range(8))
    check(watch, ties, (INITIAL, rolling), (0, 8))


def randomized():
    rng = Random(50839)
    for trial in range(80):
        initial, score = (INITIAL, watch) if trial % 2 else ((), plain)
        frames = []
        bank = tuple(rng.randrange(-300, 300) for _ in range(rng.randint(1, 130)))
        for _ in range(rng.randint(1, 8)):
            changes = tuple((name, rng.randint(-5, 5)) for name, _ in initial
                            if rng.randrange(5) == 0)
            n = rng.choice((rng.randrange(1, 150), 64, 257, 516))
            if frames and rng.randrange(3) == 0:
                items = frames[-1][1]
                if rng.randrange(2):
                    items = items[1:] + items[:1]
            elif rng.randrange(3) == 0:
                items = tuple(rng.randrange(-100000, 100000) for _ in range(n))
            else:
                items = tuple(rng.choice(bank) for _ in range(n))
            frames.append((changes, items))
        limit = min(len(items) for _, items in frames)
        check(score, rng.choice((identity, ties)), (initial, tuple(frames)),
              (0, 1, rng.randint(1, limit), limit))


if __name__ == "__main__":
    fixed()
    randomized()
    print("Differential checks passed")
