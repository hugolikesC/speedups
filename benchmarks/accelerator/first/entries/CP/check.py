"""Exact differential checks for cold, reordered and edited frames."""

from random import Random

from candidate import run


_HUGE = 2**171 + 103
_FIELDS = (("mode", 0), ("red", 7), ("blue", -3), ("bias", 2), ("scale", 1))


def identity(x):
    return x


def bucket(x):
    return x % 7 - 3


def watch(x, read):
    if x % 5 == 0:
        return x
    field = "red" if (x + read("mode")) % 2 else "blue"
    if read(field) > 0:
        return (x + read(field)) * read("scale")
    return x - read("bias") + read(field)


def direct(score, post, k, payload):
    initial, frames = payload
    state = dict(initial)
    out = []
    for changes, items in frames:
        state.update(changes)
        values = []
        for x in items:
            raw = score(x, state.__getitem__) if initial else score(x)
            values.append(post(raw))
        if k:
            order = sorted(range(len(items)), key=lambda i: (-values[i], i))
            out.append(tuple(order[:k]))
        else:
            out.append(tuple(values))
    return tuple(out)


def compare(score, post, k, payload):
    expected = direct(score, post, k, payload)
    got = run(score, post, k, payload)
    assert type(got) is tuple and len(got) == len(expected)
    for step, (row, want) in enumerate(zip(got, expected)):
        assert type(row) is tuple and all(type(x) is int for x in row)
        assert row == want, (k, step, row, want)
    return got


def fixed():
    assert compare(identity, identity, 2, ((), (((), (4, 7, 4)),))) == ((1, 0),)
    assert compare(identity, identity, 0, ((), ())) == ()
    for initial, score in (((), identity), (_FIELDS, watch)):
        compare(score, bucket, 0, (initial, (((), ()),)))
        for k in (0, 1):
            update = (("red", _HUGE),) if initial else ()
            compare(score, identity, k, (initial, ((update, (-_HUGE,)),)))
    keys = tuple(range(-110, 110))
    for items in (keys, keys * 2, (3,) * 128, (_HUGE, 1, -_HUGE) * 40,
                  (2,) + tuple(range(1, 115)) + (2,), (1,) * 100 + (9,)):
        for score in (identity, bucket, lambda x: -7):
            for k in (0, 1, 3, len(items)):
                compare(score, bucket, k, ((), (((), items),)))

    # Scores collapse before the second stage. Later raw values include
    # both old and previously unseen inputs to the post function.
    plain = tuple(((), xs) for xs in (
        keys, keys[::-1], keys, tuple(range(50, 162)), (272,), (272, 272, 250)))
    for k in (0, 1):
        compare(lambda x: x // 64, bucket, k, ((), plain))

    row = (1, 2, 3, 4, 5, 0, 1, -1, _HUGE, -_HUGE) * 8
    edits = (
        ((), row), ((), row[::-1]), ((("scale", 3),), row),
        ((("red", -4),), row), ((("bias", _HUGE),), row),
        ((("mode", 1), ("blue", 12)), row[::-1]),
        ((("scale", -2),), row), ((("scale", -2),), row),
        ((("red", 5), ("blue", 1), ("bias", 6)), row),
        ((("mode", 0),), row[3:]), ((), row),
    )
    for k in (0, 1, 5, 30):
        compare(watch, identity, k, (_FIELDS, edits))
        compare(watch, bucket, k, (_FIELDS, edits))
    compare(watch, identity, 0, (_FIELDS, edits + (((("red", 6),), ()), ((), row))))


def varied(seed):
    rng = Random(seed)
    for initial, score in (((), bucket), (_FIELDS, watch)):
        for k in (0, 1, 3, 13):
            for _ in range(5):
                frames = []
                row = tuple(range(24))
                for _ in range(16):
                    size = rng.randrange(k, 111)
                    shape = rng.randrange(5)
                    if shape == 0:
                        row = tuple(rng.randrange(-6, 7) for _ in range(size))
                    elif shape == 1:
                        row = tuple(rng.randrange(-_HUGE, _HUGE) for _ in range(size))
                    elif shape == 2:
                        row = row[::-1]
                    elif shape == 3 and row:
                        i = rng.randrange(len(row))
                        row = row[:i] + (rng.randrange(-17, 19),) + row[i + 1:]
                    changes = tuple((field, rng.randrange(-10, 11))
                                    for field, _ in initial if rng.randrange(4) == 0)
                    frames.append((changes, row))
                compare(score, rng.choice((identity, bucket)), k, (initial, tuple(frames)))


if __name__ == "__main__":
    fixed()
    for seed in (1, 2):
        varied(seed)
