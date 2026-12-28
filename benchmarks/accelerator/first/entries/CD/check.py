"""Complete differential checks for one job at a time."""

from random import Random

from candidate import run


BIG = (1 << 700) + 3


def direct(score, post, k, payload):
    initial, frames = payload
    state = dict(initial)
    replies = []
    for changes, xs in frames:
        state.update(changes)
        if initial:
            vals = [post(score(x, state.__getitem__)) for x in xs]
        else:
            vals = [post(score(x)) for x in xs]
        if k:
            ordered = sorted(range(len(vals)), key=lambda i: (-vals[i], i))
            replies.append(tuple(ordered[:k]))
        else:
            replies.append(tuple(vals))
    return tuple(replies)


def check(score, post, payload, widths, known=None):
    for k in widths:
        truth = direct(score, post, k, payload)
        if known is not None:
            assert truth == known
        actual = run(score, post, k, payload)
        assert type(actual) is tuple
        for row in actual:
            assert type(row) is tuple and all(type(value) is int for value in row)
        assert actual == truth, (k, actual, truth)


def identity(x):
    return x


def plain_checks():
    check(identity, identity, ((), ()), (0, 1))
    check(identity, identity, ((), (((), ()),)), (0,), ((),))
    check(identity, identity, ((), (((), (-BIG,)),)), (0, 1))
    check(identity, identity, ((), (((), (4, 7, 4)),)), (2,), ((1, 0),))
    # Two winners between sample positions, then a long boundary tie.
    sparse = tuple(-1 if i in (5, 17) else -BIG for i in range(128))
    check(identity, identity, ((), (((), sparse),)), (4,), ((5, 17, 0, 1),))
    for xs in (sparse, (BIG,) * 80, tuple(range(-65, 64)),
               tuple(BIG if i % 4 else -BIG for i in range(128)),
               tuple(range(63)), tuple(range(64)), (4, 4, -1, BIG) * 48):
        for post in (identity, lambda x: -(x % 3)):
            check(identity, post, ((), (((), xs),)), (0, 1, 2, 4, 9, len(xs)))
    # Distinct items collapse at both stages.
    check(lambda x: x % 12, lambda y: y // 3, ((), (((), tuple(range(256))),)), (0, 6))


def sparse_changes():
    initial = (("a", 1), ("b", 10), ("c", 5), ("d", 5), ("e", 4))
    xs = (0, 1, 2, 3, 4, 2, 0, 1) + (4,) * 88

    def lookup(x, read):
        return read("abcde"[x])

    # With k=3 the first edit ties the former leaders at positions 1 and 7
    # with the unselected position 3, which must displace position 7.
    edits = ((), (("b", 5),), (("b", 10),), (("d", 4),), (("a", 5),),
             (("a", 4),), (("e", BIG),), (("e", -BIG),), (("c", -20),),
             (("c", -20),), (("b", 3), ("a", 6), ("d", 6)))
    frames = tuple((ed, tuple(list(xs))) for ed in edits)
    check(lookup, identity, (initial, frames[:2]), (3,), ((1, 7, 2), (1, 2, 3)))
    check(lookup, identity, (initial, frames), (0, 1, 3, 6, 96))


def watched(x, read):
    if x % 5 == 0:
        return -x
    if read("selector") & 1:
        return read("left") * x + read("left")
    y = read("right")
    return (y if y >= 0 else read("extra")) * (x + 1)


def watch_checks():
    initial = (("selector", 0), ("left", 2), ("right", 2), ("extra", -BIG))
    xs = (2, -3, 0, BIG, 2, 5) * 16
    edits = ((), (("selector", 1),), (("left", 4),), (("right", -1),),
             (("selector", 2),), (("extra", BIG),), (("right", 17),))
    frames = tuple((changes, xs) for changes in edits)
    check(watched, identity, (initial, frames), (0, 1, 3, 96))
    check(watched, identity, (initial, frames[1:2]), (0, 3))
    check(watched, identity, (initial, (((), xs), (edits[1], ()), (edits[2], xs))), (0,))
    check(watched, identity, (initial, ()), (0,))

    for seed in (1, 2):
        rng = Random(seed)
        keys = tuple(range(-12, 13)) + (BIG, -BIG)
        fields = tuple(name for name, _ in initial)
        for score, state in ((identity, ()), (watched, initial)):
            for trial in range(12):
                minimum = (0, 1, 7, 70)[trial % 4]
                frames = []
                for i in range(rng.randint(1, 10)):
                    names = rng.sample(fields, rng.randrange(5)) if state else ()
                    edits = tuple((name, rng.choice(keys)) for name in names)
                    if not i or rng.randrange(3) == 0:
                        xs = tuple(rng.choices(keys, k=rng.randint(minimum, 135)))
                    elif rng.randrange(4) == 0:
                        xs = xs[::-1]
                    frames.append((edits, xs))
                smallest = min(len(row) for _, row in frames)
                widths = (0, 1, rng.randint(1, smallest), smallest) if smallest else (0,)
                check(score, lambda v: v // 3 % 7 - 4, (state, tuple(frames)), widths)


if __name__ == "__main__":
    plain_checks()
    sparse_changes()
    watch_checks()
