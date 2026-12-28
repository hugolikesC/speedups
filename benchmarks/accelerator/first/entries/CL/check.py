"""Fresh per-position reference, explicit edge cases and seeded comparisons."""

from random import Random

from candidate import run


BIG = 1 << 359
POOL = (-BIG, -17, -2, -1, 0, 1, 2, 3, 19, BIG, BIG + 1)
INITIAL = (("route", 0), ("left", -2), ("right", 13), ("offset", 2),
           ("bias", 1), ("aux", BIG), ("spare", 0), ("extra", -1))


def plain(x):
    return (x - 7) * (x + 2)


def watched(x, read):
    if x % 5 == 0:
        return x
    side = "left" if (x + read("route")) % 2 == 0 else "right"
    units = read(side)
    if units < 0:
        return x + read("offset") - read(side)
    if units == 0:
        return read("aux")
    return units + read("bias") - x


def bucket(x):
    return x // 9


def fresh(score, post, k, payload):
    initial, frames = payload
    fields = dict(initial)
    replies = []
    for changes, items in frames:
        fields.update(changes)
        values = []
        for x in items:
            raw = score(x, fields.__getitem__) if initial else score(x)
            values.append(post(raw))
        if k:
            order = sorted(range(len(items)), key=lambda i: (-values[i], i))
            replies.append(tuple(order[:k]))
        else:
            replies.append(tuple(values))
    return tuple(replies)


def compare(score, post, k, payload):
    expected = fresh(score, post, k, payload)
    actual = run(score, post, k, payload)
    assert type(actual) is tuple and len(actual) == len(payload[1])
    for i, (reply, want) in enumerate(zip(actual, expected)):
        assert type(reply) is tuple and all(type(x) is int for x in reply)
        assert reply == want, (i, k, reply, want)


def edges():
    identity = lambda x: x
    assert run(identity, identity, 2, ((), (((), (4, 7, 4)),))) == ((1, 0),)
    for score, initial in ((plain, ()), (watched, INITIAL)):
        compare(score, bucket, 0, (initial, ()))
        compare(score, bucket, 0, (initial, (((), ()),)))
        compare(score, bucket, 1, (initial, (((), (-BIG,)),)))
        for length in (1, 23, 24, 48):
            row = (BIG,) * length
            compare(score, lambda x: -BIG, length, (initial, (((), row),)))

    # A selector changes before its old branch's next write. The replacement
    # entry must survive that write and expire when the new branch changes.
    row = (1, 2, 1, 0, -1, -2, BIG, 3, 1)
    trace = (
        ((("route", 1),), row),
        ((("route", 0),), row),
        ((("left", 0),), row),
        ((("right", -19),), row),
        ((("spare", 3),), row),
        ((("right", -19),), row),
        ((("aux", -BIG), ("offset", 8)), row[::-1]),
        ((("route", 1), ("offset", BIG)), row[1:]),
        ((), row[1:]),
        ((("route", 0),), row),
    )
    for k in (0, 1, 5, 8):
        compare(watched, bucket, k, (INITIAL, trace))
    empty_write = ((("left", 7),), ())
    compare(watched, bucket, 0, (INITIAL, trace[:2] + (empty_write,) + trace[2:]))

    # Constant state with first-frame writes, dense rewrites, and one-off keys.
    for rows in ((row * 6, row[::-1], (3,)), (tuple(range(130)), tuple(range(-99, 0)))):
        writes = (("left", BIG), ("route", 1))
        fixed = tuple((writes if i == 0 else (), xs) for i, xs in enumerate(rows))
        dense = tuple((tuple((name, v + i) for name, v in INITIAL), xs)
                      for i, xs in enumerate(rows))
        for frames in (fixed, dense):
            for k in (0, 1):
                compare(watched, bucket, k, (INITIAL, frames))

    # Four duplicates in the sample, with more reuse after the sampled prefix.
    items = tuple(range(92)) + (1, 2, 3, 4) + tuple(range(92)) * 12
    compare(plain, bucket, 3, ((), (((), items),)))


def randomized():
    rng = Random(35)
    for job in range(70):
        initial = () if job % 5 == 0 else INITIAL
        score = watched if initial else plain
        count = rng.randrange(1, 13)
        frames = []
        for i in range(count):
            edits = (0, 1, 2, 8, 0)[job % 5] if initial else 0
            changes = tuple((key, rng.choice(POOL)) for key, _ in rng.sample(initial, edits))
            if frames and i % 4 == 2:
                items = frames[-1][1]
            elif job % 3 == 0:
                items = tuple(rng.randrange(-100000, 100000) for _ in range(rng.randint(1, 45)))
            else:
                items = tuple(rng.choice(POOL) for _ in range(rng.randint(1, 45)))
            frames.append((changes, items))
        payload = initial, tuple(frames)
        shortest = min(len(items) for _, items in frames)
        for k in (0, rng.randint(1, shortest)):
            compare(score, bucket, k, payload)


if __name__ == "__main__":
    edges()
    randomized()
