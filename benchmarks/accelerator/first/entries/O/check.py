"""Exact first-job checks independent of the candidate's selection strategy."""

from random import Random

from candidate import run


def direct(score, post, k, payload):
    initial, frames = payload
    state = dict(initial)
    replies = []
    for changes, items in frames:
        state.update(changes)
        values = []
        for x in items:
            raw = score(x, state.__getitem__) if initial else score(x)
            values.append(post(raw))
        if k:
            order = sorted(range(len(items)), key=lambda i: (-values[i], i))
            replies.append(tuple(order[:k]))
        else:
            replies.append(tuple(values))
    return tuple(replies)


def compare(score, post, k, payload):
    expected = direct(score, post, k, payload)
    actual = run(score, post, k, payload)
    assert type(actual) is tuple and len(actual) == len(expected)
    for i, (reply, want) in enumerate(zip(actual, expected)):
        assert type(reply) is tuple and all(type(x) is int for x in reply)
        assert reply == want, (i, k, reply, want)
    return actual


def identity(x):
    return x


def branch(x, read):
    if x < 0:
        return -x
    if x == 0:
        return read("right") if read("switch") else read("left")
    return x + read("shift") + read("shift")


def hand_checks():
    assert compare(identity, identity, 2, ((), (((), (4, 7, 4)),))) == ((1, 0),)
    assert compare(identity, identity, 0, ((), ())) == ()
    assert compare(identity, identity, 0, ((), (((), ()),))) == ((),)
    assert compare(identity, identity, 1, ((), (((), (-3,)),))) == ((0,),)
    initial = (("switch", 0), ("left", 7), ("right", 6), ("shift", 1))
    assert compare(branch, identity, 0, (initial, ())) == ()
    one = (initial, (((("left", -18),), (0,)),))
    assert compare(branch, identity, 0, one) == ((-18,),)
    replace = (("right", 27), ("shift", -3), ("left", 100), ("switch", 1))
    first = (replace, (0, 1, -4))
    assert compare(branch, identity, 0, (initial, (first,))) == ((27, -5, 4),)
    assert compare(branch, identity, 2, (initial, (first, ((), first[1])))) == (
        (0, 2), (0, 2)
    )

    # The selector changes while the rounded result stays fixed. An edit
    # to the newly read branch must still change the next reply.
    items = (0, 1, 0, -10, 2)
    changes = ((), (("left", 7),), (("right", 8),), (("right", 6),),
               (("switch", 1),), (("left", -999),), (("right", 15),))
    frames = tuple((update, tuple(list(items))) for update in changes)
    payload = (initial, frames)
    low = (2, 1, 2, 3, 1)
    assert compare(branch, lambda raw: raw // 3, 0, payload) == (
        (low,) * 6 + ((5, 1, 5, 3, 1),)
    )
    assert compare(branch, lambda raw: raw // 3, 3, payload) == (
        ((3, 0, 2),) * 6 + ((0, 2, 3),)
    )

    # Field replacements on empty and unrelated requests must persist.
    extra = (((("right", 9),), ()), ((), items),
             ((("right", 41),), (-3, -4)), ((), items),
             ((("right", 0), ("switch", 0)), items))
    compare(branch, identity, 0, (initial, frames + extra))

    # No watched names are read on these requests. A later, different
    # request still needs all of the replacements that were committed.
    quiet = (-1, -2, -3)
    skipped = tuple((((name, value),), quiet) for name, value in replace)
    assert compare(branch, identity, 0, (initial, skipped + (((), first[1]),)))[-1] == (27, -5, 4)


def selection_checks():
    big = 1 << 440
    a = tuple(range(257))
    b = a[:123] + (big,) + a[124:]  # identical landmarks, different winner
    c = tuple((i % 17 - 8) * ((1 << 61) - 1) for i in range(401))
    d = (-big,) * 64 + tuple(range(600))  # misleading repeated prefix
    mixed = (a, b, b, a, c, d, (-big,) * 257, c, a[::-1], a)
    payload = ((), tuple(((), batch) for batch in mixed))
    for k in (0, 1, 2, 16, 17, 257):
        compare(identity, identity, k, payload)
        compare(abs, lambda raw: -(raw % 7), k, payload)
    assert compare(identity, lambda _: -big, 4, payload) == ((0, 1, 2, 3),) * len(mixed)

    # All positions use a single input even as watched values change.
    updates = ((), (("left", big),), (("left", -big),))
    repeated = ((("left", 1),), tuple((u, (5,) * 103) for u in updates))
    for k in (0, 1, 7, 103):
        compare(lambda x, read: read("left") + x, abs, k, repeated)


def watched(x, read):
    if x % 7 == 0:
        return -x
    lane = (x + read("selector")) % 9
    amount = read(str(lane))
    if amount % 3:
        return x + amount + read(str(lane))
    return x - read("delta") * read(str((lane + amount) % 9))


def convert(raw):
    q = raw // 5
    return q if q % 2 else -q


def randomized():
    rng = Random(73)
    wide = 1 << 314
    fields = (("selector", -2), ("delta", wide)) + tuple((str(i), i) for i in range(9))
    alphabet = tuple(range(-9, 12)) + (-wide, wide)
    for initial, score in (((), lambda x: x * (x - 3)), (fields, watched)):
        for k in (0, 1, 2, 7, 24):
            for size in (1, 3, 12, 21):
                state = dict(initial)
                frames = []
                for i in range(size):
                    if i and rng.randrange(2):
                        items = tuple(list(rng.choice(frames)[1]))
                    else:
                        n = rng.choice((k, 37, 95, 96, 193, 271))
                        if rng.randrange(2):
                            items = tuple(rng.choices(alphabet, k=n))
                        else:
                            items = tuple(rng.sample(range(-300, 300), n))
                    changes = ()
                    if state:
                        count = rng.choice((0, 1, 2, len(state)))
                        names = rng.sample(tuple(state), count)
                        changes = tuple((s, rng.choice((state[s], rng.choice(alphabet))))
                                        for s in names)
                        state.update(changes)
                    frames.append((changes, items))
                compare(score, convert, k, (initial, tuple(frames)))


if __name__ == "__main__":
    hand_checks()
    selection_checks()
    randomized()
    print("Exact first-job checks passed.")
