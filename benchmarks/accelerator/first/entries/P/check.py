"""Deterministic comparison against evaluation and sorting at every position."""

from random import Random

from candidate import run


def direct(score, post, k, payload):
    initial, frames = payload
    state = dict(initial)
    answers = []
    for changes, items in frames:
        state.update(changes)
        if initial:
            values = [post(score(x, state.__getitem__)) for x in items]
        else:
            values = [post(score(x)) for x in items]
        if k:
            order = sorted(range(len(items)), key=lambda i: (-values[i], i))
            answers.append(tuple(order[:k]))
        else:
            answers.append(tuple(values))
    return tuple(answers)


def compare(score, post, k, payload, hand=None):
    wanted = direct(score, post, k, payload)
    if hand is not None:
        assert wanted == hand
    got = run(score, post, k, payload)
    assert type(got) is tuple
    assert all(type(row) is tuple and all(type(v) is int for v in row) for row in got)
    assert got == wanted, (k, got, wanted)
    return got


def identity(x):
    return x


def watched(x, read):
    if x % 7 == 0:
        return x
    name = "left" if (read("gate") + x) % 2 else "right"
    offset = read(name)
    if offset < 0:
        offset += read("bonus")
    return offset + x * read(name)


def edges():
    for k in (0, 1):
        compare(identity, identity, k, ((), ()), ())
        compare(watched, identity, k, ((("gate", 2),), ()), ())
        compare(identity, identity, k, ((), (((), (-8,)),)), ((0 if k else -8,),))
    compare(identity, identity, 0, ((), (((), ()),)), ((),))
    compare(identity, identity, 2, ((), (((), (4, 7, 4)),)), ((1, 0),))

    # Distinct keys collapse to four raw codes. Two share the winning score.
    compare(lambda x: x % 4, lambda y: y // 2, 5, ((), (((), tuple(range(256))),)),
            ((2, 3, 6, 7, 10),))

    def tie(x):
        if x in (4, 80, 98):
            return 30
        return 29 if x == 88 else 10

    # Prefix and suffix share both the highest score and the cutoff.
    compare(identity, tie, 5, ((), (((), tuple(range(128))),)), ((4, 80, 98, 88, 0),))

    def pick(x, read):
        return x + read("left" if read("gate") else "right")

    initial = (("gate", 1), ("left", 5), ("right", 5))
    frames = (((), (3, 2)), ((("gate", 0),), (3, 2)), ((("right", -4),), ()),
              ((("left", 100),), (3, 2)), ((("gate", 1),), (3, 2)))
    compare(pick, identity, 0, (initial, frames), ((8, 7), (8, 7), (), (-1, -2), (103, 102)))


def patterns():
    big = 1 << 237
    a = tuple(range(192))
    b = tuple(x + 192 for x in a)
    c = b[:56] + (big, -big) + b[58:]
    frames = tuple(((), row) for row in (a, b, c, c, c[::-1], a[::-1]))
    for k in (0, 1, 6, 48, 91, 192):
        compare(identity, identity, k, ((), frames))
        compare(lambda x: x % 6, lambda y: -abs(y - 2), k, ((), frames))
        compare(lambda x: x % 7, lambda y: 2, k, ((), frames))
        compare(lambda x: 0, identity, k, ((), frames))
        # Just one occurrence of the winning raw class, so a search can exhaust it.
        compare(lambda x: int(x % 192 == 95), identity, k, ((), frames))

    changes = ((), (("gate", 0),), (("left", -big),), (("bonus", big),),
               (("right", 9), ("gate", 1)), (), (("bonus", 0),))
    rows = (a, c, (3, 2, 3, 4) * 48, (3, 2, 3, 4) * 48, a, a, b)
    initial = (("gate", 1), ("left", -3), ("right", -3), ("bonus", 0))
    for k in (0, 2, 32):
        compare(watched, lambda x: x // 3, k, (initial, tuple(zip(changes, rows))))

    # A constant prefix leads to either side of the actual class-count limit.
    for size in (64, 65):
        def classes(x):
            return 0 if x < 32 else x % size

        compare(classes, lambda x: x % 9, 37, ((), (((), a), ((), b))))

    # A repetitive sample followed by many distinct keys crosses the cache cap.
    wide = (1,) * 64 + tuple(range(4100)) + (-1, 5, 4, -1)
    compare(identity, lambda x: x % 31, 10, ((), (((), wide), ((), wide[:-1]))))


def varied():
    rng = Random(3651)
    big = 1 << 190
    pool = (-big, 0, 2**61 - 1, 2**62 - 2, 3, 1, 2, big, -7, 5, -5)
    initial = (("gate", 0), ("left", 3), ("right", -1), ("bonus", big))
    names = tuple(dict(initial))
    for fields, score in (((), identity), (initial, watched), (initial, lambda x, read: x % 8)):
        for k in (0, 1, 3, 15, 17, 64):
            for trial in range(4):
                frames = []
                last = ()
                for step in range(8):
                    n = max(k, rng.choice((0, 12, 63, 64, 65, 99, 128, 251)))
                    if step in (3, 4):
                        items = last
                    elif (step + trial) % 3 == 0:
                        items = tuple(rng.choices(pool, k=n))
                    elif step % 2:
                        items = tuple(rng.sample(range(-512, 512), n))
                    else:
                        items = tuple(rng.randrange(-32, 32) for _ in range(n))
                    edits = ()
                    if fields and step % 3:
                        edited = rng.sample(names, rng.choice((1, 2, 4)))
                        edits = tuple((key, rng.choice(pool)) for key in edited)
                    frames.append((edits, items))
                    last = items
                post = (identity, lambda x: x % 5, lambda x: -x, lambda x: x // 16)[trial]
                compare(score, post, k, (fields, tuple(frames)))


if __name__ == "__main__":
    edges()
    patterns()
    varied()
    print("All differential checks passed.")
