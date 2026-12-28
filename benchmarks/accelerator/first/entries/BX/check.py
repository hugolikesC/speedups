"""Differential checks against per-position evaluation and a full sort."""

from random import Random

from candidate import run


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
            order = sorted(range(len(items)), key=lambda i: (-values[i], i))
            replies.append(tuple(order[:k]))
        else:
            replies.append(tuple(values))
    return tuple(replies)


def check(score, post, k, payload, hand=None):
    expected = reference(score, post, k, payload)
    if hand is not None:
        assert expected == hand
    actual = run(score, post, k, payload)
    assert type(actual) is tuple and len(actual) == len(expected)
    for i, (reply, wanted) in enumerate(zip(actual, expected)):
        assert type(reply) is tuple and all(type(v) is int for v in reply)
        assert reply == wanted, (i, k, reply[:8], wanted[:8])
    return sum(len(items) for _, items in payload[1])


def plain(x):
    return (x // 7) * (x % 19) - 4


def watched(x, read):
    if x % 7 == 0:
        return -x
    gate = read("gate")
    value = read("b" if gate % 2 else "a")
    if value > x:
        value += read("extra") * read("gate")
    return value - x * read("factor")


def post(x):
    return -(x // 5) if x % 3 else 0


INITIAL = (("a", 4), ("b", -2), ("gate", 0), ("factor", 9),
           ("extra", 1 << 130), ("other", -9))


def boundaries():
    count = 0
    for initial, fn in (((), plain), (INITIAL, watched)):
        count += check(fn, post, 0, (initial, ()), ())
        count += check(fn, post, 0, (initial, (((), ()),)), ((),))
        for k in (0, 1):
            edit = (("factor", -(1 << 173)),) if initial else ()
            count += check(fn, post, k, (initial, ((edit, (-2,)),)))
    count += check(int, int, 2, ((), (((), (4, 7, 4)),)), ((1, 0),))
    ties = (-(1 << 312), 8, -2, 8, -(1 << 312), -2)
    count += check(int, int, 5, ((), (((), ties),)), ((1, 3, 2, 5, 0),))
    count += check(plain, lambda x: -8, 13, ((), (((), ties * 50),)),
                   (tuple(range(13)),))
    replace = (("gate", 3), ("b", 50), ("extra", -7))
    count += check(watched, post, 21, (INITIAL, ((replace, ties * 10),)))
    return count


def runs():
    # Hidden edits, branch changes, no-ops, table hits, and new fields read
    # after the same frame has already been replayed many times.
    x = tuple(range(1, 169))
    y = x[3:] + x[:3]
    frames = [((), x), ((), y)]
    frames.extend(((("b", b),), tuple(list(y))) for b in range(12))
    frames.extend([
        ((("gate", 1), ("a", -70)), y),
        ((("gate", 1), ("other", 42)), y),
        ((("extra", -(1 << 202)),), y[::-1]),
        ((("a", 501), ("factor", 3)), x),
        ((("gate", 2),), x),
        ((), (7, -7, 0) * 72),
        ((("factor", -24),), (7, 7, -7) * 72),
        ((), (5, 6, 7) * 72),
    ])
    count = 0
    for k in (0, 1, 35, len(x)):
        count += check(watched, post, k, (INITIAL, tuple(frames)))
    edits = (((), x), ((("gate", 3),), ()), ((("b", 800),), ()), ((), x))
    count += check(watched, post, 0, (INITIAL, edits))
    return count


def pressure():
    def narrow_prefix(x):
        return x % 4 if x < 24 else x

    # Promote from the prior answer, accumulate enough keys to compact,
    # then replace the whole working set and bypass the source bound.
    starts = (0, 2, 552, 1102, 1652, 2202, 2752, 3302, 20_000)
    frames = [((), tuple(range(s, s + 1200))) for s in starts]
    frames.extend([
        ((), (5,) * 48 + tuple(range(800))),
        ((), tuple(range(4097))),
        ((), (8, 4, -7) * 50),
    ])
    return sum(check(narrow_prefix, post, k, ((), tuple(frames))) for k in (0, 9))


def randomized():
    count = 0
    for seed in (1, 2, 9):
        rng = Random(seed)
        for initial, fn in ((INITIAL, watched), ((), plain)):
            for trial in range(5):
                fields = dict(initial)
                pool = [-2**231, 2**199, -1, 0, 0, 0, 3, 4, 6, 7, 8]
                frames = []
                for i in range(10):
                    names = rng.sample(tuple(fields), rng.randrange(len(fields) + 1))
                    changes = tuple((name, rng.choice(pool + [fields[name]]))
                                    for name in names)
                    fields.update(changes)
                    n = rng.choice((1, 7, 23, 24, 48, 95, 127, 128, 173))
                    if i and rng.randrange(3) == 0:
                        items = frames[-1][1][::rng.choice((1, -1))]
                    elif trial % 2:
                        items = tuple(rng.randrange(-50, 80) for _ in range(n))
                    else:
                        items = tuple(rng.choice(pool) for _ in range(n))
                    frames.append((changes, items))
                shortest = min(len(xs) for _, xs in frames)
                for k in (0, rng.randint(1, shortest)):
                    count += check(fn, post, k, (initial, tuple(frames)))
    return count


if __name__ == "__main__":
    print("Checked positions", boundaries() + runs() + pressure() + randomized())
