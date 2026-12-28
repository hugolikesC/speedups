"""Compare complete replies against independent fresh computation."""

from random import Random

from candidate import run


def reference(score, post, k, payload):
    initial, frames = payload
    current = dict(initial)
    answers = []
    for changes, items in frames:
        current.update(changes)
        values = []
        for x in items:
            raw = score(x, current.__getitem__) if initial else score(x)
            values.append(post(raw))
        if k:
            order = sorted(range(len(items)), key=lambda pos: (-values[pos], pos))
            answers.append(tuple(order[:k]))
        else:
            answers.append(tuple(values))
    return tuple(answers)


def check(score, post, k, payload):
    before = repr(payload)
    want = reference(score, post, k, payload)
    actual = run(score, post, k, payload)
    assert type(actual) is tuple and actual == want, (k, actual, want)
    assert all(type(row) is tuple and all(type(v) is int for v in row) for row in actual)
    assert before == repr(payload)
    return actual


def plain(x):
    return x


def post(value):
    return abs(value) // 5 - 8


def routed(x, read):
    if x % 7 == 0:
        return x
    field = "red" if (read("switch") + x) % 2 else "blue"
    value = read(field)
    if value < 0:
        return read("offset") + value
    return (read(field) + x) * 3


def examples():
    assert check(plain, plain, 2, ((), (((), (4, 7, 4)),))) == ((1, 0),)
    assert check(plain, post, 0, ((), ())) == ()
    assert check(plain, post, 0, ((), (((), ()),))) == ((),)
    assert check(plain, post, 1, ((), (((), (-9,)),))) == ((0,),)
    tied = (), (((), tuple(range(-32, 32))),)
    assert check(lambda x: -12, post, 3, tied) == ((0, 1, 2),)
    assert check(lambda x: -12, post, 0, tied) == ((-6,) * 64,)
    fields = (("switch", 0), ("red", 3), ("blue", 3), ("offset", 2))
    assert check(routed, plain, 0, (fields, ())) == ()
    assert check(routed, plain, 0, (fields, (((("red", -1),), (1,)),))) == ((1,),)
    changes = (
        ((), (1, 2, 1)),
        ((("switch", 1),), (1, 2, 1)),
        ((("red", -1),), (1, 2, 1)),
        ((("offset", 13), ("blue", -7)), ()),
        ((), (1, 2, 1)),
    )
    assert check(routed, plain, 0, (fields, changes)) == (
        (12, 15, 12), (12, 15, 12), (12, 1, 12), (), (6, 12, 6)
    )


def bursts():
    base = tuple(range(-48, 48))
    # Same length and probes, different unprobed winner.
    collision = base[:12] + (1 << 210,) + base[13:]
    high = tuple(x + 9600 for x in base)
    steady = (1, -1, 3, -3, 4, 2) * 16
    wild = tuple(-(i << 138) for i in range(30))
    rows = (base, collision, base, base, steady, wild, high, steady,
            base[1:] + (90,), (-4,) * 160, wild, collision, base)
    payload = (), tuple(((), items) for items in rows)
    for k in (0, 1, 6, 30):
        check(plain, post, k, payload)
        check(lambda x: x % 96, post, k, payload)
    # Source and score tables can both have pending entries when state changes.
    initial = (("switch", 0), ("red", 1), ("blue", 1), ("offset", 0))
    frames = (
        ((), base),
        ((("red", 1),), collision),
        ((("switch", 1),), base),
        ((("blue", -7),), steady),
        ((("offset", 1 << 194),), base),
        ((("blue", 1),), collision),
        ((("red", -9),), base),
    )
    for k in (0, 1, 5, len(base)):
        check(routed, post, k, (initial, frames))


def randomized():
    rng = Random(1)
    domain = tuple(range(-50, 51)) + (10**85, -(2**180), 2**70)
    for watched in (False, True):
        initial = (("switch", 0), ("red", 13), ("blue", -8), ("offset", 10)) if watched else ()
        score = routed if watched else plain
        for k in (0, 1, 3, 11):
            for _ in range(12):
                frames = []
                for step in range(rng.randrange(1, 10)):
                    changes = tuple((name, rng.choice(domain)) for name, _ in initial
                                    if rng.randrange(4) == 0)
                    if step and rng.randrange(3) == 0:
                        items = rng.choice(frames)[1]
                    else:
                        size = rng.choice((k, k + 1, 15, 16, 32, 33, 80))
                        pool = domain if rng.randrange(2) else domain[:5]
                        items = tuple(rng.choices(pool, k=size))
                    frames.append((changes, items))
                check(score, post, k, (initial, tuple(frames)))


if __name__ == "__main__":
    examples()
    bursts()
    randomized()
