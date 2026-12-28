"""Differential checks against fresh position-by-position evaluation."""

from random import Random
from sys import hash_info

from candidate import run


def reference(score, post, k, payload):
    initial, frames = payload
    state = dict(initial)
    replies = []
    for changes, items in frames:
        state.update(changes)
        row = []
        for item in items:
            raw = score(item, state.__getitem__) if initial else score(item)
            row.append(post(raw))
        if k:
            row = sorted(range(len(row)), key=lambda i: (-row[i], i))[:k]
        replies.append(tuple(row))
    return tuple(replies)


def verify(score, post, payload, ks):
    for k in ks:
        expected = reference(score, post, k, payload)
        actual = run(score, post, k, payload)
        assert type(actual) is tuple and all(type(row) is tuple for row in actual)
        assert all(type(x) is int for row in actual for x in row)
        assert actual == expected, (k, [len(items) for _, items in payload[1]])


def same(x):
    return x


def folded(x):
    return -abs(x + 2)


def watch(x, read):
    if x % 5 == 0:
        return -x
    field = "left" if (x + read("switch")) % 2 else "right"
    return x * read(field) + read(field)


FIELDS = (("switch", 0), ("left", -7), ("right", 11), ("other", 9))


def plain(*batches):
    return (), tuple(((), tuple(items)) for items in batches)


def boundaries():
    assert run(same, same, 2, plain((4, 7, 4))) == ((1, 0),)
    verify(same, same, plain(), (0, 1))
    verify(watch, folded, (FIELDS, ()), (0, 2))
    verify(same, same, plain((), (), (-6,), ()), (0,))
    verify(watch, folded, (FIELDS, (((("left", 2),), ()), ((), (1,)))), (0,))
    verify(same, folded, plain((-1,), (-1,), (2,)), (0, 1))

    # A high peak in a later block must not advance its lower ties.
    for n in (63, 64, 65, 95, 96, 127, 128, 255, 256, 257, 385, 1025):
        low = [-6] * n
        low[1] = low[-2] = -3
        low[-1] = 17
        spread = [8 if i % 19 == 0 else -i for i in range(n)]
        verify(same, same, plain(low, spread, (9,) * n, low[::-1]),
               (0, 1, 2, 3, n // 32, n // 32 + 1, n // 2, n))

    # Different integers with equal hashes and giant positive and negative values.
    unit = (1 << 16500) * hash_info.modulus
    huge = tuple((i % 13 - 6) * unit for i in range(159))
    verify(same, folded, plain(huge, huge[::-1], huge[:96]), (0, 1, 3, 84))
    rows = [range(start, start + 2048) for start in (0, 1000, 2000, 3000, 4000)]
    verify(same, folded, plain(*rows, range(4096), range(4097)), (0, 7))
    mostly_new = (1, 1) + tuple(range(2, 1024))
    verify(lambda x: x % 7, folded, plain(mostly_new, range(1025)), (0, 3, 91))
    verify(same, same, plain(mostly_new), (0, 15))


def transitions():
    items = tuple((i * 3) % 17 - 8 for i in range(259))
    changes = (
        (), (("left", -7),), (("switch", 1), ("right", -91)),
        (("left", 8), ("other", -1)), (("right", 0),), (("switch", 0),),
        (("switch", 0), ("right", 11)), (("left", -7),),
    )
    frames = []
    for edit in changes:
        frames.extend(((edit, tuple(list(items))), ((), items),
                       ((), items[::-1]), ((), items[:-1] + (93,))))
    verify(watch, folded, (FIELDS, tuple(frames)), (0, 1, 2, 8, 9, 211, 259))


def randomized():
    rng = Random(407)
    for t in range(96):
        watched = t % 2
        n = rng.choice((1, 9, 63, 64, 80, 133, 384))
        pool = rng.choice((2, 27, 1000))
        frames = []
        for _ in range(6):
            if frames and rng.randrange(3) == 0:
                row = list(frames[-1][1])
                if rng.randrange(2):
                    row[rng.randrange(n)] = rng.randrange(-pool, pool)
            else:
                row = [rng.randrange(-pool, pool) for _ in range(n + rng.randrange(16))]
            edit = ()
            if watched and rng.randrange(2):
                edit = tuple((key, rng.randrange(-4, 5)) for key, _ in FIELDS
                             if rng.randrange(3) == 0)
            frames.append((edit, tuple(row)))
        payload = (FIELDS if watched else (), tuple(frames))
        verify(watch if watched else lambda x: x * x % 41 - 20,
               folded, payload, (0, 1, min(3, n), rng.randint(1, n)))


if __name__ == "__main__":
    boundaries()
    transitions()
    randomized()
    print("Differential checks passed")
