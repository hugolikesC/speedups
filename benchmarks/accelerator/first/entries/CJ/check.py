"""Compare every position with fresh evaluations and an explicit tie order."""

from itertools import product
from random import Random

from candidate import run


def reference(score, post, k, payload):
    initial, frames = payload
    fields = dict(initial)
    replies = []
    for changes, items in frames:
        for name, value in changes:
            fields[name] = value
        values = []
        for item in items:
            raw = score(item, fields.__getitem__) if initial else score(item)
            values.append(post(raw))
        if k:
            order = sorted(range(len(items)), key=lambda i: (-values[i], i))
            replies.append(tuple(order[:k]))
        else:
            replies.append(tuple(values))
    return tuple(replies)


def check(score, post, payload, ks):
    for k in ks:
        want = reference(score, post, k, payload)
        got = run(score, post, k, payload)
        assert type(got) is tuple and all(type(row) is tuple for row in got)
        assert all(type(x) is int for row in got for x in row)
        assert got == want, (k, payload, got, want)


def identity(x):
    return x


def branch(x, read):
    if x % 5 == 0:
        return x
    name = "left" if (x + read("side")) % 2 else "right"
    return read(name) + read(name) - x + read("side")


def indexed(x, read):
    return read("abcde"[x])


def examples():
    big = 1 << 211
    fields = (("side", 0), ("left", -big), ("right", big))
    for initial, score in (((), identity), (fields, branch)):
        check(score, abs, (initial, ()), (0, 1))
        check(score, abs, (initial, (((), ()), ((), (7,)), ((), ()))), (0,))
        edits = (("side", 1),) if initial else ()
        for n in (0, 1, 7, 31, 32, 33, 64, 129):
            for items in (tuple(range(-n, 0)), (big, -big, -1, 0) * (n // 4) + (4,) * (n % 4)):
                ks = sorted({0, min(n, 1), min(n, 3), n})
                check(score, lambda v: v % 3, (initial, ((edits, items),)), ks)
                batch = ((edits, items), ((), items[::-1]), ((), items))
                check(score, abs, (initial, batch), ks)
    check(identity, identity, ((), (((), (4, 7, 4)),)), (2,))
    # Switching sides preserves the posted value. Future updates must use
    # the new dependency, even after an empty frame or an irrelevant edit.
    changes = ((), (("side", 1), ("right", -big - 1)), (("left", 3),),
               (("right", 11),), (("right", 12),), (), (("side", 0),))
    items = (1, 1, -3, 0, 5)
    check(branch, lambda v: v // 4, (fields, tuple((c, items) for c in changes)), (0, 1, 4))
    check(branch, abs, (fields, tuple((c, () if i == 3 else items)
                                      for i, c in enumerate(changes))), (0,))

    # An initially losing tie becomes visible when a prior winner drops.
    # A duplicate can straddle the boundary. Reordering also changes ties.
    table = tuple(zip("abcde", (9, 7, 6, 4, 1)))
    items = (0, 1, 2, 0, 3, 4, 2, 1)
    edits = ((), (("c", 7),), (("b", 6),), (("b", 7),), (("a", 7),),
             (("d", 7), ("e", 7)), (("a", -big), ("e", big)), (("e", big),))
    frames = tuple((c, items) for c in edits) + (((), items[::-1]), ((), items))
    check(indexed, identity, (table, frames), range(9))
    # Exhaust all transitions of three keys through scores spanning a tie.
    states = [tuple(zip("abc", scores)) for scores in product((-1, 0, 1), repeat=3)]
    for before, after in product(states, repeat=2):
        batch = (((), items), (after, items), (before, items), (after, items[::-1]))
        check(indexed, identity, (before + (("d", 0), ("e", -2)), batch), (0, 1, 3, 7))


def random_jobs(seed):
    rng = Random(seed)
    pool = (-(1 << 160), -21, -7, -1, 0, 1, 2, 3, 8, 15, 1 << 170)
    names = ("left", "side", "right")
    for _ in range(80):
        watched = rng.randrange(2)
        initial = tuple((s, rng.choice(pool)) for s in names) if watched else ()
        score = branch if watched else abs
        post = rng.choice((identity, abs, lambda v: v % 4 - 2))
        minimum = rng.choice((0, 1, 3, 8, 18))
        frames = []
        items = ()
        for t in range(rng.randrange(1, 14)):
            keys = rng.sample(names, rng.randrange(4)) if watched else ()
            changes = tuple((s, rng.choice(pool)) for s in keys)
            if not t or rng.randrange(4) == 0:
                items = tuple(rng.choices(pool, k=rng.randrange(minimum, 49)))
            elif rng.randrange(5) == 0:
                items = items[::-1]
            frames.append((changes, items))
        check(score, post, (initial, tuple(frames)), sorted({0, minimum, minimum // 2}))


if __name__ == "__main__":
    examples()
    random_jobs(1)
    random_jobs(2)
    print("Differential checks passed")
