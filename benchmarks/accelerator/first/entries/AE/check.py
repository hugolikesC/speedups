"""Independent full evaluation and position sorting for each frame."""

from random import Random

from candidate import run


def reference(score, post, k, payload):
    initial, frames = payload
    fields = dict(initial)
    replies = []
    for changes, items in frames:
        fields.update(changes)
        values = []
        for item in items:
            if initial:
                raw = score(item, lambda name: fields[name])
            else:
                raw = score(item)
            values.append(post(raw))
        if k:
            order = sorted(range(len(items)), key=lambda i: (-values[i], i))
            replies.append(tuple(order[:k]))
        else:
            replies.append(tuple(values))
    return tuple(replies)


def compare(score, post, payload):
    shortest = min((len(items) for _, items in payload[1]), default=0)
    ks = {0}
    if shortest:
        ks.update((1, shortest, min(2, shortest), shortest // 2, shortest // 16))
    for k in sorted(ks):
        expected = reference(score, post, k, payload)
        actual = run(score, post, k, payload)
        assert type(actual) is tuple
        assert all(type(row) is tuple and all(type(v) is int for v in row)
                   for row in actual)
        assert actual == expected, (k, payload, actual, expected)


def identity(x):
    return x


def gated(x, read):
    if x % 7 == 0:
        return x
    if (x ^ read("side")) & 1:
        return x + read("left") - read("side")
    return x - read("right") + read("right") // 2


def fold(x):
    return 4 - (x % 9) ** 2


def cases():
    initial = (("side", 0), ("left", -4), ("right", 8))
    huge = 1 << 751
    compare(identity, fold, ((), ()))
    compare(gated, identity, (initial, ()))
    compare(identity, identity, ((), (((), ()),)))
    compare(gated, fold, (initial, (((("side", 1),), ()),)))
    compare(identity, identity, ((), (((), (-huge,)),)))
    compare(gated, identity, (initial, (((("right", 12),), (2,)),)))
    items = (4, 7, 4)
    assert run(identity, identity, 2, ((), (((), items),))) == ((1, 0),)
    compare(identity, identity, ((), (((), items),)))
    mixed = (huge, -1, -2, -huge, huge, huge + 1, -1, 3) * 8
    compare(identity, identity, ((), (((), mixed),)))
    compare(identity, fold, ((), (((), mixed), ((), mixed[::-1]))))

    # Ties spanning the cutoff, too few maxima, and repeated equal outputs.
    ties = (2, 7, 2, 7) * 16
    late = (4,) * 63 + (5,)
    frames = tuple(((), row) for row in
                   (ties, ties, late, late[::-1], (6,) * 64, ties, ties + ties))
    compare(identity, identity, ((), frames))
    compare(identity, lambda x: -huge, ((), frames))

    # The side switch changes dependencies even though both offsets are -4.
    row = (1, 3, -1, 0) * 16
    watched = (
        ((), row),
        ((("side", 1),), row),
        ((("right", -18),), row),
        ((("right", -18),), row),
        ((("side", 0), ("left", huge)), row[::-1]),
        ((), (1,) * len(row)),
        ((), row),
    )
    compare(gated, identity, (initial, watched))
    compare(gated, fold, (initial, watched[:1] + (((("left", 23),), ()),) + watched))
    compare(gated, fold, (initial, watched))


def count_calls():
    initial = (("shift", 0),)
    a = tuple(range(128))
    b = (0, 1, 2, 3) * 32
    frames = (((), a), ((("shift", 1),), a), ((), b),
              ((("shift", 2),), b), ((("shift", 2),), b))
    payload = initial, frames

    def score(item, read):
        return (item + read("shift")) % 4

    for k in (0, 3):
        calls = []

        def counted(raw):
            calls.append(raw)
            return -raw

        actual = run(score, counted, k, payload)
        assert actual == reference(score, lambda x: -x, k, payload)
        assert sorted(calls) == [0, 1, 2, 3]


def random_cases():
    rng = Random(711)
    names = ("side", "left", "right")
    for watched in (False, True):
        for _ in range(60):
            initial = tuple((name, rng.randrange(-6, 7)) for name in names) if watched else ()
            frames = []
            for _ in range(rng.randrange(1, 10)):
                changes = tuple((name, rng.randrange(-6, 7)) for name in names
                                if watched and rng.randrange(3) == 0)
                if frames and rng.randrange(4) == 0:
                    items = frames[-1][1]
                else:
                    span = rng.choice((0, 2, 13, 10000))
                    items = tuple(rng.randint(-span, span) for _ in range(rng.randrange(97)))
                frames.append((changes, items))
            score = gated if watched else identity
            compare(score, rng.choice((fold, identity)), (initial, tuple(frames)))


if __name__ == "__main__":
    cases()
    count_calls()
    random_cases()
    print("Differential checks passed, including 120 seeded jobs and post call counts.")
