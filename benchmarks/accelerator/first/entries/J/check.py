"""Compare every reply with a fresh evaluation and an explicit tie rule."""

from random import Random

from candidate import run


BIG = (1 << 251) + 43
INITIAL = (("mode", 0), ("left", 3), ("right", 3), ("bias", 7), ("idle", 12))


def identity(x):
    return x


def watched(x, read):
    if x % 7 == 0:
        return -x
    mode = read("mode")
    if (mode + x) % 2:
        factor = read("left")
        if factor < 0:
            factor += read("bias")
    else:
        factor = read("right")
    return factor * x + read("mode") - mode


def finish(raw):
    return raw % 17 - 8 if raw % 3 else -(raw // 3)


def reference(score, post, k, payload):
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
            values = sorted(range(len(items)), key=lambda i: (-values[i], i))[:k]
        replies.append(tuple(values))
    return tuple(replies)


def compare(score, post, k, payload):
    before = repr(payload)
    expected = reference(score, post, k, payload)
    answer = run(score, post, k, payload)
    assert type(answer) is tuple and answer == expected
    for frame in answer:
        assert type(frame) is tuple and all(type(x) is int for x in frame)
    assert repr(payload) == before


def examples():
    assert run(identity, identity, 2, ((), (((), (4, 7, 4)),))) == ((1, 0),)
    assert run(identity, identity, 0, ((), ())) == ()
    assert run(watched, finish, 2, (INITIAL, ())) == ()
    for k in (0, 1):
        compare(identity, finish, k, ((), (((), (-BIG,)),)))
        compare(watched, finish, k, (INITIAL, (((("left", -2),), (1,)),)))
    compare(watched, finish, 0, (INITIAL, (((("left", -2),), ()), ((), (1,)))))

    # Mode switches branches while both factors still agree.
    row = (-BIG, 1, 2, 0, -1, 3, BIG, -2) * 16
    frames = (((), row), ((("mode", 1),), row), ((("right", -2),), row),
              ((("left", -2),), row[::-1]), ((("bias", BIG),), row),
              ((("bias", BIG),), row), ((("idle", -1),), row),
              ((("idle", -1),), (3,) * 8),
              ((("mode", 0), ("right", BIG)), row), ((), row))
    for k in (0, 1, 3, 8):
        compare(watched, finish, k, (INITIAL, frames))

    # Preserve ties across a changed order, a uniform batch and a replay.
    ties = (-1,) * 80 + (BIG, -2, BIG) * 16
    lone = (-1,) * 27 + (BIG,) + (-1,) * 100
    for k in (0, 1, 3, len(ties)):
        compare(identity, identity, k, ((), tuple(
            ((), xs) for xs in (ties, (BIG,) * 128, ties, ties, lone, ties[::-1])
        )))


def boundaries():
    # Force a table reset, once for watched items and once for post inputs.
    keys = tuple(range(4120))
    mixed = (1, 2) * 8 + keys + (0, 1, 2, 4119)
    changes = (("mode", 1), ("left", -7), ("right", BIG))
    tail = (4119, 4117, 0, 1, 2) * 8
    compare(watched, finish, 0, (INITIAL, (((), mixed), (changes, tail))))

    # After the reset the only key reading left is gone from the index.
    # The identical frame still needs a fresh answer at that position.
    compare(lambda x, read: read("left") if x == 55 else x, identity, 0,
            (INITIAL, (((), mixed), ((("left", -BIG),), mixed))))
    compare(lambda x: x % 3 if x < 16 else x, finish, 0,
            ((), (((), keys), ((), (1, 2, 3) * 20))))

    # No duplicates in the first batch. The next one reorders its keys.
    deck = tuple(range(-60, 60))
    compare(watched, finish, 4, (INITIAL, (((), deck), (changes, deck[::-1]))))


def random_cases():
    pool = (-BIG, -5, -2, -1, 0, 1, 4, 12, BIG)
    sizes = (0, 1, 3, 7, 8, 15, 16, 31, 32, 63, 64, 129, 256)
    for seed in (1, 2):
        rng = Random(seed)
        for initial, score in (((), identity), (INITIAL, watched)):
            for k in (0, 1, 3, 7):
                for _ in range(4):
                    frames = []
                    for j in range(9):
                        n = max(k, rng.choice(sizes))
                        if j % 3 == 0:
                            keys = tuple(rng.choices(pool, k=n))
                        elif j % 3 == 1:
                            keys = tuple(rng.sample(range(-500, 500), n))
                        else:
                            keys = frames[-1][1]
                        count = rng.choice((0, 1, len(initial))) if initial else 0
                        edits = tuple((name, rng.choice(pool))
                                      for name, _ in rng.sample(initial, count))
                        frames.append((edits, keys))
                    compare(score, finish, k, (initial, tuple(frames)))


if __name__ == "__main__":
    examples()
    boundaries()
    random_cases()
