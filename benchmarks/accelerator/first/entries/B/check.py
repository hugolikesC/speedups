"""Compare immutable frame replies with an independent full recomputation."""

from random import Random

from candidate import run


BIG = 1 << 521


def fresh(score, post, k, payload):
    initial, frames = payload
    state = dict(initial)
    answers = []
    for changes, items in frames:
        state.update(changes)
        if initial:
            row = tuple(post(score(x, state.__getitem__)) for x in items)
        else:
            row = tuple(post(score(x)) for x in items)
        if k:
            order = sorted(range(len(row)), key=lambda i: (-row[i], i))
            row = tuple(order[:k])
        answers.append(row)
    return tuple(answers)


def check(score, post, k, payload):
    before = repr(payload)
    want = fresh(score, post, k, payload)
    got = run(score, post, k, payload)
    assert repr(payload) == before
    assert type(got) is tuple and got == want
    for frame in got:
        assert type(frame) is tuple and all(type(i) is int for i in frame)
    return got


def identity(x):
    return x


def choose(item, read):
    if item < 0:
        return item
    if item == 0:
        return read("a") + read("a")
    return read("b") if read("switch") else read("a")


def examples():
    assert check(identity, identity, 2, ((), (((), (4, 7, 4)),))) == ((1, 0),)
    initial = (("switch", 0), ("a", 8), ("b", 9))
    assert check(identity, identity, 0, ((), ())) == ()
    assert check(choose, identity, 0, (initial, ())) == ()
    assert check(identity, identity, 0, ((), (((), ()),))) == ((),)
    assert check(choose, identity, 0, (initial, (((("a", 7),), ()), ((), ())))) == ((), ())
    assert check(identity, identity, 1, ((), (((), (-BIG,)),))) == ((0,),)
    assert check(choose, identity, 0, (initial, (((("a", BIG),), (1,)),))) == ((BIG,),)

    # Selecting b changes the dependency without changing the rounded value.
    page = (1, -1, 0, 1)
    frames = (
        ((), page),
        ((("switch", 1),), page),
        ((("b", -5),), page),
        ((("a", 3),), ()),
        ((), page),
        ((("switch", 0), ("b", BIG)), page[::-1]),
        ((("a", 3),), page[::-1]),
    )
    assert check(choose, lambda r: r // 2, 0, (initial, frames)) == (
        (4, -1, 8, 4), (4, -1, 8, 4), (-3, -1, 8, -3), (),
        (-3, -1, 3, -3), (1, 3, -1, 1), (1, 3, -1, 1))
    for k in (1, 2, 4):
        with_items = tuple((changes, items or page) for changes, items in frames)
        check(choose, identity, k, (initial, with_items))


def routes():
    distinct = tuple(range(-64, 64))
    top_tie = (BIG, 3, -BIG, 3, 3) + tuple(range(-128, 0))
    rows = (distinct, distinct[::-1], distinct, top_tie, top_tie)
    for k in (0, 1, 3, 128):
        check(identity, identity, k, ((), tuple(((), row) for row in rows)))
        check(lambda x: x % 5, lambda v: v * BIG, k, ((), (((), distinct),)))
        check(lambda x: x % 5, lambda v: -v, k, ((), (((), distinct * 3),)))
        # The first edit applies to every row in an otherwise fixed snapshot.
        first = (("a", -BIG),)
        frames = tuple((first if i == 0 else (), row) for i, row in enumerate(rows))
        check(choose, identity, k, ((("switch", 0), ("a", 6), ("b", 2)), frames))


def longer_jobs():
    scan = tuple(range(-1024, 1024))
    cycle = tuple(range(1024)) * 2
    page = (0, -1, 2, 1) * 64
    initial = (("switch", 0), ("a", 8), ("b", -3))
    frames = tuple(((("switch", i % 2),), page) for i in range(8))
    for k in (0, 5):
        check(identity, lambda x: x % 47, k, ((), (((), scan),)))
        check(lambda x: x % 9, identity, k, ((), (((), cycle),)))
        check(choose, lambda x: x % 7, k, (initial, frames))

    # Some keys only exist in one snapshot. Scoring the union of the
    # requested keys against the initial state would be invalid.
    slots = ({1: 2, 3: 7}, {3: 4, 9: 6})
    requests = (((), (1, 3) * 4),
                ((("slot", 1),), (3, 9) * 4),
                ((("slot", 0),), (1, 3) * 4))
    check(lambda x, read: slots[read("slot")][x], identity, 0,
          ((("slot", 0),), requests))


def watched(x, read):
    if x % 4 == 0:
        return x
    selector = (x + read("mode")) % 3
    key = ("one", "two", "three")[selector]
    value = read(key)
    if value & 1:
        value += read(key) + read("bias")
    return value - x


def random_cases(seed):
    rng = Random(seed)
    fields = ("mode", "one", "two", "three", "bias")
    initial = tuple((name, rng.randrange(-8, 9)) for name in fields)
    for trial in range(24):
        frames = []
        for index in range(rng.randint(1, 9)):
            names = rng.sample(fields, rng.randint(0, len(fields)))
            changes = tuple((name, rng.randrange(-8, 9)) for name in names)
            n = rng.randint(0 if trial % 4 == 0 else 3, 67)
            if trial % 3 == 0:
                items = tuple(range(100 * index, 100 * index + n))
            elif index and rng.randrange(3) == 0:
                items = frames[-1][1]
            else:
                items = tuple(rng.choice((rng.randint(-6, 9), BIG, -1, -2))
                              for _ in range(n))
            frames.append((changes, items))
        plain = tuple(((), row) for _, row in frames)
        for k in (0, 1, 3):
            if k <= min(len(row) for _, row in frames):
                check(watched, lambda r: (r % 23) - 11, k, (initial, tuple(frames)))
                check(lambda x: 2 - x, lambda v: v // 3, k, ((), plain))


if __name__ == "__main__":
    examples()
    routes()
    longer_jobs()
    random_cases(1)
    random_cases(2)
