"""Differential checks against eager evaluation and full positional sorting."""

from random import Random

from candidate import run


def direct(score, post, k, payload):
    initial, frames = payload
    fields = dict(initial)
    answers = []
    for changes, items in frames:
        fields.update(changes)
        values = []
        for item in items:
            raw = score(item, fields.__getitem__) if initial else score(item)
            values.append(post(raw))
        if k:
            order = sorted(range(len(values)), key=lambda i: (-values[i], i))
            answers.append(tuple(order[:k]))
        else:
            answers.append(tuple(values))
    return tuple(answers)


def verify(score, post, payload, ks):
    for k in ks:
        expected = direct(score, post, k, payload)
        actual = run(score, post, k, payload)
        assert type(actual) is tuple
        assert all(type(row) is tuple and all(type(x) is int for x in row)
                   for row in actual)
        assert actual == expected, (payload, k, actual, expected)


def identity(x):
    return x


def watched(x, read):
    if x % 7 == 0:
        return x
    a = read("a" if (x + read("mode")) % 2 else "b")
    if a < 0:
        return a + read("c") + x + read("c")
    return a - x


def plain(x):
    return x * x - 3


def bucket(x):
    return x // 5


BIG = (1 << 301) + 9
FIELDS = (("a", -11), ("b", BIG), ("mode", 0), ("c", -BIG), ("unused", 5))


def boundary_cases():
    assert run(identity, identity, 2, ((), (((), (4, 7, 4)),))) == ((1, 0),)
    for init, score in ((FIELDS, watched), ((), plain)):
        changes = (("mode", 1), ("c", -7)) if init else ()
        verify(score, bucket, (init, ()), (0, 1))
        verify(score, bucket, (init, ((changes, ()), ((), ()))), (0,))
        for items in ((), (-BIG,), (5, -5, 5, BIG, -BIG), (1,) * 65,
                      tuple(range(-40, 41)), (2, -1, 3, 5, -1) * 24):
            ks = (0, 1, min(3, len(items)), len(items)) if items else (0,)
            verify(score, bucket, (init, ((changes, items),)), ks)
            copy = tuple(list(items))
            verify(score, bucket, (init, (((), items), (changes, copy),
                                         (changes, items))), ks)


def changes_at_cutoff():
    def column(x, read):
        return read("abcdef"[x])

    initial = tuple(zip("abcdef", (12, 15, 10, 10, 1, 0)))
    items = (0, 1, 0, 2, 3, 4, 5, 4)
    changes = ((), (("a", 16), ("b", 16)), (("e", 9),), (("d", 11),),
               (("c", 11),), (("b", 8),))
    payload = initial, tuple((edit, items) for edit in changes)
    verify(column, identity, payload, (0, 1, 3, 4, 8))
    assert run(column, identity, 4, payload) == (
        (1, 0, 2, 3), (0, 1, 2, 3), (0, 1, 2, 3),
        (0, 1, 2, 4), (0, 1, 2, 3), (0, 2, 3, 4))


def condition_changes():
    def switch(x, read):
        return x if x < 0 else read("b" if read("mode") else "a")

    initial = (("a", 10), ("b", 11), ("mode", 0))
    group = (-1, 0, 0, 8)
    other = (-1, -2, -3)
    # The new branch initially maps to the same bucket. Its next edit matters.
    frames = (((), group), ((("mode", 1),), group), ((("b", -9),), group),
              ((("a", 70),), group), ((), other), ((("b", 48),), other),
              ((), group), ((("mode", 0), ("a", -BIG)), group),
              ((), (0, 0, 8, -1)))
    verify(switch, bucket, (initial, frames), (0, 1, 2, 3))
    verify(switch, bucket, (initial, frames + (((("a", 9),), ()), ((), group))), (0,))


def random_cases():
    pool = tuple(range(-9, 10)) + (BIG, -BIG)
    for seed in (1, 2):
        rng = Random(seed)
        for init, score in (((), plain), (FIELDS, watched)):
            for _ in range(48):
                minimum = rng.choice((0, 1, 4, 18))
                frames = []
                items = ()
                for index in range(rng.randrange(1, 18)):
                    if not index or rng.randrange(4) == 0:
                        n = rng.randrange(minimum, minimum + 70)
                        items = tuple(rng.choices(pool, k=n))
                    elif rng.randrange(6) == 0:
                        items = items[::-1]
                    else:
                        items = tuple(list(items))
                    edits = tuple((name, rng.choice(pool)) for name, _ in init
                                  if rng.randrange(4) == 0)
                    frames.append((edits, items))
                n = min(len(batch) for _, batch in frames)
                ks = (0, 1, rng.randint(1, n), n) if n else (0,)
                verify(score, rng.choice((identity, bucket, abs)),
                       (init, tuple(frames)), ks)


if __name__ == "__main__":
    boundary_cases()
    changes_at_cutoff()
    condition_changes()
    random_cases()
    print("Passed fixed cases and 192 seeded jobs against full recomputation.")
